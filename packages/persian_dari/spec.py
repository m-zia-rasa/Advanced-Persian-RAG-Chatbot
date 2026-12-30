"""Versioned, serialisable description of how text is normalized (step 2.1)."""

import hashlib
import json
from dataclasses import asdict, dataclass, fields
from typing import Any

# Bump whenever the output of any transform or tokenizer rule changes.
# Indexes built with different spec ids must never be mixed.
SPEC_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class NormalizerSpec:
    """Every switch is independent. Defaults are the least destructive useful set."""

    version: str = SPEC_VERSION
    # Retrieval-normalized view
    presentation_forms: bool = True  # PDF-style Arabic presentation glyphs -> base letters
    nfc: bool = True
    remove_invisible: bool = True  # bidi controls, zero-width space/joiner, BOM, soft hyphen
    whitespace: bool = True
    join_hyphenation: bool = True  # Latin words split across lines
    yeh: bool = True
    kaf: bool = True
    alef_maksura: bool = True
    tatweel: bool = True
    zwnj_cleanup: bool = True  # only stray ZWNJ (next to a space, doubled, at the ends)
    remove_diacritics: bool = False  # off: offered as a search variant instead
    fold_digits: bool = False  # off: offered as a search variant instead
    # Extra lexical search forms (never change the text above)
    zwnj_variants: bool = True
    affix_compounds: bool = True
    digit_variants: bool = True
    diacritic_variants: bool = True

    def __post_init__(self) -> None:
        if self.version != SPEC_VERSION:
            raise ValueError(
                f"NormalizerSpec version {self.version!r} cannot be reproduced; "
                f"this code implements {SPEC_VERSION!r}"
            )
        for field in fields(self):
            if field.name != "version" and not isinstance(getattr(self, field.name), bool):
                raise TypeError(f"NormalizerSpec.{field.name} must be a bool")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))

    @classmethod
    def from_json(cls, payload: str) -> "NormalizerSpec":
        data = json.loads(payload)
        known = {field.name for field in fields(cls)}
        if not isinstance(data, dict) or set(data) != known:
            raise ValueError("NormalizerSpec JSON must contain exactly the known fields")
        return cls(**data)

    @property
    def spec_id(self) -> str:
        digest = hashlib.sha256(self.to_json().encode("utf-8")).hexdigest()[:12]
        return f"persian-dari@{self.version}+{digest}"
