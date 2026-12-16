"""End-to-end isolation through the HTTP layer (steps 1.4-1.7).

A tiny test application uses the real dependencies (token verification, server-side tenant
resolution, role checks, tenant-bound database session). The tests try to *forge* the tenant
through headers, query parameters and bodies and to read across tenants with buggy handlers.
"""

import time
import uuid
from typing import Annotated, Any

import jwt
import pytest
import sqlalchemy as sa
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from rag.api.deps import (
    get_session_factory,
    get_tenant_context,
    get_tenant_db,
    get_token_verifier,
    requires,
)
from rag.api.errors import register_error_handlers
from rag.db.models import Document
from rag.tenancy.acl import document_visibility_filter
from rag.tenancy.principal import TenantContext
from rag.tenancy.rbac import Action
from rag.tenancy.tokens import DEV_AUDIENCE, DEV_ISSUER, DevLocalJwtVerifier, issue_dev_token

from .conftest import World

SECRET = "t" * 40


@pytest.fixture
def api(world: World) -> TestClient:
    app = FastAPI()
    register_error_handlers(app)
    factory = world.runtime_factory()
    verifier = DevLocalJwtVerifier(SECRET)
    app.dependency_overrides[get_session_factory] = lambda: factory
    app.dependency_overrides[get_token_verifier] = lambda: verifier

    @app.get("/whoami")
    def whoami(ctx: Annotated[TenantContext, Depends(get_tenant_context)]) -> dict[str, str]:
        return {"tenant": ctx.tenant_slug, "role": ctx.role.value, "tenant_id": str(ctx.tenant_id)}

    @app.get("/documents")
    def documents(
        db: Annotated[Session, Depends(get_tenant_db)],
        ctx: Annotated[TenantContext, Depends(requires(Action.DOCUMENT_READ))],
        tenant_id: str | None = None,  # present only to prove that it is ignored
    ) -> list[str]:
        query = sa.select(Document.title).where(document_visibility_filter(ctx))
        return list(db.scalars(query.order_by(Document.title)))

    @app.get("/buggy/documents-of")
    def buggy_documents_of(
        tenant_id: uuid.UUID,
        db: Annotated[Session, Depends(get_tenant_db)],
    ) -> list[str]:
        """A deliberately careless handler that trusts a client-supplied tenant id."""
        return list(db.scalars(sa.select(Document.title).where(Document.tenant_id == tenant_id)))

    @app.post("/scope")
    def scope(
        body: dict[str, Any], ctx: Annotated[TenantContext, Depends(get_tenant_context)]
    ) -> dict[str, Any]:
        return {"tenant_id": str(ctx.tenant_id), "received": body}

    @app.post("/admin/users")
    def manage_users(
        ctx: Annotated[TenantContext, Depends(requires(Action.USER_MANAGE))],
    ) -> dict[str, str]:
        return {"ok": ctx.tenant_slug}

    return TestClient(app)


def auth(world: World, user: str, **kwargs: Any) -> dict[str, str]:
    token = issue_dev_token(SECRET, str(world.user[user]), **kwargs)
    return {"Authorization": f"Bearer {token}"}


# ---------- authentication ----------
def test_no_credentials_gives_401(api: TestClient) -> None:
    response = api.get("/whoami")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json() == {"detail": "unauthenticated"}


@pytest.mark.parametrize("header", ["Bearer garbage", "Basic abc", "Bearer ", "token"])
def test_malformed_credentials_give_401(api: TestClient, header: str) -> None:
    assert api.get("/whoami", headers={"Authorization": header}).status_code == 401


def test_expired_token_gives_401(api: TestClient, world: World) -> None:
    headers = auth(world, "bob", now=int(time.time()) - 7200, ttl_seconds=60)
    assert api.get("/whoami", headers=headers).status_code == 401


