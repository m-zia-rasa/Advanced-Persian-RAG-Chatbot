"""Persian/Dari language engine: normalization, tokens, locale profiles (built in Phase 2).

Deliberately independent of the platform package ``rag`` so it can be reused and tested alone.
"""

from persian_dari.normalizer import NormalizedText, Normalizer
from persian_dari.spec import SPEC_VERSION, NormalizerSpec
from persian_dari.tokens import Token

__all__ = ["SPEC_VERSION", "NormalizedText", "Normalizer", "NormalizerSpec", "Token"]
__version__ = "0.1.0"
