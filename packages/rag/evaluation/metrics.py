"""Retrieval metrics with binary relevance. A gold source counts once, however often found."""

import math
from collections.abc import Sequence

from rag.evaluation.dataset import GoldSource, Unit


def _gains(ranked: Sequence[Unit], gold: Sequence[GoldSource]) -> list[int]:
    """Per rank: how many not-yet-found gold sources this unit covers."""
    remaining = list(dict.fromkeys(gold))
    gains = []
    for unit in ranked:
        found = [source for source in remaining if unit.covers(source)]
        for source in found:
            remaining.remove(source)
        gains.append(len(found))
    return gains


def recall_at(ranked: Sequence[Unit], gold: Sequence[GoldSource], k: int) -> float:
    return sum(_gains(ranked[:k], gold)) / len(set(gold))


def precision_at(ranked: Sequence[Unit], gold: Sequence[GoldSource], k: int) -> float:
    return sum(any(unit.covers(source) for source in gold) for unit in ranked[:k]) / k


def reciprocal_rank(ranked: Sequence[Unit], gold: Sequence[GoldSource], k: int = 10) -> float:
    for rank, unit in enumerate(ranked[:k], start=1):
        if any(unit.covers(source) for source in gold):
            return 1 / rank
    return 0.0


def ndcg_at(ranked: Sequence[Unit], gold: Sequence[GoldSource], k: int = 10) -> float:
    dcg = sum(min(gain, 1) / math.log2(i + 2) for i, gain in enumerate(_gains(ranked[:k], gold)))
    ideal = sum(1 / math.log2(i + 2) for i in range(min(len(set(gold)), k)))
    return dcg / ideal