def test_token_signed_with_another_secret_gives_401(api: TestClient, world: World) -> None:
    now = int(time.time())
    payload = {
        "sub": str(world.user["bob"]),
        "iss": DEV_ISSUER,
        "aud": DEV_AUDIENCE,
        "iat": now,
        "exp": now + 600,
    }
    forged = jwt.encode(payload, "z" * 40, algorithm="HS256")
    assert api.get("/whoami", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_unknown_and_disabled_users_give_401(api: TestClient, world: World) -> None:
    ghost = issue_dev_token(SECRET, str(uuid.uuid4()))
    assert api.get("/whoami", headers={"Authorization": f"Bearer {ghost}"}).status_code == 401
    assert api.get("/whoami", headers=auth(world, "gina")).status_code == 401


# ---------- tenant resolution ----------
def test_a_member_is_placed_in_their_own_tenant(api: TestClient, world: World) -> None:
    response = api.get("/whoami", headers=auth(world, "bob"))
    assert response.status_code == 200
    assert response.json() == {
        "tenant": "shop-a",
        "role": "end_user",
        "tenant_id": str(world.tenant["a"]),
    }


def test_forged_tenant_header_is_forbidden(api: TestClient, world: World) -> None:
    response = api.get("/whoami", headers={**auth(world, "bob"), "X-Tenant": "shop-b"})
    assert response.status_code == 403
    assert response.json() == {"detail": "forbidden"}


def test_forged_header_by_tenant_id_is_forbidden_too(api: TestClient, world: World) -> None:
    headers = {**auth(world, "bob"), "X-Tenant": str(world.tenant["b"])}
    assert api.get("/whoami", headers=headers).status_code == 403


def test_unknown_tenant_gets_the_same_response_as_a_foreign_one(
    api: TestClient, world: World
) -> None:
    foreign = api.get("/whoami", headers={**auth(world, "bob"), "X-Tenant": "shop-b"})
    unknown = api.get("/whoami", headers={**auth(world, "bob"), "X-Tenant": "nothing-here"})
    assert (foreign.status_code, foreign.json()) == (unknown.status_code, unknown.json())


def test_multi_tenant_user_must_choose_and_can_only_choose_own_tenants(
    api: TestClient, world: World
) -> None:
    assert api.get("/whoami", headers=auth(world, "erin")).status_code == 400
    ok = api.get("/whoami", headers={**auth(world, "erin"), "X-Tenant": "shop-b"})
    assert ok.status_code == 200
    assert ok.json()["tenant"] == "shop-b"
    denied = api.get("/whoami", headers={**auth(world, "erin"), "X-Tenant": "shop-c"})
    assert denied.status_code == 403


@pytest.mark.parametrize("user", ["frank", "hank"])
def test_platform_admins_and_members_of_suspended_tenants_get_no_tenant(
    api: TestClient, world: World, user: str
) -> None:
    assert api.get("/whoami", headers=auth(world, user)).status_code == 403


# ---------- client-supplied tenant values never matter ----------
def test_query_parameter_cannot_change_the_scope(api: TestClient, world: World) -> None:
    response = api.get(
        "/documents", params={"tenant_id": str(world.tenant["b"])}, headers=auth(world, "bob")
    )
    assert response.status_code == 200
    assert response.json() == ["سیاست ارسال"]  # tenant A, visible to bob only


def test_request_body_cannot_change_the_scope(api: TestClient, world: World) -> None:
    response = api.post(
        "/scope", json={"tenant_id": str(world.tenant["b"])}, headers=auth(world, "bob")
    )
    assert response.json()["tenant_id"] == str(world.tenant["a"])


def test_a_careless_handler_still_cannot_read_another_tenant(api: TestClient, world: World) -> None:
    """RLS is the safety net: even a handler that trusts ``tenant_id`` finds nothing."""
    foreign = api.get(
        "/buggy/documents-of",
        params={"tenant_id": str(world.tenant["b"])},
        headers=auth(world, "bob"),
    )
    assert foreign.status_code == 200
    assert foreign.json() == []
    own = api.get(
        "/buggy/documents-of",
        params={"tenant_id": str(world.tenant["a"])},
        headers=auth(world, "bob"),
    )
    assert "Shop B policy" not in own.json()
    assert len(own.json()) == 3  # tenant A's rows (ACL is not applied by this careless handler)


# ---------- roles and ACL ----------
@pytest.mark.parametrize(
    ("user", "expected"),
    [("alice", 200), ("bob", 403), ("carol", 403), ("dave", 200)],
)
def test_role_checks(api: TestClient, world: World, user: str, expected: int) -> None:
    assert api.post("/admin/users", headers=auth(world, user)).status_code == expected


def test_document_visibility_follows_groups_and_roles(api: TestClient, world: World) -> None:
    assert api.get("/documents", headers=auth(world, "bob")).json() == ["سیاست ارسال"]
    assert api.get("/documents", headers=auth(world, "carol")).json() == ["سیاست ارسال", "مالی"]
    assert api.get("/documents", headers=auth(world, "alice")).json() == ["سیاست ارسال", "مالی"]
    assert api.get("/documents", headers=auth(world, "dave")).json() == ["Shop B policy"]


def test_alternating_tenants_on_pooled_connections_never_mix(api: TestClient, world: World) -> None:
    for _ in range(15):
        assert api.get("/documents", headers=auth(world, "bob")).json() == ["سیاست ارسال"]
        assert api.get("/documents", headers=auth(world, "dave")).json() == ["Shop B policy"]
