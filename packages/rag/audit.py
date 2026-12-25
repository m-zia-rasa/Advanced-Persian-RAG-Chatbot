"""Audit trail writer (append-only table ``audit_event``).

Uses a plain INSERT **without RETURNING**: the runtime roles may append to the table but have no
SELECT privilege on it for platform events (decision D-037, learning L-010). Details are redacted:
values under sensitive keys are never stored.
"""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import Mapping
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

ACTION_PATTERN = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")  # e.g. "auth.failed"
SENSITIVE_KEYS = (
    "password",
    "passwd",
    "secret",
    "token",
    "authorization",
    "api_key",
    "apikey",
    "cookie",
)
MAX_STRING = 500


def redact(value: Any) -> Any:
    """Copy ``value`` with sensitive values replaced by ``***`` and long strings truncated."""
    if isinstance(value, Mapping):
        return {
            str(k): "***" if any(s in str(k).lower() for s in SENSITIVE_KEYS) else redact(v)
            for k, v in value.items()
        }
    if isinstance(value, list | tuple):
        return [redact(v) for v in value]
    if isinstance(value, str) and len(value) > MAX_STRING:
        return value[:MAX_STRING] + "...[truncated]"
    return value


def record_event(
    session: Session,
    *,
    action: str,
    tenant_id: uuid.UUID | None = None,
    actor_user_id: uuid.UUID | None = None,
    object_type: str | None = None,
    object_id: str | None = None,
    details: Mapping[str, Any] | None = None,
    trace_id: str | None = None,
) -> None:
    """Append one audit event inside the caller's transaction."""
    if not ACTION_PATTERN.fullmatch(action):
        raise ValueError("audit action must look like 'area.event'")
    session.execute(
        text(
            "INSERT INTO audit_event "
            "(tenant_id, actor_user_id, action, object_type, object_id, details, trace_id) "
            "VALUES (:tenant_id, :actor_user_id, :action, :object_type, :object_id, "
            "CAST(:details AS jsonb), :trace_id)"
        ),
        {
            "tenant_id": tenant_id,
            "actor_user_id": actor_user_id,
            "action": action,
            "object_type": object_type,
            "object_id": object_id,
            "details": json.dumps(redact(dict(details or {})), ensure_ascii=False, default=str),
            "trace_id": trace_id,
        },
    )
