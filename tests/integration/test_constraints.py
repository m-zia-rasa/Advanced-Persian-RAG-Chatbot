"""Database-level guarantees: isolation of references, immutability, append-only audit."""

import uuid

import pytest
import sqlalchemy as sa
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from rag.core.enums import RevisionState
from rag.db.models import (
    AuditEvent,
    Document,
    DocumentRevision,
    IngestionJob,
    Membership,
    Tenant,
    User,
)

SHA = "a" * 64


def make_tenant(db: Session, slug: str | None = None) -> Tenant:
    tenant = Tenant(slug=slug or f"t-{uuid.uuid4().hex[:8]}", name="Test tenant")
    db.add(tenant)
    db.flush()
    return tenant


def make_document(db: Session, tenant: Tenant, title: str = "سیاست ارسال") -> Document:
    doc = Document(tenant_id=tenant.id, title=title, source_type="docx")
    db.add(doc)
    db.flush()
    return doc


def make_revision(db: Session, doc: Document, number: int = 1) -> DocumentRevision:
    rev = DocumentRevision(
        tenant_id=doc.tenant_id,
        document_id=doc.id,
        revision_number=number,
        original_object_key=f"{doc.tenant_id}/{doc.id}/{number}",
        sha256=SHA,
        size_bytes=123,
    )
    db.add(rev)
    db.flush()
    return rev


# ---------- tenants and users ----------
@pytest.mark.parametrize("slug", ["ab", "-bad", "bad-", "Has-Upper", "has space", "x" * 64])
def test_tenant_slug_format_is_enforced(session: Session, slug: str) -> None:
    session.add(Tenant(slug=slug, name="x"))
    with pytest.raises(DBAPIError):  # CHECK violation, or "value too long" for 64 characters
        session.flush()


def test_tenant_slug_must_be_unique(session: Session) -> None:
    make_tenant(session, "same-slug")
    session.add(Tenant(slug="same-slug", name="other"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_tenant_defaults(session: Session) -> None:
    tenant = make_tenant(session)
    session.refresh(tenant)
    assert tenant.status == "active"
    assert tenant.language_profile == "fa-AF"
    assert tenant.created_at is not None


def test_user_email_is_unique_ignoring_case(session: Session) -> None:
    session.add(User(email="Admin@Example.com"))
    session.flush()
    session.add(User(email="admin@example.com"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_membership_role_must_be_known_and_unique_per_tenant(session: Session) -> None:
    tenant, user = make_tenant(session), User(email=f"{uuid.uuid4().hex}@example.com")
    session.add(user)
    session.flush()
    session.add(Membership(tenant_id=tenant.id, user_id=user.id, role="tenant_admin"))
    session.flush()
    session.add(Membership(tenant_id=tenant.id, user_id=user.id, role="end_user"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_membership_rejects_unknown_role(session: Session) -> None:
    tenant, user = make_tenant(session), User(email=f"{uuid.uuid4().hex}@example.com")
    session.add(user)
    session.flush()
    session.add(Membership(tenant_id=tenant.id, user_id=user.id, role="superhero"))
    with pytest.raises(IntegrityError):
        session.flush()


# ---------- documents and revisions ----------
def test_revision_cannot_point_at_a_document_of_another_tenant(session: Session) -> None:
    tenant_a, tenant_b = make_tenant(session), make_tenant(session)
    doc_a = make_document(session, tenant_a)
    session.add(
        DocumentRevision(
            tenant_id=tenant_b.id,
            document_id=doc_a.id,
            revision_number=1,
            original_object_key="k",
            sha256=SHA,
            size_bytes=1,
        )
    )
    with pytest.raises(IntegrityError):
        session.flush()


def test_active_revision_must_belong_to_the_same_document(session: Session) -> None:
    tenant = make_tenant(session)
    doc1, doc2 = make_document(session, tenant), make_document(session, tenant, "other")
    rev1 = make_revision(session, doc1)
    doc2.active_revision_id = rev1.id
    with pytest.raises(IntegrityError):
        session.flush()


def test_active_revision_of_the_same_document_is_accepted(session: Session) -> None:
    tenant = make_tenant(session)
    doc = make_document(session, tenant)
    rev = make_revision(session, doc)
    doc.active_revision_id = rev.id
    session.flush()
    assert doc.active_revision_id == rev.id


def test_revision_numbers_are_unique_per_document(session: Session) -> None:
    doc = make_document(session, make_tenant(session))
    make_revision(session, doc, 1)
    with pytest.raises(IntegrityError):
        make_revision(session, doc, 1)


@pytest.mark.parametrize(
    "changes",
    [{"sha256": "b" * 64}, {"size_bytes": 999}, {"original_object_key": "other"}],
)
def test_revision_original_file_columns_are_immutable(
    session: Session, changes: dict[str, object]
) -> None:
    rev = make_revision(session, make_document(session, make_tenant(session)))
    for key, value in changes.items():
        setattr(rev, key, value)
    with pytest.raises((DBAPIError, IntegrityError)):
        session.flush()


def test_revision_state_may_change(session: Session) -> None:
    rev = make_revision(session, make_document(session, make_tenant(session)))
    rev.state = RevisionState.PARSED.value
    session.flush()
    session.refresh(rev)
    assert rev.state == "parsed"


def test_revision_rejects_bad_hash_unknown_state_and_zero_number(session: Session) -> None:
    doc = make_document(session, make_tenant(session))
    for field, value in (("sha256", "xyz"), ("state", "bogus"), ("revision_number", 0)):
        kwargs: dict[str, object] = {
            "tenant_id": doc.tenant_id,
            "document_id": doc.id,
            "revision_number": 1,
            "original_object_key": "k",
            "sha256": SHA,
            "size_bytes": 1,
            field: value,
        }
        with pytest.raises(IntegrityError), session.begin_nested():
            session.add(DocumentRevision(**kwargs))
            session.flush()


# ---------- ingestion jobs ----------
def test_job_idempotency_key_is_unique_per_tenant(session: Session) -> None:
    tenant = make_tenant(session)
    rev = make_revision(session, make_document(session, tenant))
    session.add(IngestionJob(tenant_id=tenant.id, revision_id=rev.id, idempotency_key="k1"))
    session.flush()
    session.add(IngestionJob(tenant_id=tenant.id, revision_id=rev.id, idempotency_key="k1"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_job_cannot_reference_a_revision_of_another_tenant(session: Session) -> None:
    tenant_a, tenant_b = make_tenant(session), make_tenant(session)
    rev_a = make_revision(session, make_document(session, tenant_a))
    session.add(IngestionJob(tenant_id=tenant_b.id, revision_id=rev_a.id, idempotency_key="k"))
    with pytest.raises(IntegrityError):
        session.flush()


# ---------- audit trail ----------
def test_audit_event_can_be_appended(session: Session) -> None:
    session.add(AuditEvent(action="document.upload", details={"title": "x"}))
    session.flush()
    count = session.scalar(sa.select(sa.func.count()).select_from(AuditEvent))
    assert count == 1


def test_audit_event_cannot_be_updated_deleted_or_truncated(session: Session) -> None:
    session.add(AuditEvent(action="login"))
    session.flush()
    for statement in (
        "UPDATE audit_event SET action = 'changed'",
        "DELETE FROM audit_event",
        "TRUNCATE audit_event",
    ):
        with pytest.raises(DBAPIError), session.begin_nested():
            session.execute(sa.text(statement))
