"""Persian/Dari language engine: normalization, tokens, locale profiles (built in Phase 2).

Deliberately independent of the platform package ``rag`` so it can be reused and tested alone.
"""

from persian_dari.glossary import Expansion, Glossary, GlossaryEntry, GlossaryExpander
from persian_dari.locales import LocaleProfile, LocaleRegistry, default_locales, parse_locales
from persian_dari.normalizer import NormalizedText, Normalizer
from persian_dari.spec import SPEC_VERSION, NormalizerSpec
from persian_dari.tokens import HazmSegmenter, RuleSegmenter, Segment, Segmenter, Token

__all__ = [
    "SPEC_VERSION",
    "Expansion",
    "Glossary",
    "GlossaryEntry",
    "GlossaryExpander",
    "HazmSegmenter",
    "LocaleProfile",
    "LocaleRegistry",
    "NormalizedText",
    "Normalizer",
    "NormalizerSpec",
    "RuleSegmenter",
    "Segment",
    "Segmenter",
    "Token",
    "default_locales",
    "parse_locales",
]
__version__ = "0.1.0"
