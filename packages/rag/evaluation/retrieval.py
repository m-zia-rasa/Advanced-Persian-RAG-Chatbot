"""The interface a retrieval candidate implements, and a deliberately simple baseline."""

import math
from collections import Counter
from collections.abc import Sequence
from typing import Protocol

from persian_dari import GlossaryExpander, Normalizer
from rag.evaluation.dataset import Unit


class Retriever(Protocol):
    name: str

    def search(self, question: str, k: int) -> Sequence[Unit]:
        """Best first."""


class LexicalBaseline:
    """BM25 over normalized search terms. No embeddings; a floor to compare real models with."""

    def __init__(
        self,
        units: Sequence[Unit],
        normalizer: Normalizer | None = None,
        expander: GlossaryExpander | None = None,
    ) -> None:
        self.name = "lexical-bm25" + ("+glossary" if expander else "")
        self._units = tuple(units)
        self._normalizer = normalizer or Normalizer()
        self._expander = expander
        self._counts = [Counter(self._terms(f"{u.section}\n{u.text}")) for u in self._units]
        self._lengths = [sum(counts.values()) for counts in self._counts]
        self._average = sum(self._lengths) / len(self._lengths)
        self._frequency = Counter(term for counts in self._counts for term in counts)

    def _terms(self, text: str) -> list[str]:
        tokens = self._normalizer.normalize(text).lexical_tokens
        return [term for token in tokens for term in token.terms]

    def search(self, question: str, k: int) -> list[Unit]:
        terms = set(self._terms(question))
        if self._expander:
            for expansion in self._expander.expand(question):
                for alternative in expansion.alternatives:
                    terms.update(self._terms(alternative))
        scored = []
        for unit, counts, length in zip(self._units, self._counts, self._lengths, strict=True):
            score = 0.0
            for term in sorted(terms):  # fixed order: identical float sums on every run
                tf = counts[term]
                if tf:
                    n = self._frequency[term]
                    idf = math.log(1 + (len(self._units) - n + 0.5) / (n + 0.5))
                    score += idf * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * length / self._average))
            if score > 0:
                scored.append((-score, unit.id, unit))
        return [unit for _, _, unit in sorted(scored, key=lambda item: item[:2])[:k]]
