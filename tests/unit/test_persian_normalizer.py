"""Phase 2, steps 2.1-2.4: spec versioning, transforms, variants, offset mapping."""

import os
import random
import subprocess
import sys
import unicodedata
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest

from persian_dari import Normalizer, NormalizerSpec

ROOT = Path(__file__).resolve().parents[2]
ZWNJ = "\u200c"
NORMALIZER = Normalizer()


def norm(text: str, **switches: bool) -> str:
    spec = replace(NormalizerSpec(), **switches)
    return Normalizer(spec).normalize(text).retrieval_normalized


def terms(text: str) -> set[str]:
    return set(NORMALIZER.normalize(text).search_terms())


# --- 2.1 spec, determinism, immutability -------------------------------------------------


def test_spec_round_trips_and_id_changes_with_any_switch() -> None:
    spec = NormalizerSpec()
    assert NormalizerSpec.from_json(spec.to_json()) == spec
    assert spec.spec_id == NormalizerSpec().spec_id
    assert replace(spec, yeh=False).spec_id != spec.spec_id


def test_spec_rejects_other_versions_unknown_fields_and_wrong_types() -> None:
    with pytest.raises(ValueError, match="cannot be reproduced"):
        NormalizerSpec(version="0.9.0")
    with pytest.raises(ValueError, match="exactly the known fields"):
        NormalizerSpec.from_json('{"version": "1.0.0"}')
    with pytest.raises(TypeError):
        NormalizerSpec(yeh="yes")  # type: ignore[arg-type]


def test_original_is_untouched_and_result_is_immutable() -> None:
    raw = "  كتاب\u200f   علمي  "
    result = NORMALIZER.normalize(raw)
    assert result.original == raw
    assert result.retrieval_normalized == "کتاب علمی"
    with pytest.raises(FrozenInstanceError):
        result.original = "x"  # type: ignore[misc]


