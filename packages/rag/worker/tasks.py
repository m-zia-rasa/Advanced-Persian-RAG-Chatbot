"""Tasks. More arrive with ingestion (Phase 3); these two are real and used for health checks."""

from __future__ import annotations

from celery import shared_task
from sqlalchemy import func, select

from rag.db.models import Document
from rag.worker.tenant_task import TenantTask


@shared_task(name="rag.ping")  # type: ignore[untyped-decorator]
def ping() -> str:
    """Liveness probe of the worker process (no tenant data)."""
    return "pong"


@shared_task(base=TenantTask, bind=True, name="rag.tenant.document_count")  # type: ignore[untyped-decorator]
def tenant_document_count(self: TenantTask, *, tenant_id: str) -> int:
    """Number of documents the *runtime role* can see for this tenant (proves tenant scoping)."""
    with self.tenant_scope() as session:
        return int(session.scalar(select(func.count()).select_from(Document)) or 0)
