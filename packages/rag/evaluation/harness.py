"""Score a retriever on fixed cases and write a reproducible report (no timestamps)."""

import hashlib
import json
from collections.abc import Sequence
from typing import Any

from persian_dari import Normalizer
from rag.evaluation import metrics
from rag.evaluation.dataset import EvalCase, Unit, check_gold_sources
from rag.evaluation.retrieval import Retriever

DEPTH = 10
_IDENTIFIERS = {"code", "ussd", "phone", "version"}
GROUPS = ("language_profile", "category", "split")


def fingerprint(items: Sequence[EvalCase] | Sequence[Unit]) -> str:
    """Hash of the parsed content, so Windows and Linux line endings give the same value."""
    canonical = json.dumps(
        [item.model_dump(mode="json") for item in items], sort_keys=True, ensure_ascii=False
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


def _score(case: EvalCase, ranked: Sequence[Unit], normalizer: Normalizer) -> dict[str, float]:
    gold = case.gold_sources
    scores = {
        "recall@1": metrics.recall_at(ranked, gold, 1),
        "recall@5": metrics.recall_at(ranked, gold, 5),
        "recall@10": metrics.recall_at(ranked, gold, 10),
        "precision@5": metrics.precision_at(ranked, gold, 5),
        "mrr@10": metrics.reciprocal_rank(ranked, gold),
        "ndcg@10": metrics.ndcg_at(ranked, gold),
    }
    wanted = [
        set(token.terms)
        for token in normalizer.normalize(case.question).lexical_tokens
        if token.kind in _IDENTIFIERS
    ]
    if wanted:
        found: set[str] = set()
        for unit in ranked[:DEPTH]:
            found.update(normalizer.normalize(unit.text).search_terms())
        scores["exact_id_recall@10"] = sum(bool(terms & found) for terms in wanted) / len(wanted)
    return scores


def _mean(rows: list[dict[str, float]]) -> dict[str, Any]:
    names = sorted({name for row in rows for name in row})
    means = {
        name: round(sum(r[name] for r in rows if name in r) / sum(name in r for r in rows), 4)
        for name in names
    }
    return {"cases": len(rows), **means}


def evaluate(
    retriever: Retriever, cases: tuple[EvalCase, ...], units: tuple[Unit, ...]
) -> dict[str, Any]:
    """Cases without gold sources (e.g. unanswerable) are counted but not scored."""
    check_gold_sources(cases, units)
    normalizer = Normalizer()
    scored = [
        (case, _score(case, retriever.search(case.question, DEPTH), normalizer))
        for case in cases
        if case.gold_sources
    ]
    report: dict[str, Any] = {
        "retriever": retriever.name,
        "normalizer": normalizer.spec_id,
        "cases_sha": fingerprint(cases),
        "units_sha": fingerprint(units),
        "units": len(units),
        "not_scored": len(cases) - len(scored),
        "overall": _mean([scores for _, scores in scored]),
    }
    for group in GROUPS:
        values = sorted({getattr(case, group) for case, _ in scored})
        report[group] = {
            value: _mean([s for case, s in scored if getattr(case, group) == value])
            for value in values
        }
    return report


def to_markdown(reports: Sequence[dict[str, Any]]) -> str:
    columns = (
        "cases", "recall@1", "recall@5", "recall@10", "precision@5", "mrr@10", "ndcg@10",
        "exact_id_recall@10",
    )  # fmt: skip
    first = reports[0]
    lines = [
        "# Retrieval baseline on the seed set",
        "",
        "Synthetic data, draft cases reviewed by the owner only. Small corpus: recall@10 is "
        "optimistic. Not a quality claim.",
        "",
        f"Normalizer `{first['normalizer']}`; cases `{first['cases_sha']}`; units "
        f"`{first['units_sha']}` ({first['units']}); not scored (no gold source): "
        f"{first['not_scored']}.",
    ]
    header = f"| retriever | group | {' | '.join(columns)} |"
    lines += ["", header, "|" + "---|" * (len(columns) + 2)]
    for report in reports:
        rows = [("all", report["overall"])]
        rows += [
            (f"{group}={value}", values)
            for group in GROUPS
            for value, values in report[group].items()
        ]
        for label, values in rows:
            cells = " | ".join(str(values.get(column, "-")) for column in columns)
            lines.append(f"| {report['retriever']} | {label} | {cells} |")
    return "\n".join(lines) + "\n"
