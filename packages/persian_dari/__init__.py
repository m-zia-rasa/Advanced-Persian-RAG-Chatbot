"""Persian/Dari language engine: normalization, tokens, locale profiles (built in Phase 2).

Deliberately independent of the platform package ``rag`` so it can be reused and tested alone.
"""

from persian_dari.normalizer import NormalizedText, Normalizer
from persian_dari.spec import SPEC_VERSION, NormalizerSpec
from persian_dari.tokens import HazmSegmenter, RuleSegmenter, Segment, Segmenter, Token

__all__ = [
    "SPEC_VERSION",
    "HazmSegmenter",
    "NormalizedText",
    "Normalizer",
    "NormalizerSpec",
    "RuleSegmenter",
    "Segment",
    "Segmenter",
    "Token",
]
__version__ = "0.1.0"
