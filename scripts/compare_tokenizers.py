"""Compare our rules with Hazm, Parsivar and Shekar (step 2.5).

The libraries are optional: install them in a separate environment, not in the project's one
(see docs/HUMAN_TASKS.md). Libraries that are not installed are reported as such.

    python scripts/compare_tokenizers.py --out report.txt
"""

import argparse
import importlib
import sys
from collections.abc import Callable
from importlib.metadata import version
from pathlib import Path
from typing import Any, NamedTuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages"))

from persian_dari import HazmSegmenter, Normalizer  # noqa: E402

PAIRS = [
    ("می‌شود", "نمی‌شود"),
    ("دارد", "ندارد"),
    ("کنید", "نکنید"),
    ("بده", "نده"),
    ("شده", "نشده"),
    ("است", "نیست"),
]
WORDS = ["موتر", "دفتر", "دختر", "بهتر", "نان", "نام", "ایران", "مهمان", "افغانستان", "کتاب‌ها"]
IDENTIFIERS = "کود *۱۲۳# ، ۰۷۰ ۱۲۳ ۴۵۶۷ ، www.rasa.af ، A54-BLK ، ۱۴۰۵/۱۰/۰۹"
CORPUS = ROOT / "evals" / "corpus_synthetic" / "shop" / "TXT"


class Library(NamedTuple):
    split: Callable[[str], list[str]]
    reducers: dict[str, Callable[[str], Any]]  # stemmer / lemmatiser
    normalize: Callable[[str], str]


def load(name: str) -> Library:
    module = importlib.import_module(name)
    if name == "hazm":
        return Library(
            module.WordTokenizer().tokenize,
            {"stem": module.Stemmer().stem, "lemma": module.Lemmatizer().lemmatize},
            module.Normalizer().normalize,
        )
    if name == "parsivar":
        return Library(
            module.Tokenizer().tokenize_words,
            {"stem": module.FindStems().convert_to_stem},
            module.Normalizer().normalize,
        )
    tokenizer = module.WordTokenizer()
    return Library(
        lambda text: list(tokenizer(text)),
        {"stem": module.Stemmer(), "lemma": module.Lemmatizer()},
        module.Normalizer(),
    )


def library_report(name: str) -> list[str]:
    try:
        library = load(name)
    except ImportError:
        return [f"## {name}: not installed"]
    lines = [f"## {name} {version(name)} (default settings)"]
    lines.append(f"split identifiers: {' | '.join(library.split(IDENTIFIERS))}")
    lines.append(f"normalize identifiers: {library.normalize(IDENTIFIERS)}")
    for label, reduce in library.reducers.items():
        merged = [f"{a}={b}" for a, b in PAIRS if reduce(a) == reduce(b)]
        lines.append(f"{label}: negation pairs merged ({len(merged)}/{len(PAIRS)}): {merged}")
        cut = [f"{word}->{reduce(word)}" for word in WORDS if reduce(word) != word]
        lines.append(f"{label}: words changed ({len(cut)}/{len(WORDS)}): {cut}")
    return lines


def adapter_report() -> list[str]:
    """Where Hazm's word boundaries differ from ours on the synthetic corpus."""
    try:
        hazm = Normalizer(segmenter=HazmSegmenter.from_library())
    except ImportError:
        return ["## word boundaries: hazm not installed"]
    rules = Normalizer()
    total, differences = 0, []
    for path in sorted(CORPUS.glob("*.txt")):
        for line in path.read_text(encoding="utf-8").splitlines():
            ours = [t.text for t in rules.normalize(line).lexical_tokens if t.kind != "compound"]
            theirs = [t.text for t in hazm.normalize(line).lexical_tokens if t.kind != "compound"]
            total += len(ours)
            if ours != theirs:
                differences.append(f"ours={ours}\n  hazm={theirs}")
    head = f"## word boundaries on the corpus: {total} tokens, {len(differences)} lines differ"
    return [head, *differences[:10]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, help="write the report to this file (UTF-8)")
    args = parser.parse_args()

    rules = Normalizer()
    tokens = [t.text for t in rules.normalize(IDENTIFIERS).lexical_tokens]
    merged = [
        f"{a}={b}"
        for a, b in PAIRS
        if set(rules.normalize(a).search_terms()) & set(rules.normalize(b).search_terms())
    ]
    lines = [
        "## rules (ours)",
        f"split identifiers: {' | '.join(tokens)}",
        f"negation pairs merged: {len(merged)}/{len(PAIRS)}",
    ]
    for name in ("hazm", "parsivar", "shekar"):
        lines.extend(library_report(name))
    lines.extend(adapter_report())
    report = "\n".join(lines) + "\n"

    if args.out:
        args.out.write_text(report, encoding="utf-8")
        print(f"written: {args.out}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        print(report)


if __name__ == "__main__":
    main()
