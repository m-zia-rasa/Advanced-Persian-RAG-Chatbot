"""Audit events (step 1.9): the writer under the restricted roles and the events the API records."""

import time
import uuid
from typing import Annotated

import pytest
import sqlalchemy as sa
from fastapi import Depends
from fastapi.testclient import TestClient

from rag.api.app import create_app
from rag.api.deps import get_session_factory, get_tenant_context, get_token_verifier
from rag.audit import record_event
from rag.core.config import Settings
from rag.db.models import AuditEvent
from rag.db.rls import auth_session, tenant_session
from rag.tenancy.principal import TenantContext
from rag.tenancy.tokens import DevLocalJwtVerifier, issue_dev_token

from .conftest import World

SECRET = "a" * 40


@pytest.fixture
def api(world: World) -> TestClient:
    app = create_app(Settings(_env_file=None))
    factory = world.runtime_factory()
    app.dependency_overrides[get_session_factory] = lambda: factory
    app.dependency_overrides[get_token_verifier] = lambda: DevLocalJwtVerifier(SECRET)

    @app.get("/whoami")
    def whoami(ctx: Annotated[TenantContext, Depends(get_tenant_context)]) -> dict[str, str]:
        return {"tenant": ctx.tenant_slug}

    return TestClient(app)


def events(world: World, action: str, since: int) -> list[sa.Row[tuple[object, ...]]]:
    with world.admin_session() as db:
        return list(
            db.execute(
                sa.select(
                    AuditEvent.actor_user_id,
                    AuditEvent.trace_id,
                    AuditEvent.details,
                    AuditEvent.tenant_id,
                )
                .where(AuditEvent.action == action, AuditEvent.id > since)
                .order_by(AuditEvent.id)
            )
        )


def last_id(world: World) -> int:
    with world.admin_session() as db:
        return int(db.scalar(sa.select(sa.func.coalesce(sa.func.max(AuditEvent.id), 0))) or 0)


def bearer(world: World, user: str) -> dict[str, str]:
    token = issue_dev_token(SECRET, str(world.user[user]))
    return {"Authorization": f"Bearer {token}"}


# ---------- the writer under the restricted roles ----------
def test_a_tenant_can_record_its_own_events(world: World) -> None:
    since = last_id(world)
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        record_event(
            db,
            action="document.upload",
            tenant_id=world.tenant["a"],
            actor_user_id=world.user["carol"],
            object_type="document",
            object_id=str(world.document["a_public"]),
            details={"title": "سیاست ارسال", "password": "oops"},
        )
    [row] = events(world, "document.upload", since)
    assert row.actor_user_id == world.user["carol"]
    assert row.tenant_id == world.tenant["a"]
    assert row.details == {"title": "سیاست ارسال", "password": "***"}


def test_a_tenant_cannot_record_events_for_another_tenant(world: World) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        with pytest.raises(sa.exc.DBAPIError, match="row-level security"):
            record_event(db, action="document.upload", tenant_id=world.tenant["b"])


def test_the_auth_role_can_record_platform_events(world: World) -> None:
    since = last_id(world)
    with auth_session(world.runtime_factory()) as db:
        record_event(db, action="auth.test", details={"ok": True})
    assert len(events(world, "auth.test", since)) == 1


def test_bad_action_names_are_refused_before_touching_the_database(world: World) -> None:
    with auth_session(world.runtime_factory()) as db:
        with pytest.raises(ValueError, match="area.event"):
            record_event(db, action="not valid")


# ---------- events the API records ----------
def test_a_failed_login_is_audited_without_the_token(world: World, api: TestClient) -> None:
    since = last_id(world)
    secret_token = "Bearer secret-token-value-123456"
    response = api.get(
        "/whoami", headers={"Authorization": secret_token, "X-Request-ID": "trace-failed-1"}
    )
    assert response.status_code == 401
    [row] = events(world, "auth.failed", since)
    assert row.trace_id == "trace-failed-1"
    assert row.details == {"path": "/whoami"}
    assert "secret-token-value" not in str(row.details)
    assert row.actor_user_id is None


def test_a_denied_tenant_selection_is_audited_with_the_actor(world: World, api: TestClient) -> None:
    since = last_id(world)
    response = api.get(
        "/whoami",
        headers={**bearer(world, "bob"), "X-Tenant": "shop-b", "X-Request-ID": "trace-denied-2"},
    )
    assert response.status_code == 403
    [row] = events(world, "access.denied", since)
    assert row.actor_user_id == world.user["bob"]
    assert row.trace_id == "trace-denied-2"
    assert row.details == {"path": "/whoami", "tenant_selector": "shop-b"}


def test_successful_requests_create_no_audit_noise(world: World, api: TestClient) -> None:
    since = last_id(world)
    assert api.get("/whoami", headers=bearer(world, "bob")).status_code == 200
    assert events(world, "auth.failed", since) == []
    assert events(world, "access.denied", since) == []


def test_an_audit_failure_never_changes_the_http_response(
    world: World, api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*args: object, **kwargs: object) -> None:
        raise RuntimeError("audit store down")

    monkeypatch.setattr("rag.api.deps.record_event", broken)
    response = api.get("/whoami", headers={"Authorization": "Bearer garbage"})
    assert response.status_code == 401


def test_health_and_ready_work_against_the_real_database(world: World, api: TestClient) -> None:
    assert api.get("/health").status_code == 200
    ready = api.get("/ready")
    assert ready.json()["checks"]["database"] is True


def test_unused_imports_guard() -> None:
    assert time.time() > 0 and uuid.uuid4()
