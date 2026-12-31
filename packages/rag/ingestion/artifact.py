"""``DocumentArtifact``: what every parser (DOCX, PDF, TXT, OCR) must produce (step 3.1).

The structure is versioned. Change ``SCHEMA_VERSION`` when a field changes meaning, and
regenerate ``docs/schemas/document-artifact.schema.json`` (a test compares them).
"""

import json
from datetime import date
from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from rag.core.enums import SourceType

SCHEMA_VERSION = "1.0"  # keep equal to the Literal in DocumentArtifact


class NodeType(StrEnum):
    TITLE = "title"
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    LIST_ITEM = "list_item"
    TABLE = "table"
    TABLE_ROW = "table_row"
    TABLE_CELL = "table_cell"
    CAPTION = "caption"
    FOOTNOTE = "footnote"
    FIGURE = "figure"
    PAGE_HEADER = "page_header"
    PAGE_FOOTER = "page_footer"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


class BoundingBox(_Strict):
    x0: float
    y0: float
    x1: float
    y1: float

    @model_validator(mode="after")
    def _ordered(self) -> Self:
        if self.x1 < self.x0 or self.y1 < self.y0:
            raise ValueError("bounding box corners are in the wrong order")
        return self


class CellPosition(_Strict):
    row: int = Field(ge=0)
    column: int = Field(ge=0)
    row_span: int = Field(default=1, ge=1)
    column_span: int = Field(default=1, ge=1)
    is_header: bool = False


class Node(_Strict):
    id: str = Field(min_length=1, max_length=64)
    type: NodeType
    order: int = Field(ge=0)  # reading order
    original_text: str  # shown as evidence; never modified
    normalized_text: str  # used for search only
    page: int | None = Field(default=None, ge=1)  # None when the format has no pages
    heading_path: tuple[str, ...] = ()
    parent_id: str | None = None
    bbox: BoundingBox | None = None
    cell: CellPosition | None = None
    char_start: int | None = Field(default=None, ge=0)
    char_end: int | None = Field(default=None, ge=0)
    confidence: float | None = Field(default=None, ge=0, le=1)  # OCR or extraction

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if (self.cell is not None) != (self.type is NodeType.TABLE_CELL):
            raise ValueError("exactly the table cells carry a cell position")
        if (self.char_start is None) != (self.char_end is None):
            raise ValueError("char_start and char_end belong together")
        if self.char_start is not None and (self.char_end or 0) < self.char_start:
            raise ValueError("char_end is before char_start")
        if self.bbox is not None and self.page is None:
            raise ValueError("a bounding box needs a page number")
        return self


class ParseWarning(_Strict):
    code: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    message: str
    severity: Literal["info", "warning", "error"] = "warning"
    page: int | None = Field(default=None, ge=1)
    node_id: str | None = None


class SourceInfo(_Strict):
    source_type: SourceType
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    size_bytes: int = Field(ge=0)
    file_name: str | None = None
    mime_type: str | None = None


class ParserInfo(_Strict):
    name: str = Field(min_length=1, max_length=100)
    version: str = Field(min_length=1, max_length=50)


class Metadata(_Strict):
    title: str | None = None
    author: str | None = None
    publisher: str | None = None
    language: str | None = None
    publication_date: date | None = None
    effective_date: date | None = None


class DocumentArtifact(_Strict):
    schema_version: Literal["1.0"] = "1.0"
    source: SourceInfo
    parser: ParserInfo
    normalizer_spec_id: str = Field(min_length=1)
    metadata: Metadata = Metadata()
    page_count: int | None = Field(default=None, ge=1)
    nodes: tuple[Node, ...] = ()
    warnings: tuple[ParseWarning, ...] = ()

    @model_validator(mode="after")
    def _tree(self) -> Self:
        seen: set[str] = set()
        previous = -1
        for node in self.nodes:
            if node.id in seen:
                raise ValueError(f"duplicate node id {node.id!r}")
            if node.order <= previous:
                raise ValueError("nodes must be listed in increasing reading order")
            if node.parent_id is not None and node.parent_id not in seen:
                raise ValueError(f"node {node.id!r}: parent must appear before its child")
            if self.page_count is not None and node.page and node.page > self.page_count:
                raise ValueError(f"node {node.id!r}: page is beyond page_count")
            seen.add(node.id)
            previous = node.order
        for warning in self.warnings:
            if warning.node_id is not None and warning.node_id not in seen:
                raise ValueError(f"warning refers to unknown node {warning.node_id!r}")
        return self

    def to_json(self) -> str:
        return self.model_dump_json()

    @classmethod
    def from_json(cls, payload: str) -> "DocumentArtifact":
        return cls.model_validate_json(payload)


def json_schema_text() -> str:
    schema = DocumentArtifact.model_json_schema()
    return json.dumps(schema, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
