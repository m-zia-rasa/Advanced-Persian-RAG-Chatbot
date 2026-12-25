"""Object store contract (ADR-012): immutable, content-hashed, tenant-prefixed objects.

Any backend (filesystem now, S3-compatible later) must pass the same contract tests
(``tests/unit/test_object_store.py``). Keys are *server-generated* identifiers such as
``documents/<document-id>/revisions/<n>/original``; user-supplied file names never become keys.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import BinaryIO, Protocol

_KEY_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*(/[A-Za-z0-9][A-Za-z0-9._-]*)*$")
_RESERVED_WINDOWS_NAMES = frozenset(
    {
        "con",
        "prn",
        "aux",
        "nul",
        *(f"com{i}" for i in range(1, 10)),
        *(f"lpt{i}" for i in range(1, 10)),
    }
)
MAX_KEY_LENGTH = 512


class ObjectStoreError(Exception):
    """Base class of object store errors."""


class InvalidKey(ObjectStoreError):
    pass


class ObjectNotFound(ObjectStoreError):
    pass


class ObjectExists(ObjectStoreError):
    """An object with this key but different content already exists (originals are immutable)."""


class ObjectTooLarge(ObjectStoreError):
    pass


class IntegrityMismatch(ObjectStoreError):
    """The stored bytes do not match the expected SHA-256."""


@dataclass(frozen=True)
class ObjectRef:
    tenant_id: uuid.UUID
    key: str
    sha256: str
    size: int


def validate_key(key: str) -> str:
    """Return ``key`` if it is a safe, portable relative key; raise ``InvalidKey`` otherwise."""
    if not key or len(key) > MAX_KEY_LENGTH or not _KEY_PATTERN.fullmatch(key):
        raise InvalidKey("invalid object key")
    for segment in key.split("/"):
        if (
            segment in {".", ".."}
            or segment.endswith(".")
            or segment.split(".")[0].lower() in _RESERVED_WINDOWS_NAMES
        ):
            raise InvalidKey("invalid object key")
    return key


def revision_key(document_id: uuid.UUID, revision_number: int) -> str:
    """Key of the original file of a document revision."""
    if revision_number < 1:
        raise ValueError("revision numbers start at 1")
    return f"documents/{document_id}/revisions/{revision_number}/original"


class ObjectStore(Protocol):
    def put(
        self, tenant_id: uuid.UUID, key: str, stream: BinaryIO, *, max_bytes: int | None = None
    ) -> ObjectRef:
        """Store ``stream``. Same key + same content is a no-op; same key + other content raises."""
        ...

    def read(self, tenant_id: uuid.UUID, key: str, *, expected_sha256: str | None = None) -> bytes:
        """Return the bytes; verify them against ``expected_sha256`` when given."""
        ...

    def exists(self, tenant_id: uuid.UUID, key: str) -> bool: ...

    def delete(self, tenant_id: uuid.UUID, key: str) -> None:
        """Delete one object (idempotent)."""
        ...

    def delete_prefix(self, tenant_id: uuid.UUID, prefix: str) -> int:
        """Delete every object whose key starts with ``prefix/``; return how many."""
        ...
