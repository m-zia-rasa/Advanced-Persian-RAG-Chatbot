"""Step 2.7: mixed scripts, verbatim evidence and the advisory language guess."""

import pytest

from persian_dari import Glossary, GlossaryExpander, Normalizer, detect_language, script_runs

NORMALIZER = Normalizer()
QUOTE = "إِنَّ اللّٰهَ مَعَ الصَّابِرِينَ"


def test_an_arabic_quotation_stays_verbatim_in_the_evidence_text() -> None:
    document = f"در قرآن آمده است: «{QUOTE}» و این یعنی صبر."
    result = NORMALIZER.normalize(document)
    assert result.original == document
    normalized = result.retrieval_normalized
    start, end = normalized.index("«") + 1, normalized.index("»")
    source_start, source_end = result.source_span(start, end)
    assert result.original[source_start:source_end] == QUOTE


@pytest.mark.parametrize(
    "piece",
    [
        "Samsung Galaxy A54",
        "https://example.com/a?b=1&c=2",
        "info@rasa.af",
        "E = mc²",
        "(a+b)×2 ≤ 10%",
    ],
)
def test_latin_terms_addresses_and_formulas_are_not_changed(piece: str) -> None:
    assert piece in NORMALIZER.normalize(f"متن {piece} متن").retrieval_normalized


def test_script_runs_cover_each_script_once() -> None:
    text = "مدل Galaxy A54 خوب است"
    runs = [(run.script, text[run.start : run.end]) for run in script_runs(text)]
    assert runs == [("arabic", "مدل"), ("latin", "Galaxy A"), ("arabic", "خوب است")]


@pytest.mark.parametrize(
    ("text", "language"),
    [
        ("سفارش من چه وقت می‌رسد؟", "fa"),
        ("قيمت Samsung Galaxy A54 چند است", "fa"),
        (f"معنی {QUOTE} چیست؟", "fa"),
        (QUOTE, "ar"),
        ("ما هو سعر الشحن إلى كابل؟", "ar"),
        ("زموږ پلورنځی چیرته دی؟", "ps"),
        ("What is the delivery time?", "en"),
        ("۱۲۳ *# ؟", "unknown"),
        ("", "unknown"),
    ],
)
def test_language_guess(text: str, language: str) -> None:
    assert detect_language(text).language == language


def test_unclear_arabic_script_falls_back_to_persian_without_confidence() -> None:
    guess = detect_language("قیمت موبایل")
    assert (guess.language, guess.confident) == ("fa", False)


def test_mixed_text_is_flagged() -> None:
    assert detect_language("مدل A54").mixed
    assert not detect_language("مدل خوب").mixed


def test_words_outside_the_glossary_are_kept_and_searchable() -> None:
    """D-046: the glossary only adds terms. An unknown word never blocks a question."""
    question = "آیا دوچرخه و بایسکل برقی دارید؟"
    empty = GlossaryExpander(Glossary("t"))
    assert empty.expand(question) == ()
    assert {"دوچرخه", "بایسکل", "برقی"} <= set(NORMALIZER.normalize(question).search_terms())
