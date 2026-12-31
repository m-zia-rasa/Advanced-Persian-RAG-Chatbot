"""Step 3.2 end to end: the real application, a real database with row-level security."""

import hashlib
import uuid
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from tests.integration.conftest import World

from rag.api.app import create_app
from rag.api.deps import get_session_factory, get_token_verifier
from rag.api.documents import get_object_store
from rag.core.config import Settings, get_settings
from rag.db.models import AuditEvent, Document, DocumentRevision
from rag.storage.filesystem import FilesystemObjectStore
from rag.tenancy.tokens import DevLocalJwtVerifier, issue_dev_token

SECRET = "upload-test-secret-0123456789-abcdefghij"
ROOT = Path(__file__).resolve().parents[2]
DOCX = ROOT / "evals" / "corpus_synthetic" / "shop" / "DOCX" / "shipping_policy.docx"
MAX_BYTES = 200_000


@pytest.fixture
def store(tmp_path: Path) -> FilesystemObjectStore:
    return FilesystemObjectStore(tmp_path / "objects")


@pytest.fixture
def settings() -> Settings:
    return Settings(max_upload_bytes=MAX_BYTES, max_tenant_storage_bytes=10**9)


@pytest.fixture
def api(world: World, store: FilesystemObjectStore, settings: Settings) -> Iterator[TestClient]:
    app = create_app(settings)
    factory = world.runtime_factory()
    verifier = DevLocalJwtVerifier(SECRET)
    app.dependency_overrides[get_session_factory] = lambda: factory
    app.dependency_overrides[get_token_verifier] = lambda: verifier
    app.dependency_overrides[get_object_store] = lambda: store
    app.dependency_overrides[get_settings] = lambda: settings
    with TestClient(app) as client:
        yield client


def upload(
    api: TestClient,
    world: World,
    data: bytes,
    name: str = "a.txt",
    user: str = "carol",
    headers: dict[str, str] | None = None,
    **params: str,
) -> Any:
    token = issue_dev_token(SECRET, str(world.user[user]))
    return api.post(
        "/documents",
        params={"file_name": name, **params},
        content=data,
        headers={"Authorization": f"Bearer {token}", **(headers or {})},
    )


def unique(label: str = "") -> bytes:
    return f"سیاست ارسال {label} {uuid.uuid4()}".encode()


def rows(world: World, model: Any, *where: Any) -> list[Any]:
    with world.admin_session() as db:
        return list(db.scalars(sa.select(model).where(*where)))


def stored_files(store_root: Path) -> list[Path]:
    return [p for p in (store_root / "objects").rglob("*") if p.is_file()]


def test_an_accepted_file_is_stored_unchanged_and_recorded(
    api: TestClient, world: World, store: FilesystemObjectStore
) -> None:
    data = DOCX.read_bytes()
    response = upload(api, world, data, "سیاست ارسال.docx", title="ارسال")
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["state"] == "uploaded" and body["duplicate"] is False
    assert body["report"]["validation"]["malware_scan"] == "not_configured"
    document_id = uuid.UUID(body["document_id"])
    (document,) = rows(world, Document, Document.id == document_id)
    assert (document.title, document.source_type, document.status) == ("ارسال", "docx", "draft")
    assert document.tenant_id == world.tenant["a"]
    (revision,) = rows(world, DocumentRevision, DocumentRevision.document_id == document_id)
    assert revision.size_bytes == len(data)
    kept = store.read(
        world.tenant["a"], revision.original_object_key, expected_sha256=revision.sha256
    )
    assert kept == data
    assert rows(world, AuditEvent, AuditEvent.object_id == str(document_id))


def test_the_same_bytes_are_not_stored_twice(api: TestClient, world: World, tmp_path: Path) -> None:
    data = unique()
    first = upload(api, world, data).json()
    second = upload(api, world, data, "other-name.txt", user="alice")
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    assert second.json()["document_id"] == first["document_id"]
    assert len(stored_files(tmp_path)) == 1


def test_another_tenant_gets_its_own_copy(api: TestClient, world: World) -> None:
    data = unique()
    first = upload(api, world, data).json()
    other = upload(api, world, data, user="dave")
    assert other.status_code == 201
    assert other.json()["document_id"] != first["document_id"]
    (document,) = rows(world, Document, Document.id == uuid.UUID(other.json()["document_id"]))
    assert document.tenant_id == world.tenant["b"]


