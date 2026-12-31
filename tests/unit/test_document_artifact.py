"""Step 3.1: the DocumentArtifact structure, its round trip and its published JSON schema."""

from datetime import date
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from rag.ingestion.artifact import (
    SCHEMA_VERSION,
    BoundingBox,
    CellPosition,
    DocumentArtifact,
    Metadata,
    Node,
    NodeType,
    ParserInfo,
    ParseWarning,
    SourceInfo,
    json_schema_text,
)

ROOT = Path(__file__).resolve().parents[2]


def node(identifier: str, order: int, **kwargs: Any) -> Node:
    values: dict[str, Any] = {
        "id": identifier,
        "order": order,
        "type": NodeType.PARAGRAPH,
        "original_text": "كتاب",
        "normalized_text": "کتاب",
    }
    return Node(**(values | kwargs))


def artifact(*nodes: Node, **kwargs: Any) -> DocumentArtifact:
    values: dict[str, Any] = {
        "source": SourceInfo(source_type="pdf", sha256="a" * 64, size_bytes=1),
        "parser": ParserInfo(name="test", version="1"),
        "normalizer_spec_id": "persian-dari@1.0.0+x",
        "nodes": nodes,
    }
    return DocumentArtifact(**(values | kwargs))


def test_round_trip_keeps_every_field_and_the_original_text() -> None:
    table = node("t", 1, type=NodeType.TABLE, page=2)
    cell = node(
        "c",
        2,
        type=NodeType.TABLE_CELL,
        parent_id="t",
        page=2,
        bbox=BoundingBox(x0=0, y0=0, x1=1.5, y1=2),
        cell=CellPosition(row=0, column=1, column_span=2, is_header=True),
        heading_path=("فصل ۱", "قیمت‌ها"),
        char_start=0,
        char_end=4,
        confidence=0.5,
    )
    first = artifact(
        node("h", 0, type=NodeType.HEADING, page=1),
        table,
        cell,
        page_count=2,
        metadata=Metadata(title="عنوان", effective_date=date(2026, 1, 1)),
        warnings=(ParseWarning(code="low_text", message="متن کم", page=2, node_id="c"),),
    )
    again = DocumentArtifact.from_json(first.to_json())
    assert again == first
    assert again.to_json() == first.to_json()
    assert again.schema_version == SCHEMA_VERSION
    assert again.nodes[2].original_text == "كتاب"


@pytest.mark.parametrize(
    ("nodes", "kwargs", "message"),
    [
        ([node("a", 0), node("a", 1)], {}, "duplicate"),
        ([node("a", 1), node("b", 1)], {}, "reading order"),
        ([node("a", 0, parent_id="b"), node("b", 1)], {}, "parent"),
        ([node("a", 0, page=3)], {"page_count": 2}, "beyond"),
        ([], {"warnings": (ParseWarning(code="x", message="m", node_id="no"),)}, "unknown node"),
    ],
)
def test_a_broken_tree_is_refused(nodes: list[Node], kwargs: dict[str, Any], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        artifact(*nodes, **kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"type": NodeType.TABLE_CELL},
        {"cell": CellPosition(row=0, column=0)},
        {"char_start": 1},
        {"char_start": 3, "char_end": 1},
        {"bbox": BoundingBox(x0=0, y0=0, x1=1, y1=1)},
        {"page": 0},
        {"confidence": 1.5},
        {"surprise": True},
    ],
)
def test_inconsistent_nodes_are_refused(kwargs: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        node("a", 0, **kwargs)


def test_reversed_box_and_other_schema_versions_are_refused() -> None:
    with pytest.raises(ValidationError):
        BoundingBox(x0=1, y0=0, x1=0, y1=0)
    with pytest.raises(ValidationError):
        artifact(schema_version="2.0")


def test_the_published_json_schema_matches_the_code() -> None:
    published = ROOT / "docs" / "schemas" / "document-artifact.schema.json"
    assert published.read_text(encoding="utf-8") == json_schema_text()
