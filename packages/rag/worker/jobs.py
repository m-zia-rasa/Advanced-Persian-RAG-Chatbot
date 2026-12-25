"""Idempotent job bookkeeping (table ``ingestion_job``), safe under concurrency.

``claim_job`` creates a job once per ``(tenant, idempotency_key)``. State changes are single
conditional UPDATE statements, so two workers can never both start the same job.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from rag.core.enums import JobState
from rag.db.models import IngestionJob

ALLOWED_FROM: dict[JobState, frozenset[JobState]] = {
    JobState.RUNNING: frozenset({JobState.QUEUED, JobState.FAILED}),
    JobState.SUCCEEDED: frozenset({JobState.RUNNING}),
    JobState.FAILED: frozenset({JobState.RUNNING}),
    JobState.CANCELLED: frozenset({JobState.QUEUED, JobState.FAILED}),
}


def claim_job(
    session: Session,
    *,
    tenant_id: uuid.UUID,
    revision_id: uuid.UUID,
    idempotency_key: str,
    trace_id: str | None = None,
) -> tuple[IngestionJob, bool]:
    """Return ``(job, created)``; repeated calls with the same key return the same job."""
    inserted = session.execute(
        insert(IngestionJob)
        .values(
            tenant_id=tenant_id,
            revision_id=revision_id,
            idempotency_key=idempotency_key,
            trace_id=trace_id,
        )
        .on_conflict_do_nothing(index_elements=["tenant_id", "idempotency_key"])
        .returning(IngestionJob.id)
    ).scalar_one_or_none()
    job = session.scalars(
        select(IngestionJob).where(
            IngestionJob.tenant_id == tenant_id, IngestionJob.idempotency_key == idempotency_key
        )
    ).one()
    return job, inserted is not None


def transition(
    session: Session,
    job_id: uuid.UUID,
    new_state: JobState,
    *,
    error_code: str | None = None,
    error_detail: str | None = None,
) -> bool:
    """Move a job to ``new_state`` if the current state allows it. Returns whether it moved."""
    allowed = [s.value for s in ALLOWED_FROM[new_state]]
    values: dict[str, object] = {"state": new_state.value}
    now = datetime.now(UTC)
    if new_state is JobState.RUNNING:
        values.update(started_at=now, attempt=IngestionJob.attempt + 1, finished_at=None)
    else:
        values.update(finished_at=now)
    if new_state is JobState.FAILED:
        values.update(error_code=error_code, error_detail=error_detail)
    elif new_state is JobState.SUCCEEDED:
        values.update(error_code=None, error_detail=None)
    moved = session.execute(
        update(IngestionJob)
        .where(IngestionJob.id == job_id, IngestionJob.state.in_(allowed))
        .values(**values)
        .returning(IngestionJob.id)
    ).scalar_one_or_none()
    return moved is not None