def test_output_is_identical_across_processes_with_different_hash_seeds() -> None:
    code = (
        "from persian_dari import Normalizer;"
        "r = Normalizer().normalize('كتاب‌ها می شود ۱٬۵۰۰ *۱۲۳# A54-BLK');"
        "print(ascii((r.spec_id, r.retrieval_normalized, r.lexical_tokens)))"
    )
    outputs = set()
    for seed in ("1", "2"):
        env = {**os.environ, "PYTHONHASHSEED": seed, "PYTHONPATH": str(ROOT / "packages")}
        done = subprocess.run(  # noqa: S603
            [sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True
        )
        outputs.add(done.stdout)
    assert len(outputs) == 1


def test_behaviour_is_pinned_to_the_spec_version() -> None:
    """If this fails because behaviour changed, bump SPEC_VERSION and update both values."""
    result = NORMALIZER.normalize("عِلـم  كتابي\r\n\r\n\r\nمي\u200cشود ۱۲۳ WWW.X.COM/ي")
    assert result.spec_id == "persian-dari@1.0.0+7a18a52b761b"
    assert result.retrieval_normalized == "عِلم کتابی\n\nمی\u200cشود ۱۲۳ WWW.X.COM/ي"


# --- 2.2 character and Unicode transforms -------------------------------------------------


@pytest.mark.parametrize(
    ("switch", "raw", "expected"),
    [
        ("yeh", "علي", "علی"),
        ("kaf", "كتاب", "کتاب"),
        ("alef_maksura", "موسى", "موسی"),
        ("tatweel", "کتـــاب", "کتاب"),
        ("nfc", "ا\u0653ب", "آب"),
        ("presentation_forms", "\ufefb\ufee1", "لام"),
        ("remove_invisible", "\u202bسلام\u202c", "سلام"),
        ("whitespace", "سلام\u00a0 \t دنیا", "سلام دنیا"),
        ("join_hyphenation", "informa-\ntion", "information"),
        ("zwnj_cleanup", f"سلام{ZWNJ} دنیا", "سلام دنیا"),
    ],
)
def test_each_transform_works_and_can_be_switched_off(switch: str, raw: str, expected: str) -> None:
    assert norm(raw) == expected
    assert norm(raw, **{switch: False}) != expected


def test_diacritics_and_digits_are_kept_unless_asked() -> None:
    assert norm("عِلْم ۱۲۳") == "عِلْم ۱۲۳"
    assert norm("عِلْم ۱۲۳", remove_diacritics=True, fold_digits=True) == "علم 123"
    assert {"علم", "عِلْم"} <= terms("عِلْم")


def test_tatweel_used_as_a_dash_and_word_ligatures_stay() -> None:
    assert norm("۱۰ ـ ۲۰") == "۱۰ ـ ۲۰"
    assert norm("محمد \ufdfa") == "محمد \ufdfa"


def test_urls_and_emails_are_not_rewritten() -> None:
    raw = "نشانی https://example.com/كتابي و info@rasa.af است"
    assert "https://example.com/كتابي" in norm(raw)
    assert "info@rasa.af" in norm(raw)


@pytest.mark.parametrize(("first", "second"), [("علي", "علی"), ("كتاب", "کتاب"), ("چرا؟", "چرا?")])
def test_character_variants_match(first: str, second: str) -> None:
    assert terms(first) & terms(second)


# --- 2.3 ZWNJ, digits, identifiers --------------------------------------------------------


@pytest.mark.parametrize("first", [f"می{ZWNJ}شود", "میشود", "می شود"])
@pytest.mark.parametrize("second", [f"می{ZWNJ}شود", "میشود", "می شود"])
def test_half_space_variants_match_each_other(first: str, second: str) -> None:
    assert "میشود" in terms(first) & terms(second)


def test_plural_suffix_variants_match() -> None:
    assert "کتابها" in terms("کتاب ها") & terms(f"کتاب{ZWNJ}ها") & terms("کتابها")


def test_zwnj_stays_in_the_text() -> None:
    assert norm(f"می{ZWNJ}شود") == f"می{ZWNJ}شود"


@pytest.mark.parametrize(
    ("positive", "negative"),
    [
        (f"می{ZWNJ}شود", f"نمی{ZWNJ}شود"),
        ("می توانم", "نمی توانم"),
        ("است", "نیست"),
        ("شامل", "به جز"),
    ],
)
def test_negation_and_exceptions_never_collapse(positive: str, negative: str) -> None:
    assert norm(positive) != norm(negative)
    assert not ({"میشود", "میتوانم", "است", "شامل"} & terms(negative))


def test_no_stop_word_is_dropped() -> None:
    words = [t.text for t in NORMALIZER.normalize("اگر نه تا جز بدون").lexical_tokens]
    assert words == ["اگر", "نه", "تا", "جز", "بدون"]


@pytest.mark.parametrize("digits", ["۱۲۳", "١٢٣", "123"])
def test_digit_forms_match(digits: str) -> None:
    assert "123" in terms(digits)


def test_leading_zeros_and_thousands_separators() -> None:
    assert "007" in terms("۰۰۷")
    assert "7" not in terms("۰۰۷")
    assert "12500" in terms("۱۲٬۵۰۰ افغانی") & terms("12500")


@pytest.mark.parametrize(
    ("raw", "kind", "lookup"),
    [
        ("*123#", "ussd", "*123#"),
        ("*۸۰۸*۱#", "ussd", "*808*1#"),
        ("۰۷۰ ۱۲۳ ۴۵۶۷", "phone", "0701234567"),
        ("+93 70 123 4567", "phone", "+93701234567"),
        ("۰۰۹۳ ۷۰ ۱۲۳ ۴۵۶۷", "phone", "0093701234567"),
        ("۱۴۰۵/۱۰/۰۹", "date", "1405/10/09"),
        ("2026-12-30", "date", "2026-12-30"),
        ("ZB-SHW-001", "code", "zb-shw-001"),
        ("A54", "code", "A54"),
        ("۲.۵.۱", "version", "2.5.1"),
        ("www.rasa.af/shop", "address", "www.rasa.af/shop"),
    ],
)
def test_identifiers_stay_whole_and_unchanged(raw: str, kind: str, lookup: str) -> None:
    result = NORMALIZER.normalize(f"کود {raw} است")
    token = next(t for t in result.lexical_tokens if t.kind == kind)
    assert token.text == raw
    assert result.source_text(token) == raw
    assert lookup in token.terms


# --- 2.4 offset mapping --------------------------------------------------------------------


def test_offsets_skip_removed_characters_and_cover_merged_ones() -> None:
    raw = "\u200f  كـتاب ا\u0653ب"
    result = NORMALIZER.normalize(raw)
    first, second = result.lexical_tokens
    assert (first.text, result.source_text(first)) == ("کتاب", "كـتاب")
    assert (second.text, result.source_text(second)) == ("آب", "ا\u0653ب")


@pytest.mark.parametrize("span", [(0, 0), (-1, 1), (0, 99), (2, 1)])
def test_bad_spans_are_rejected(span: tuple[int, int]) -> None:
    with pytest.raises(ValueError):
        NORMALIZER.normalize("سلام").source_span(*span)


def test_random_text_keeps_offsets_valid() -> None:
    alphabet = list("ابتمنیيكکىوه ـ۱2\n\r\t.-/*#@:") + [
        ZWNJ,
        "\u200f",
        "\u064e",
        "\u0651",
        "\u0653",
        "\u0654",
        "\ufefb",
        "\u00a0",
        "a",
        "Z",
    ]
    rng = random.Random(20261230)  # noqa: S311 - reproducible test data
    nfc_only = NormalizerSpec(
        **{
            name: (name == "nfc") if isinstance(value, bool) else value
            for name, value in NormalizerSpec().to_dict().items()
        }
    )
    for _ in range(3000):
        raw = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 30)))
        assert Normalizer(nfc_only).normalize(raw).retrieval_normalized == (
            unicodedata.normalize("NFC", raw)
        )
        result = NORMALIZER.normalize(raw)
        length = len(result.retrieval_normalized)
        previous = (0, 0)
        for i in range(length):
            start, end = result.source_span(i, i + 1)
            assert 0 <= start < end <= len(raw)
            assert start >= previous[0] and end >= previous[1], repr(raw)
            previous = (start, end)
        for token in result.lexical_tokens:
            assert result.retrieval_normalized[token.start : token.end] == token.text
            assert result.source_text(token)


@pytest.mark.parametrize(
    "raw",
    [
        "آيا  مي\u200cشود كالاي خريداري\u200cشده را پس داد؟",
        "قيمت ۱۲٬۵۰۰ افغانی است؛ كود *۱۲۳# را بزنيد.",
        "مدل Samsung A54 در شفاخانه و پوهنتون\nموتر ندارد",
    ],
)
def test_every_token_round_trips_to_the_source(raw: str) -> None:
    result = NORMALIZER.normalize(raw)
    for token in result.lexical_tokens:
        again = NORMALIZER.normalize(result.source_text(token))
        assert again.retrieval_normalized == token.text
