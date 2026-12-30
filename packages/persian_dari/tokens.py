"""Lexical tokens with extra search forms and protected identifiers (steps 2.3 and 2.5).

Splitting is behind the ``Segmenter`` interface. The rule-based one is the default
(``docs/research/tokenization.md``). Nothing here stems, lemmatises or drops stop words.
"""

import importlib
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from importlib.metadata import version
from typing import NamedTuple, Protocol

from persian_dari.spec import NormalizerSpec
from persian_dari.transforms import DIACRITICS, DIGITS_TO_ASCII, VERBATIM, ZWNJ

_LETTER = r"(?:[^\W\d_]|[\u0300-\u036f\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed])"
_CODE_CHARS = r"[A-Za-z\d_\-/]*"

# Order matters: identifiers are tried before plain numbers and words.
_TOKEN = re.compile(
    "|".join(
        (
            rf"(?P<address>{VERBATIM.pattern})",
            r"(?P<ussd>[*#]+\d+(?:[*#]\d+)*#)",
            r"(?P<date>(?<!\d)(?:\d{4}(?P<sep1>[-/.])\d{1,2}(?P=sep1)\d{1,2}|\d{1,2}(?P<sep2>[-/.])\d{1,2}(?P=sep2)\d{4})(?!\d))",
            r"(?P<version>(?<![\d.])\d+(?:\.\d+){2,}(?![\d]))",
            r"(?P<phone>(?<![\w+])(?:(?:\+|[0۰٠]{2})\d{1,3}(?:[ \-]?\d{2,4}){2,4}"
            r"|[0۰٠]\d{2}(?:[ \-]?\d{3,4}){2})(?!\w))",
            rf"(?P<code>(?<![A-Za-z])(?={_CODE_CHARS}[A-Za-z])(?={_CODE_CHARS}\d)"
            r"[A-Za-z\d]+(?:[\-_/][A-Za-z\d]+)*)",
            r"(?P<number>\d+(?:[,٬]\d{3})*(?:[.٫]\d+)?)",
            rf"(?P<word>{_LETTER}(?:{_LETTER}|{ZWNJ}(?={_LETTER})|['’](?={_LETTER}))*)",
        )
    )
)

_PREFIXES = frozenset({"می", "نمی"})
_SUFFIXES = frozenset({"ها", "های", "هایی", "تر", "ترین"})


@dataclass(frozen=True, slots=True)
class Token:
    text: str  # as it appears in the retrieval-normalized text
    terms: tuple[str, ...]  # every form to index or search; terms[0] == text
    kind: str  # address | ussd | date | version | phone | code | number | word | compound
    start: int  # offsets in the retrieval-normalized text
    end: int


class Segment(NamedTuple):
    kind: str
    start: int
    end: int


class Segmenter(Protocol):
    """Splits normalized text. `name` goes into the spec id, so indexes are never mixed."""

    name: str

    def segment(self, text: str) -> list[Segment]: ...


class TokenizerError(RuntimeError):
    """A third-party tokenizer returned text that is not in its input."""


class RuleSegmenter:
    name = "rules"

    def segment(self, text: str) -> list[Segment]:
        return [
            Segment(str(match.lastgroup), match.start(), match.end())
            for match in _TOKEN.finditer(text)
        ]


class HazmSegmenter:
    """Hazm splits the words; identifiers and numbers still come from our rules.

    Optional: Hazm is not a platform dependency. Only word splitting is used.
    """

    def __init__(self, split: Callable[[str], Sequence[str]], library_version: str) -> None:
        self._split = split
        self.name = f"hazm-{library_version}"

    @classmethod
    def from_library(cls) -> "HazmSegmenter":
        hazm = importlib.import_module("hazm")  # ImportError if not installed
        tokenizer = hazm.WordTokenizer(join_verb_parts=False)
        return cls(tokenizer.tokenize, version("hazm"))

    def segment(self, text: str) -> list[Segment]:
        identifiers = [s for s in RuleSegmenter().segment(text) if s.kind != "word"]
        found = list(identifiers)
        cursor = 0
        for gap_end, next_start in [(s.start, s.end) for s in identifiers] + [(len(text),) * 2]:
            found.extend(self._words(text, cursor, gap_end))
            cursor = next_start
        return sorted(found, key=lambda s: s.start)

    def _words(self, text: str, start: int, end: int) -> list[Segment]:
        words: list[Segment] = []
        cursor = start
        for word in self._split(text[start:end]):
            at = text.find(word, cursor, end)
            if at < 0 or not word:
                raise TokenizerError(f"{self.name} returned {word!r}, not found in its input")
            cursor = at + len(word)
            if any(char.isalpha() for char in word):
                words.append(Segment("word", at, cursor))
        return words


def _strip_diacritics(term: str) -> str:
    return "".join(char for char in term if char not in DIACRITICS)


def _strip_zwnj(term: str) -> str:
    return term.replace(ZWNJ, "")


def _ascii_digits(term: str) -> str:
    return term.translate(DIGITS_TO_ASCII)


def _plain_number(term: str) -> str:
    return term.replace(",", "").replace("٬", "").replace("٫", ".")


def _digits_only(term: str) -> str:
    return term.replace(" ", "").replace("-", "")


def _expand(text: str, kind: str, spec: NormalizerSpec) -> tuple[str, ...]:
    folds: list[Callable[[str], str]] = []
    if kind in {"word", "compound"}:
        if spec.diacritic_variants:
            folds.append(_strip_diacritics)
        if spec.zwnj_variants:
            folds.append(_strip_zwnj)
    if spec.digit_variants:
        folds.append(_ascii_digits)
        if kind == "number":
            folds.append(_plain_number)
        if kind == "phone":
            folds.append(_digits_only)
    if kind in {"word", "compound", "code", "address"}:
        folds.append(str.casefold)

    terms = [text]
    for fold in folds:
        for term in list(terms):
            variant = fold(term)
            if variant and variant not in terms:
                terms.append(variant)
    return tuple(terms)


def _compounds(text: str, tokens: list[Token], spec: NormalizerSpec) -> list[Token]:
    """Extra joined form for affixes typed with a space: 'می شود', 'کتاب ها'."""
    found: list[Token] = []
    for left, right in zip(tokens, tokens[1:], strict=False):
        if left.kind != "word" or right.kind != "word" or text[left.end : right.start] != " ":
            continue
        if left.text not in _PREFIXES and right.text not in _SUFFIXES:
            continue
        joined = f"{left.text}{ZWNJ}{right.text}"
        terms = _expand(joined, "compound", spec)
        found.append(
            Token(
                text[left.start : right.end],
                (text[left.start : right.end], *terms),
                "compound",
                left.start,
                right.end,
            )
        )
    return found


def tokenize(text: str, spec: NormalizerSpec, segmenter: Segmenter) -> tuple[Token, ...]:
    tokens: list[Token] = []
    for kind, start, end in segmenter.segment(text):
        surface = text[start:end]
        tokens.append(Token(surface, _expand(surface, kind, spec), kind, start, end))
    if spec.affix_compounds:
        tokens.extend(_compounds(text, tokens, spec))
        tokens.sort(key=lambda token: (token.start, token.end))
    return tuple(tokens)