@pytest.mark.parametrize(
    ("name", "data", "state", "code"),
    [
        ("bad.pdf", b"not a pdf", "failed", "content_mismatch"),
        ("x.pdf", b"%PDF-1.7\n<</Encrypt 1 0 R>>\n%%EOF", "quarantined", "encrypted"),
    ],
)
def test_broken_and_suspicious_files_are_kept_apart_with_a_report(
    api: TestClient, world: World, name: str, data: bytes, state: str, code: str
) -> None:
    response = upload(api, world, data + f"\n%{uuid.uuid4()}\n%%EOF".encode(), name)
    assert response.status_code == 422, response.text
    assert response.json()["state"] == state
    assert response.json()["report"]["validation"]["problems"][0]["code"] == code
    revision_id = uuid.UUID(response.json()["revision_id"])
    (revision,) = rows(world, DocumentRevision, DocumentRevision.id == revision_id)
    assert revision.state == state


@pytest.mark.parametrize(
    ("name", "data", "headers", "status", "code"),
    [
        ("tool.exe", b"MZ", {}, 415, "unsupported_type"),
        ("a.txt", b"x", {"Content-Type": "image/png"}, 415, "mime_mismatch"),
        ("a.txt", b"x" * (MAX_BYTES + 1), {}, 413, "too_large"),
    ],
)
def test_unsupported_and_oversized_files_are_not_stored(
    api: TestClient,
    world: World,
    tmp_path: Path,
    name: str,
    data: bytes,
    headers: dict[str, str],
    status: int,
    code: str,
) -> None:
    response = upload(api, world, data, name, headers=headers)
    assert response.status_code == status
    assert response.json()["problems"][0]["code"] == code
    assert stored_files(tmp_path) == []


def test_the_size_limit_also_holds_without_a_declared_length(
    api: TestClient, world: World, tmp_path: Path
) -> None:
    def chunks() -> Iterator[bytes]:
        for _ in range(5):
            yield b"x" * 50_000

    token = issue_dev_token(SECRET, str(world.user["carol"]))
    response = api.post(
        "/documents",
        params={"file_name": "a.txt"},
        content=chunks(),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 413
    assert stored_files(tmp_path) == []


def test_the_tenant_quota_is_enforced(
    api: TestClient, world: World, tmp_path: Path, settings: Settings
) -> None:
    api.app.dependency_overrides[get_settings] = lambda: Settings(  # type: ignore[attr-defined]
        max_tenant_storage_bytes=1
    )
    response = upload(api, world, unique())
    assert response.status_code == 413
    assert response.json()["problems"][0]["code"] == "quota_exceeded"
    assert stored_files(tmp_path) == []


@pytest.mark.parametrize(("user", "status"), [("bob", 403), ("hank", 403), ("frank", 403)])
def test_only_editors_and_above_may_upload(
    api: TestClient, world: World, tmp_path: Path, user: str, status: int
) -> None:
    assert upload(api, world, unique(), user=user).status_code == status
    assert stored_files(tmp_path) == []


def test_no_credentials_no_upload(api: TestClient) -> None:
    response = api.post("/documents", params={"file_name": "a.txt"}, content=b"x")
    assert response.status_code == 401


def test_a_path_in_the_file_name_is_dropped(api: TestClient, world: World) -> None:
    response = upload(api, world, unique(), "..\\..\\etc/\u202epasswd.txt")
    assert response.status_code == 201
    assert response.json()["report"]["upload"]["file_name"] == "passwd.txt"


def test_a_failed_database_write_leaves_no_file_behind(
    api: TestClient, world: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*args: Any, **kwargs: Any) -> None:
        raise RuntimeError("database gone")  # happens after the bytes are on disk

    monkeypatch.setattr("rag.ingestion.upload.record_event", fail)
    data = unique()
    with pytest.raises(RuntimeError):
        upload(api, world, data)
    assert stored_files(tmp_path) == []
    digest = hashlib.sha256(data).hexdigest()
    assert rows(world, DocumentRevision, DocumentRevision.sha256 == digest) == []


def test_identical_uploads_at_the_same_time_create_one_document(
    api: TestClient, world: World, tmp_path: Path
) -> None:
    data = unique()
    with ThreadPoolExecutor(max_workers=6) as pool:
        responses = list(pool.map(lambda _: upload(api, world, data), range(6)))
    assert sorted(r.status_code for r in responses) == [200] * 5 + [201]
    assert len({r.json()["document_id"] for r in responses}) == 1
    assert len(stored_files(tmp_path)) == 1
