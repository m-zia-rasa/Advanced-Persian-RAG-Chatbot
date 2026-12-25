"""Base class for tasks that touch tenant data.

Rules: (1) a tenant task must be called with the keyword ``tenant_id`` (a UUID string); calls
without it are refused **when enqueued and again when executed**; (2) database work happens inside
``self.tenant_scope()`` which confines the transaction to that tenant with row-level security;
(3) tasks must be idempotent (``task_acks_late`` can deliver a task twice).
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from celery import Task
from sqlalchemy.orm import Session

from rag.db.rls import tenant_session
from rag.db.session import get_session_factory


class MissingTenantContext(Exception):
    """A tenant task was called without a valid ``tenant_id`` (never retried)."""


def require_tenant_id(kwargs: dict[str, Any] | None) -> uuid.UUID:
    value = (kwargs or {}).get("tenant_id")
    if value is None:
        raise MissingTenantContext("tenant tasks require the keyword argument tenant_id")
    try:
        return uuid.UUID(str(value))
    except ValueError as exc:
        raise MissingTenantContext("tenant_id is not a valid UUID") from exc


class TenantTask(Task):  # type: ignore[misc]
    abstract = True
    acks_late = True
    max_retries = 3
    retry_backoff = True
    retry_backoff_max = 300
    retry_jitter = True
    dont_autoretry_for = (MissingTenantContext,)

    def apply_async(
        self,
        args: tuple[Any, ...] | None = None,
        kwargs: dict[str, Any] | None = None,
        **options: Any,
    ) -> Any:
        tenant_id = require_tenant_id(kwargs)  # fail at enqueue time, not in the worker
        headers = dict(options.pop("headers", None) or {})
        headers["tenant_id"] = str(tenant_id)
        return super().apply_async(args, kwargs, headers=headers, **options)

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        self._tenant_id = require_tenant_id(kwargs)
        return super().__call__(*args, **kwargs)

    @contextmanager
    def tenant_scope(self) -> Iterator[Session]:
        """One transaction confined to the tenant this task was called for."""
        with tenant_session(get_session_factory(), self._tenant_id) as session:
            yield session
