"""Step 2.6: locale profiles, tenant glossary and alias expansion."""

import json
from importlib.resources import files
from typing import Any

import pytest

from persian_dari import (
    Glossary,
    GlossaryEntry,
    GlossaryExpander,
    default_locales,
    parse_locales,
)

ZWNJ = "\u200c"
SEED = files("persian_dari").joinpath("seeds/glossary_fa_AF.json").read_text("utf-8")


def glossary(*entries: GlossaryEntry, **kwargs: Any) -> GlossaryExpander:
    return GlossaryExpander(Glossary("tenant-a", entries, **kwargs))


CAR = GlossaryEntry("موتر", ("خودرو",), ("موتور سایکل",))
HOSPITAL = GlossaryEntry("شفاخانه", ("بیمارستان",), ())


# --- locales -------------------------------------------------------------------------------


def test_dari_is_the_default_answer_language_with_persian_as_fallback() -> None:
    assert default_locales().answer_languages() == ("fa-AF", "fa-IR")


def test_user_choice_wins_over_tenant_setting() -> None:
    locales = default_locales()
    assert locales.answer_languages(tenant_default="fa-IR") == ("fa-IR",)
    assert locales.answer_languages("fa-AF", "fa-IR") == ("fa-AF", "fa-IR")


def test_unknown_locale_is_refused_not_guessed() -> None:
    with pytest.raises(ValueError, match="unknown locale"):
        default_locales().answer_languages("ps")


def test_another_language_is_added_by_configuration_only() -> None:
    data = json.loads(files("persian_dari").joinpath("locales.json").read_text("utf-8"))
    data["profiles"]["ps"] = {"name": "پښتو", "direction": "rtl", "answer_fallbacks": ["fa-AF"]}
    registry = parse_locales(json.dumps(data))
    assert registry.answer_languages("ps") == ("ps", "fa-AF")


def test_locale_file_with_a_missing_fallback_is_refused() -> None:
    bad = {"default": "x", "profiles": {}}
    with pytest.raises(ValueError, match="unknown locale"):
        parse_locales(json.dumps(bad))


# --- glossary ------------------------------------------------------------------------------


def test_an_empty_glossary_is_valid_and_adds_nothing() -> None:
    empty = Glossary.from_json(
        '{"schema_version":1,"tenant_id":"t","expansion_enabled":true,"entries":[]}'
    )
    assert GlossaryExpander(empty).expand("قیمت موتر چند است؟") == ()


def test_synonyms_expand_in_both_directions_and_keep_the_question() -> None:
    expander = glossary(CAR)
    question = "قيمت خودرو چند است؟"
    (found,) = expander.expand(question)
    assert question[found.start : found.end] == "خودرو"
    assert found.alternatives == ("موتر",)
    assert expander.expand("قیمت موتر")[0].alternatives == ("خودرو",)


def test_expansion_can_be_switched_off_per_tenant() -> None:
    assert glossary(CAR, expansion_enabled=False).expand("موتر") == ()


def test_one_tenant_never_gets_another_tenants_terms() -> None:
    first = glossary(CAR)
    second = GlossaryExpander(Glossary("tenant-b", (HOSPITAL,)))
    assert first.expand("بیمارستان") == ()
    assert second.expand("خودرو") == ()


def test_misspellings_are_found_but_never_offered() -> None:
    expander = glossary(CAR)
    (found,) = expander.expand("يک موتور سایکل")
    assert found.alternatives == ("موتر", "خودرو")
    assert "موتور سایکل" not in expander.expand("موتر")[0].alternatives


@pytest.mark.parametrize("form", ["شفاخانه", f"شفاخانه{ZWNJ}ها", f"شفاخانه{ZWNJ}های", "شفاخانه ها"])
def test_plurals_written_with_a_half_space_or_space_match(form: str) -> None:
    (found,) = glossary(HOSPITAL).expand(f"آدرس {form} کجاست؟")
    assert found.alternatives == ("بیمارستان",)


def test_a_longer_phrase_wins_and_similar_words_do_not_match() -> None:
    expander = glossary(
        GlossaryEntry("کارت", ("card",), ()),
        GlossaryEntry("کارت هویت", ("تذکره",), ()),
    )
    assert [e.matched for e in expander.expand("کارت هویت من")] == ["کارت هویت"]
    assert glossary(CAR).expand("موترسایکل و موتور") == ()


@pytest.mark.parametrize(
    "change",
    [
        {"extra": 1},
        {"schema_version": 2},
        {"tenant_id": " "},
        {"expansion_enabled": "yes"},
        {"entries": [{"canonical": "الف"}]},
        {"entries": [{"canonical": "", "synonyms": [], "misspellings": []}]},
        {"entries": [{"canonical": "الف", "synonyms": "ب", "misspellings": []}]},
        {"entries": [{"canonical": "ا" * 101, "synonyms": [], "misspellings": []}]},
        {"entries": [{"canonical": "الف", "synonyms": ["ب"] * 20, "misspellings": []}]},
    ],
)
def test_invalid_tenant_files_are_refused(change: dict[str, Any]) -> None:
    data = json.loads(SEED) | change
    with pytest.raises(ValueError):
        Glossary.from_json(json.dumps(data))


def test_every_seed_pair_loads_and_expands_both_ways() -> None:
    seed = Glossary.from_json(SEED)
    expander = GlossaryExpander(seed)
    assert len(seed.entries) == 8
    for entry in seed.entries:
        (synonym,) = entry.synonyms
        assert expander.expand(entry.canonical)[0].alternatives == (synonym,)
        assert expander.expand(synonym)[0].alternatives == (entry.canonical,)
