"""Step 2.5: word splitting behind an interface, and no change of meaning."""

import subprocess
import sys
from pathlib import Path

import pytest

from persian_dari import HazmSegmenter, Normalizer
from persian_dari.tokens import TokenizerError

ROOT = Path(__file__).resolve().parents[2]
NORMALIZER = Normalizer()

# Stemmers and lemmatisers of Hazm, Parsivar and Shekar merge several of these pairs.
NEGATIONS = [
    ("می‌شود", "نمی‌شود"),
    ("دارد", "ندارد"),
    ("داریم", "نداریم"),
    ("کنید", "نکنید"),
    ("بده", "نده"),
    ("شده", "نشده"),
    ("باید", "نباید"),
    ("است", "نیست"),
    ("می‌توانید", "نمی‌توانید"),
    ("میشه", "نمیشه"),  # colloquial
    ("قابل", "غیرقابل"),
]
# Words a suffix-stripping stemmer cuts: car -> hair, office -> drum, girl -> ...
LOOKALIKES = ["موتر", "دفتر", "دختر", "بهتر", "نان", "نام", "ایران", "مهمان", "افغانستان"]


@pytest.mark.parametrize(("positive", "negative"), NEGATIONS)
def test_negated_and_positive_words_share_no_search_term(positive: str, negative: str) -> None:
    yes = set(NORMALIZER.normalize(positive).search_terms())
    no = set(NORMALIZER.normalize(negative).search_terms())
    assert yes and no
    assert not yes & no


@pytest.mark.parametrize("word", LOOKALIKES)
def test_words_are_never_cut(word: str) -> None:
    assert NORMALIZER.normalize(word).search_terms() == (word,)


@pytest.mark.parametrize("word", ["بدون", "جز", "مگر", "غیر", "نه", "هیچ"])
def test_exception_words_are_kept(word: str) -> None:
    result = NORMALIZER.normalize(f"همه {word} جمعه")
    assert word in [token.text for token in result.lexical_tokens]


def _fake_hazm(text: str) -> list[str]:
    return text.replace("؛", " ؛ ").split()


def test_hazm_adapter_keeps_identifiers_offsets_and_marks_the_spec_id() -> None:
    normalizer = Normalizer(segmenter=HazmSegmenter(_fake_hazm, "0.0"))
    result = normalizer.normalize("كود *۱۲۳# را بزنيد؛ مدل A54-BLK")
    assert [(t.kind, t.text) for t in result.lexical_tokens] == [
        ("word", "کود"),
        ("ussd", "*۱۲۳#"),
        ("word", "را"),
        ("word", "بزنید"),
        ("word", "مدل"),
        ("code", "A54-BLK"),
    ]
    assert result.source_text(result.lexical_tokens[0]) == "كود"
    assert result.spec_id == f"{NORMALIZER.spec_id}/tok=hazm-0.0"
    assert result.spec_id != NORMALIZER.spec_id


def test_hazm_adapter_refuses_text_that_is_not_in_the_input() -> None:
    broken = HazmSegmenter(lambda text: ["خوانده_ام"], "0.0")
    with pytest.raises(TokenizerError):
        Normalizer(segmenter=broken).normalize("خوانده ام")


def test_comparison_script_runs_without_the_optional_libraries(tmp_path: Path) -> None:
    report = tmp_path / "report.txt"
    subprocess.run(  # noqa: S603
        [sys.executable, str(ROOT / "scripts" / "compare_tokenizers.py"), "--out", str(report)],
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )
    text = report.read_text(encoding="utf-8")
    assert "rules (ours)" in text
    assert "hazm" in text
