"""Step 2.8: dataset schema, retrieval metrics, baseline and reproducible reports."""

import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

from persian_dari import Glossary, GlossaryEntry, GlossaryExpander
from rag.evaluation import metrics
from rag.evaluation.dataset import (
    Category,
    GoldSource,
    LanguageProfile,
    Status,
    Unit,
    check_gold_sources,
    load_cases,
    load_units,
)
from rag.evaluation.harness import evaluate
from rag.evaluation.retrieval import LexicalBaseline

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "evals" / "datasets" / "seed_v0.jsonl"
UNITS = ROOT / "evals" / "corpus_synthetic" / "shop" / "units.jsonl"
SCHEMA = ROOT / "docs" / "templates" / "eval-case.schema.json"


def unit(identifier: str, section: str, text: str = "متن") -> Unit:
    return Unit(id=identifier, document="d.txt", section=section, text=text)


A, B, C = unit("1", "a"), unit("2", "b"), unit("3", "c")
GOLD = (GoldSource(document="d.txt", section="a"), GoldSource(document="d.txt", section="c"))


def test_metrics_on_a_hand_computed_ranking() -> None:
    ranked = [B, A, C]
    assert metrics.recall_at(ranked, GOLD, 1) == 0
    assert metrics.recall_at(ranked, GOLD, 2) == 0.5
    assert metrics.recall_at(ranked, GOLD, 3) == 1
    assert metrics.precision_at(ranked, GOLD, 5) == 0.4
    assert metrics.reciprocal_rank(ranked, GOLD) == 0.5
    ideal = 1 + 1 / math.log2(3)
    assert metrics.ndcg_at(ranked, GOLD) == pytest.approx((1 / math.log2(3) + 0.5) / ideal)


def test_a_gold_source_found_twice_counts_once() -> None:
    gold = (GoldSource(document="d.txt"),)
    assert metrics.recall_at([A, B], gold, 2) == 1
    assert metrics.ndcg_at([A, B], gold) == 1


def test_nothing_retrieved_scores_zero() -> None:
    assert metrics.recall_at([], GOLD, 10) == 0
    assert metrics.ndcg_at([], GOLD) == 0
    assert metrics.reciprocal_rank([], GOLD) == 0


def test_loader_types_match_the_published_schema() -> None:
    properties = json.loads(SCHEMA.read_text(encoding="utf-8"))["properties"]
    for name, literal in (
        ("category", Category),
        ("language_profile", LanguageProfile),
        ("expected_status", Status),
    ):
        assert list(literal.__args__) == properties[name]["enum"]


def test_seed_set_loads_and_every_gold_source_exists() -> None:
    cases, units = load_cases(CASES), load_units(UNITS)
    assert len(cases) == 50
    check_gold_sources(cases, units)
    load_cases(ROOT / "evals" / "datasets" / "example.jsonl")


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("", "empty"),
        ('{"id":"a"}', "line 1"),
        ('{"id":"a","document":"d","section":"s","text":"t","x":1}', "line 1"),
        ('{"id":"a","document":"d","section":"s","text":"t"}\n' * 2, "duplicate id"),
    ],
)
def test_bad_files_are_refused_with_the_line(tmp_path: Path, content: str, message: str) -> None:
    path = tmp_path / "units.jsonl"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        load_units(path)


def test_a_gold_source_without_a_unit_is_an_error() -> None:
    cases = load_cases(CASES)
    with pytest.raises(ValueError, match="no unit for"):
        check_gold_sources(cases, (A,))


def test_baseline_ranks_the_matching_unit_first_and_glossary_helps() -> None:
    units = (unit("1", "a", "قیمت خودرو"), unit("2", "b", "ساعت کاری"))
    assert LexicalBaseline(units).search("قيمت خودرو", 10)[0].id == "1"
    assert LexicalBaseline(units).search("موتر", 10) == []
    glossary = Glossary("t", (GlossaryEntry("موتر", ("خودرو",), ()),))
    expanded = LexicalBaseline(units, expander=GlossaryExpander(glossary))
    assert [u.id for u in expanded.search("موتر", 10)] == ["1"]


def test_report_groups_dari_and_iranian_persian_separately() -> None:
    cases, units = load_cases(CASES), load_units(UNITS)
    report = evaluate(LexicalBaseline(units), cases, units)
    assert set(report["language_profile"]) == {"fa-AF", "fa-IR"}
    assert report["overall"]["cases"] + report["not_scored"] == len(cases)
    assert report["overall"]["recall@10"] >= report["overall"]["recall@1"]


def test_the_script_writes_the_committed_report_byte_for_byte(tmp_path: Path) -> None:
    outputs = []
    for seed in ("1", "2"):
        out = tmp_path / f"{seed}.md"
        subprocess.run(  # noqa: S603
            [sys.executable, str(ROOT / "scripts" / "evaluate.py"), "--out", str(out)],
            env={**os.environ, "PYTHONHASHSEED": seed},
            check=True,
            capture_output=True,
        )
        outputs.append(out.read_text(encoding="utf-8"))
    committed = ROOT / "evals" / "reports" / "baseline-lexical.md"
    hint = "regenerate: python scripts/evaluate.py --out evals/reports/baseline-lexical.md"
    assert outputs[0] == outputs[1] == committed.read_text(encoding="utf-8"), hint
