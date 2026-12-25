"""Filesystem backend: ``<root>/<tenant-id>/<key>`` with atomic, hash-verified writes."""

from __future__ import annotations

import hashlib
import os
import shutil
import uuid
from pathlib import Path
from typing import BinaryIO

from rag.core.config import Settings
from rag.storage.base import (
    IntegrityMismatch,
    ObjectExists,
    ObjectNotFound,
    ObjectRef,
    ObjectStore,
    ObjectTooLarge,
    validate_key,
)

CHUNK = 1024 * 1024


def _sha256_of_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


class FilesystemObjectStore:
    def __init__(self, root: str | Path) -> None:
        self._root = Path(root).resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    def _tenant_dir(self, tenant_id: uuid.UUID) -> Path:
        return self._root / str(tenant_id)

    def _path(self, tenant_id: uuid.UUID, key: str) -> Path:
        base = self._tenant_dir(tenant_id)
        candidate = (base / validate_key(key)).resolve()
        if not candidate.is_relative_to(base.resolve()):  # symlink or traversal escape
            raise ObjectNotFound("object not found")
        return candidate

    def put(
        self, tenant_id: uuid.UUID, key: str, stream: BinaryIO, *, max_bytes: int | None = None
    ) -> ObjectRef:
        target = self._path(tenant_id, key)
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.parent / f".tmp-{uuid.uuid4().hex}"
        digest, size = hashlib.sha256(), 0
        try:
            with temp.open("wb") as out:
                for chunk in iter(lambda: stream.read(CHUNK), b""):
                    size += len(chunk)
                    if max_bytes is not None and size > max_bytes:
                        raise ObjectTooLarge(f"object larger than {max_bytes} bytes")
                    digest.update(chunk)
                    out.write(chunk)
                out.flush()
                os.fsync(out.fileno())
            sha = digest.hexdigest()
            if target.exists():
                if _sha256_of_file(target) == sha:
                    return ObjectRef(tenant_id, key, sha, size)
                raise ObjectExists("an object with different content exists under this key")
            os.replace(temp, target)  # atomic on the same filesystem
            return ObjectRef(tenant_id, key, sha, size)
        finally:
            temp.unlink(missing_ok=True)

    def read(self, tenant_id: uuid.UUID, key: str, *, expected_sha256: str | None = None) -> bytes:
        path = self._path(tenant_id, key)
        if not path.is_file():
            raise ObjectNotFound("object not found")
        data = path.read_bytes()
        if expected_sha256 is not None and hashlib.sha256(data).hexdigest() != expected_sha256:
            raise IntegrityMismatch("stored object does not match the expected hash")
        return data

    def exists(self, tenant_id: uuid.UUID, key: str) -> bool:
        try:
            return self._path(tenant_id, key).is_file()
        except ObjectNotFound:
            return False

    def delete(self, tenant_id: uuid.UUID, key: str) -> None:
        try:
            self._path(tenant_id, key).unlink(missing_ok=True)
        except ObjectNotFound:
            return

    def delete_prefix(self, tenant_id: uuid.UUID, prefix: str) -> int:
        folder = self._path(tenant_id, prefix)
        if not folder.is_dir():
            return 0
        count = sum(1 for p in folder.rglob("*") if p.is_file())
        shutil.rmtree(folder)
        return count


def make_object_store(settings: Settings) -> ObjectStore:
    """Build the configured backend (only ``filesystem`` exists in V1, D-038)."""
    return FilesystemObjectStore(settings.object_store_path)
