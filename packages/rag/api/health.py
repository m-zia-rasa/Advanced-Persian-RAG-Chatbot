"""Unauthenticated liveness and readiness endpoints (no internal details in the responses)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

import redis
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from rag import __version__
from rag.core.config import get_settings
from rag.db.session import get_session_factory

router = APIRouter()
Check = Callable[[], bool]


def database_check(factory: sessionmaker[Session] | None = None) -> bool:
    try:
        with (factory or get_session_factory())() as session:
            session.execute(text("SELECT 1"))
    except Exception:
        return False
    return True


def queue_check() -> bool:
    secret = get_settings().redis_url
    if secret is None:
        return True  # no queue configured (development without workers)
    try:
        return bool(
            redis.Redis.from_url(secret.get_secret_value(), socket_connect_timeout=2).ping()
        )
    except redis.RedisError:
        return False


def get_checks() -> dict[str, Check]:
    return {"database": database_check, "queue": queue_check}


@router.get("/health")
def health() -> dict[str, str]:
    """Liveness: the process is up and can answer."""
    return {"status": "ok", "version": __version__}


@router.get("/ready", response_model=None)
def ready(checks: Annotated[dict[str, Check], Depends(get_checks)]) -> JSONResponse:
    """Readiness: dependencies are reachable. 503 when any check fails."""
    results = {name: check() for name, check in checks.items()}
    ok = all(results.values())
    return JSONResponse(
        {"status": "ready" if ok else "unavailable", "checks": results},
        status_code=200 if ok else 503,
    )
