"""Per-tenant glossary and query expansion (step 2.6).

A glossary is tenant data. An empty one is valid (D-016). Expansion never rewrites the
question: it returns extra terms to search for, with the place in the question they belong to.
The caller must load only the glossary of the tenant it is serving.
"""

import json
from dataclasses import dataclass
from typing import Any

from persian_dari.normalizer import Normalizer
from persian_dari.tokens import Token
from persian_dari.transforms import ZWNJ

SCHEMA_VERSION = 1
MAX_ENTRIES = 5000
MAX_FORMS_PER_ENTRY = 20
MAX_TERM_LENGTH = 100
_PLURALS = tuple(f"{ZWNJ}{suffix}" for suffix in ("ها", "های", "هایی"))


@dataclass(frozen=True, slots=True)
class GlossaryEntry:
    canonical: str  # the tenant's preferred term
    synonyms: tuple[str, ...]  # match and expand in both directions
    misspellings: tuple[str, ...]  # match only; never offered as an alternative


@dataclass(frozen=True, slots=True)
class Glossary:
    tenant_id: str
    entries: tuple[GlossaryEntry, ...] = ()
    expansion_enabled: bool = True

    @classmethod
    def from_json(cls, payload: str) -> "Glossary":
        data: Any = json.loads(payload)
        keys = {"schema_version", "tenant_id", "expansion_enabled", "entries"}
        if not isinstance(data, dict) or set(data) != keys:
            raise ValueError(f"glossary needs exactly the fields {sorted(keys)}")
        if data["schema_version"] != SCHEMA_VERSION:
            raise ValueError(f"unsupported glossary schema {data['schema_version']!r}")
        if not isinstance(data["tenant_id"], str) or not data["tenant_id"].strip():
            raise ValueError("tenant_id must be a non-empty string")
        if not isinstance(data["expansion_enabled"], bool):
            raise ValueError("expansion_enabled must be true or false")
        items = data["entries"]
        if not isinstance(items, list) or len(items) > MAX_ENTRIES:
            raise ValueError(f"entries must be a list of at most {MAX_ENTRIES}")
        entries = tuple(_parse_entry(item) for item in items)
        return cls(data["tenant_id"], entries, data["expansion_enabled"])


def _parse_entry(item: Any) -> GlossaryEntry:
    if not isinstance(item, dict) or set(item) != {"canonical", "synonyms", "misspellings"}:
        raise ValueError("each entry needs canonical, synonyms and misspellings")
    if not isinstance(item["synonyms"], list) or not isinstance(item["misspellings"], list):
        raise ValueError("synonyms and misspellings must be lists")
    forms = [item["canonical"], *item["synonyms"], *item["misspellings"]]
    if len(forms) > MAX_FORMS_PER_ENTRY:
        raise ValueError(f"an entry may have at most {MAX_FORMS_PER_ENTRY} forms")
    for form in forms:
        if not isinstance(form, str) or not form.strip() or len(form) > MAX_TERM_LENGTH:
            raise ValueError(f"invalid glossary term: {form!r}")
    return GlossaryEntry(item["canonical"], tuple(item["synonyms"]), tuple(item["misspellings"]))


@dataclass(frozen=True, slots=True)
class Expansion:
    start: int  # span in the original question
    end: int
    matched: str  # the glossary form that was found
    alternatives: tuple[str, ...]


class GlossaryExpander:
    """Glossary terms are normalized with the same rules as the question."""

    def __init__(self, glossary: Glossary, normalizer: Normalizer | None = None) -> None:
        self.glossary = glossary
        self._normalizer = normalizer or Normalizer()
        self._forms: list[tuple[tuple[frozenset[str], ...], str, tuple[str, ...]]] = []
        for entry in glossary.entries:
            offered = (entry.canonical, *entry.synonyms)
            for form in (*offered, *entry.misspellings):
                keys = tuple(frozenset(token.terms) for token in self._words(form))
                alternatives = tuple(term for term in offered if term != form)
                if keys and alternatives:
                    self._forms.append((keys, form, alternatives))
        self._forms.sort(key=lambda item: -len(item[0]))  # longest phrase wins

    def _words(self, text: str) -> list[Token]:
        tokens = self._normalizer.normalize(text).lexical_tokens
        return [token for token in tokens if token.kind != "compound"]

    def expand(self, question: str) -> tuple[Expansion, ...]:
        if not self.glossary.expansion_enabled or not self._forms:
            return ()
        result = self._normalizer.normalize(question)
        tokens = [token for token in result.lexical_tokens if token.kind != "compound"]
        found: list[Expansion] = []
        index = 0
        while index < len(tokens):
            for keys, form, alternatives in self._forms:
                window = tokens[index : index + len(keys)]
                if len(window) == len(keys) and all(map(_matches, window, keys)):
                    start = result.source_span(window[0].start, window[0].end)[0]
                    end = result.source_span(window[-1].start, window[-1].end)[1]
                    found.append(Expansion(start, end, form, alternatives))
                    index += len(keys)
                    break
            else:
                index += 1
        return tuple(found)


def _matches(token: Token, keys: frozenset[str]) -> bool:
    if keys.intersection(token.terms):
        return True
    # "موتر‌ها" also finds "موتر". Attached plurals ("موترها") are not split: no stemming.
    return any(
        token.text.endswith(plural) and token.text.removesuffix(plural) in keys
        for plural in _PLURALS
    )
