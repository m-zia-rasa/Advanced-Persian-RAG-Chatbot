"""The one entry point: original text in, three immutable views out (steps 2.1 and 2.4)."""

from dataclasses import dataclass, field

from persian_dari.spec import NormalizerSpec
from persian_dari.tokens import RuleSegmenter, Segmenter, Token, tokenize
from persian_dari.transforms import apply_transforms, to_text


@dataclass(frozen=True, slots=True)
class NormalizedText:
    original: str  # never modified; this is the only text shown as evidence
    retrieval_normalized: str
    lexical_tokens: tuple[Token, ...]
    spec_id: str
    _spans: tuple[tuple[int, int], ...] = field(repr=False)

    def source_span(self, start: int, end: int) -> tuple[int, int]:
        """Map [start, end) of `retrieval_normalized` to a span of `original`."""
        if not 0 <= start < end <= len(self._spans):
            raise ValueError(f"span ({start}, {end}) is outside the normalized text")
        return self._spans[start][0], self._spans[end - 1][1]

    def source_text(self, token: Token) -> str:
        start, end = self.source_span(token.start, token.end)
        return self.original[start:end]

    def search_terms(self) -> tuple[str, ...]:
        """All terms of all tokens, first occurrence order, without duplicates."""
        return tuple(dict.fromkeys(term for token in self.lexical_tokens for term in token.terms))


class Normalizer:
    def __init__(
        self, spec: NormalizerSpec | None = None, segmenter: Segmenter | None = None
    ) -> None:
        self.spec = spec or NormalizerSpec()
        self.segmenter = segmenter or RuleSegmenter()

    @property
    def spec_id(self) -> str:
        """Identifies the rules and the word splitter that produced an index."""
        if self.segmenter.name == RuleSegmenter.name:
            return self.spec.spec_id
        return f"{self.spec.spec_id}/tok={self.segmenter.name}"

    def normalize(self, text: str) -> NormalizedText:
        cells = apply_transforms(text, self.spec)
        normalized = to_text(cells)
        return NormalizedText(
            original=text,
            retrieval_normalized=normalized,
            lexical_tokens=tokenize(normalized, self.spec, self.segmenter),
            spec_id=self.spec_id,
            _spans=tuple((cell.start, cell.end) for cell in cells),
        )
