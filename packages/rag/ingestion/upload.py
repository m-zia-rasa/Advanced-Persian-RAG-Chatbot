"""Store an uploaded file and record it as a new document (step 3.2).

One transaction per upload, confined to the tenant. Uploads of one tenant are serialised so that
two identical or quota-breaking uploads cannot slip through together. If anything fails after the
bytes were stored, they are removed again.
"""

import hashlib
import io
import uuid
from dataclasses import dataclass
from typing import Any

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from rag.audit import record_event
from rag.core.enums import RevisionState
from rag.db.models import Document, DocumentRevision
from rag.db.rls import tenant_session
from rag.ingestion.validation import Verdict
from rag.storage.base import ObjectStore, revision_key
from rag.tenancy.acl import document_visibility_filter
from rag.tenancy.principal import TenantContext

_STATE = {
    "accepted": RevisionState.UPLOADED,
    "failed": RevisionState.FAILED,
    "quarantined": RevisionState.QUARANTINED,
}


class QuotaExceeded(Exception):
    """The tenant's storage limit would be passed."""


@dataclass(frozen=True)
class StoredUpload:
    document_id: uuid.UUID
    revision_id: uuid.UUID
    state: str
    report: dict[str, Any]
    duplicate: bool = False


def register_upload(
    factory: sessionmaker[Session],
    store: ObjectStore,
    context: TenantContext,
    *,
    data: bytes,
    verdict: Verdict,
    file_name: str,
    title: str,
    max_tenant_bytes: int,
    scanned: bool,
    trace_id: str | None = None,
) -> StoredUpload:
    if verdict.source_type is None or verdict.outcome == "rejected":
        raise ValueError("a rejected upload is never stored")
    digest = hashlib.sha256(data).hexdigest()
    stored_key: str | None = None
    try:
        with tenant_session(factory, context.tenant_id) as session:
            session.execute(
                sa.text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
                {"key": f"upload:{context.tenant_id}"},
            )
            existing = _find_duplicate(session, context, digest, verdict.source_type.value)
            if existing is not None:
                _audit(session, context, "document.duplicate_upload", existing.document_id,
                       {"sha256": digest}, trace_id)  # fmt: skip
                return existing

            used = session.scalar(
                sa.select(sa.func.coalesce(sa.func.sum(DocumentRevision.size_bytes), 0)).where(
                    DocumentRevision.tenant_id == context.tenant_id
                )
            )
            if int(used or 0) + len(data) > max_tenant_bytes:
                raise QuotaExceeded

            document_id, revision_id = uuid.uuid4(), uuid.uuid4()
            key = revision_key(document_id, 1)
            store.put(context.tenant_id, key, io.BytesIO(data))
            stored_key = key
            state = _STATE[verdict.outcome].value
            report: dict[str, Any] = {
                "upload": {"file_name": file_name},
                "validation": {
                    "outcome": verdict.outcome,
                    "problems": [vars(p) for p in verdict.problems],
                    "notes": [vars(n) for n in verdict.notes],
                    "malware_scan": "done" if scanned else "not_configured",
                },
            }
            session.add(
                Document(
                    id=document_id,
                    tenant_id=context.tenant_id,
                    title=title,
                    source_type=verdict.source_type.value,
                    created_by=context.user_id,
                )
            )
            session.flush()
            session.add(
                DocumentRevision(
                    id=revision_id,
                    tenant_id=context.tenant_id,
                    document_id=document_id,
                    revision_number=1,
                    state=state,
                    original_object_key=key,
                    sha256=digest,
                    size_bytes=len(data),
                    mime_type=verdict.mime_type,
                    quality_report=report,
                    created_by=context.user_id,
                )
            )
            session.flush()
            action = "document.uploaded" if verdict.outcome == "accepted" else "document.refused"
            details = {"state": state, "problems": [p.code for p in verdict.problems]}
            _audit(session, context, action, document_id, details, trace_id)
            result = StoredUpload(document_id, revision_id, state, report)
    except Exception:
        if stored_key is not None:
            store.delete(context.tenant_id, stored_key)
        raise
    return result


def _find_duplicate(
    session: Session, context: TenantContext, digest: str, source_type: str
) -> StoredUpload | None:
    """Only documents the uploader may see: a restricted document is not revealed."""
    row = session.execute(
        sa.select(Document.id, DocumentRevision)
        .join(DocumentRevision, DocumentRevision.document_id == Document.id)
        .where(
            document_visibility_filter(context),
            Document.source_type == source_type,
            DocumentRevision.sha256 == digest,
        )
        .order_by(DocumentRevision.created_at, DocumentRevision.id)
        .limit(1)
    ).first()
    if row is None:
        return None
    document_id, revision = row
    report = dict(revision.quality_report or {})
    return StoredUpload(document_id, revision.id, revision.state, report, duplicate=True)


def _audit(
    session: Session,
    context: TenantContext,
    action: str,
    document_id: uuid.UUID,
    details: dict[str, Any],
    trace_id: str | None,
) -> None:
    record_event(
        session,
        action=action,
        tenant_id=context.tenant_id,
        actor_user_id=context.user_id,
        object_type="document",
        object_id=str(document_id),
        details=details,
        trace_id=trace_id,
    )
