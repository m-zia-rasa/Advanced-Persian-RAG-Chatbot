"""Score the retrieval baselines on the seed set (step 2.8).

python scripts/evaluate.py                 # prints the overall numbers
python scripts/evaluate.py --out evals/reports/baseline-lexical.md
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages"))

from persian_dari import Glossary, GlossaryExpander  # noqa: E402
from rag.evaluation.dataset import load_cases, load_units  # noqa: E402
from rag.evaluation.harness import evaluate, to_markdown  # noqa: E402
from rag.evaluation.retrieval import LexicalBaseline  # noqa: E402

CASES = ROOT / "evals" / "datasets" / "seed_v0.jsonl"
UNITS = ROOT / "evals" / "corpus_synthetic" / "shop" / "units.jsonl"
GLOSSARY = ROOT / "packages" / "persian_dari" / "seeds" / "glossary_fa_AF.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cases", type=Path, default=CASES)
    parser.add_argument("--units", type=Path, default=UNITS)
    parser.add_argument("--out", type=Path, help="write the full Markdown report (UTF-8)")
    args = parser.parse_args()

    cases, units = load_cases(args.cases), load_units(args.units)
    expander = GlossaryExpander(Glossary.from_json(GLOSSARY.read_text(encoding="utf-8")))
    reports = [
        evaluate(LexicalBaseline(units), cases, units),
        evaluate(LexicalBaseline(units, expander=expander), cases, units),
    ]
    for report in reports:
        overall = " ".join(f"{name}={value}" for name, value in report["overall"].items())
        print(f"{report['retriever']}: {overall}")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(to_markdown(reports), encoding="utf-8", newline="\n")
        print(f"written: {args.out.name}")


if __name__ == "__main__":
    main()
