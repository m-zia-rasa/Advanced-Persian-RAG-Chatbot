"""JSONL evaluation cases and corpus units. Schema: docs/templates/eval-case.schema.json."""

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

LanguageProfile = Literal["fa-AF", "fa-IR", "mixed", "ar", "en"]
Category = Literal[
    "faq_fact", "exact_id", "table", "multi_hop", "compound", "ambiguous", "partial",
    "conflicting", "stale", "unanswerable", "live_data", "multilingual", "multi_turn",
    "injection", "acl_denied", "cross_tenant",
]  # fmt: skip
Status = Literal[
    "answered", "partially_answered", "conflicting_sources", "insufficient_evidence",
    "stale_evidence", "requires_live_data", "clarification_needed", "access_denied",
    "out_of_scope",
]  # fmt: skip


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Turn(_Strict):
    role: Literal["user", "assistant"]
    content: str


class GoldSource(_Strict):
    document: str
    revision: str | None = None
    page: int | str | None = None
    section: str | None = None
    chunk_hint: str | None = None


class EvalCase(_Strict):
    id: str
    language_profile: LanguageProfile
    category: Category
    question: str = Field(min_length=1)
    answerable: bool
    split: Literal["dev", "test", "red_team"]
    synthetic: bool = False
    history: tuple[Turn, ...] = ()
    expected_status: Status | None = None
    expected_answer: str | None = None
    subquestions: tuple[str, ...] = ()
    gold_sources: tuple[GoldSource, ...] = ()
    tags: tuple[str, ...] = ()
    reviewers: tuple[str, ...] = ()
    review_status: Literal["draft", "reviewed", "adjudicated"] | None = None


class Unit(_Strict):
    """One retrievable piece of reference text (a section of a document)."""

    id: str
    document: str
    section: str
    text: str = Field(min_length=1)

    def covers(self, gold: GoldSource) -> bool:
        return self.document == gold.document and gold.section in (None, self.section)


def _load[T: _Strict](path: Path, model: type[T]) -> tuple[T, ...]:
    items: list[T] = []
    seen: set[str] = set()
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            item = model.model_validate_json(line)
        except ValidationError as error:
            raise ValueError(f"{path.name} line {number}: {error}") from error
        identifier: str = item.id  # type: ignore[attr-defined]
        if identifier in seen:
            raise ValueError(f"{path.name} line {number}: duplicate id {identifier!r}")
        seen.add(identifier)
        items.append(item)
    if not items:
        raise ValueError(f"{path.name} is empty")
    return tuple(items)


def load_cases(path: Path) -> tuple[EvalCase, ...]:
    return _load(path, EvalCase)


def load_units(path: Path) -> tuple[Unit, ...]:
    return _load(path, Unit)


def check_gold_sources(cases: tuple[EvalCase, ...], units: tuple[Unit, ...]) -> None:
    """A gold source that no unit can satisfy would silently lower every score."""
    for case in cases:
        for gold in case.gold_sources:
            if not any(unit.covers(gold) for unit in units):
                raise ValueError(f"{case.id}: no unit for {gold.document} / {gold.section}")
