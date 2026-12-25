"""Contract tests for object stores. A future S3 backend must pass the same class (ADR-012)."""

import hashlib
import io
import os
import uuid
from collections.abc import Callable
from pathlib import Path

import pytest

from rag.core.config import Settings
from rag.storage.base import (
    IntegrityMismatch,
    InvalidKey,
    ObjectExists,
    ObjectNotFound,
    ObjectStore,
    ObjectTooLarge,
    revision_key,
    validate_key,
)
from rag.storage.filesystem import FilesystemObjectStore, make_object_store

A, B = uuid.uuid4(), uuid.uuid4()
KEY = "documents/d1/revisions/1/original"
DATA = "سیاست ارسال و تحویل‌دهی".encode()


class ObjectStoreContract:
    """Subclass and provide the ``store`` fixture."""

    store: ObjectStore

    def test_put_then_read_round_trip_with_hash_and_size(self, store: ObjectStore) -> None:
        ref = store.put(A, KEY, io.BytesIO(DATA))
        assert ref.sha256 == hashlib.sha256(DATA).hexdigest()
        assert ref.size == len(DATA)
        assert (ref.tenant_id, ref.key) == (A, KEY)
        assert store.read(A, KEY) == DATA
        assert store.read(A, KEY, expected_sha256=ref.sha256) == DATA

    def test_putting_the_same_content_twice_is_idempotent(self, store: ObjectStore) -> None:
        first = store.put(A, KEY, io.BytesIO(DATA))
        assert store.put(A, KEY, io.BytesIO(DATA)) == first

    def test_originals_are_immutable(self, store: ObjectStore) -> None:
        store.put(A, KEY, io.BytesIO(DATA))
        with pytest.raises(ObjectExists):
            store.put(A, KEY, io.BytesIO(b"other content"))
        assert store.read(A, KEY) == DATA

    def test_hash_mismatch_is_detected_on_read(self, store: ObjectStore) -> None:
        store.put(A, KEY, io.BytesIO(DATA))
        with pytest.raises(IntegrityMismatch):
            store.read(A, KEY, expected_sha256="0" * 64)

    def test_missing_objects(self, store: ObjectStore) -> None:
        assert not store.exists(A, KEY)
        with pytest.raises(ObjectNotFound):
            store.read(A, KEY)

    def test_tenants_are_isolated_even_with_identical_keys(self, store: ObjectStore) -> None:
        store.put(A, KEY, io.BytesIO(b"tenant a"))
        store.put(B, KEY, io.BytesIO(b"tenant b"))
        assert store.read(A, KEY) == b"tenant a"
        assert store.read(B, KEY) == b"tenant b"
        store.delete(A, KEY)
        assert not store.exists(A, KEY)
        assert store.exists(B, KEY)

    def test_size_limit_is_enforced_while_streaming(self, store: ObjectStore) -> None:
        with pytest.raises(ObjectTooLarge):
            store.put(A, KEY, io.BytesIO(b"x" * 1000), max_bytes=999)
        assert not store.exists(A, KEY)

    def test_delete_is_idempotent(self, store: ObjectStore) -> None:
        store.put(A, KEY, io.BytesIO(DATA))
        store.delete(A, KEY)
        store.delete(A, KEY)
        assert not store.exists(A, KEY)

    def test_delete_prefix_removes_a_whole_document_for_one_tenant_only(
        self, store: ObjectStore
    ) -> None:
        for n in (1, 2):
            store.put(A, f"documents/d1/revisions/{n}/original", io.BytesIO(DATA))
        store.put(A, "documents/d2/revisions/1/original", io.BytesIO(DATA))
        store.put(B, "documents/d1/revisions/1/original", io.BytesIO(DATA))
        assert store.delete_prefix(A, "documents/d1") == 2
        assert not store.exists(A, "documents/d1/revisions/1/original")
        assert store.exists(A, "documents/d2/revisions/1/original")
        assert store.exists(B, "documents/d1/revisions/1/original")
        assert store.delete_prefix(A, "documents/d1") == 0

    @pytest.mark.parametrize(
        "bad_key",
        [
            "",
            "/absolute",
            "../escape",
            "a/../../escape",
            "a//b",
            "a/./b",
            "back\\slash",
            "with space",
            "نام-فارسی",
            "C:/windows",
            "trailing/",
            "con/file",
            "a/NUL.txt",
            "dot.",
            "x" * 600,
            "null\x00byte",
        ],
    )
    def test_unsafe_keys_are_refused(self, store: ObjectStore, bad_key: str) -> None:
        with pytest.raises(InvalidKey):
            store.put(A, bad_key, io.BytesIO(b"x"))
        with pytest.raises(InvalidKey):
            store.read(A, bad_key)


class TestFilesystemObjectStore(ObjectStoreContract):
    @pytest.fixture
    def store(self, tmp_path: Path) -> ObjectStore:
        return FilesystemObjectStore(tmp_path / "objects")

    def test_no_temporary_files_are_left_behind(self, tmp_path: Path) -> None:
        store = FilesystemObjectStore(tmp_path)
        store.put(A, KEY, io.BytesIO(DATA))
        with pytest.raises(ObjectTooLarge):
            store.put(A, "documents/d9/revisions/1/original", io.BytesIO(b"x" * 10), max_bytes=5)
        leftovers = [p for p in tmp_path.rglob(".tmp-*")]
        assert leftovers == []

    def test_large_content_is_hashed_in_chunks(self, tmp_path: Path) -> None:
        payload = os.urandom(3 * 1024 * 1024 + 17)
        ref = FilesystemObjectStore(tmp_path).put(A, KEY, io.BytesIO(payload))
        assert ref.sha256 == hashlib.sha256(payload).hexdigest()
        assert ref.size == len(payload)

    def test_symlink_escape_is_not_followed(self, tmp_path: Path) -> None:
        store = FilesystemObjectStore(tmp_path / "objects")
        outside = tmp_path / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("top secret")
        tenant_dir = tmp_path / "objects" / str(A)
        tenant_dir.mkdir(parents=True)
        try:
            (tenant_dir / "link").symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            pytest.skip("symlinks not available on this system")
        with pytest.raises(ObjectNotFound):
            store.read(A, "link/secret.txt")
        assert not store.exists(A, "link/secret.txt")


def test_keys_must_be_ascii_ids_not_user_file_names() -> None:
    assert validate_key("documents/3f2a/revisions/12/original")
    with pytest.raises(InvalidKey):
        validate_key("documents/سیاست.docx")


def test_revision_key_is_deterministic() -> None:
    doc = uuid.UUID("11111111-1111-1111-1111-111111111111")
    assert revision_key(doc, 3) == f"documents/{doc}/revisions/3/original"
    with pytest.raises(ValueError, match="start at 1"):
        revision_key(doc, 0)


def test_factory_builds_the_filesystem_backend(tmp_path: Path) -> None:
    settings: Callable[..., Settings] = lambda **kw: Settings(_env_file=None, **kw)  # noqa: E731
    store = make_object_store(settings(object_store_path=str(tmp_path / "x")))
    assert isinstance(store, FilesystemObjectStore)
    assert (tmp_path / "x").is_dir()
