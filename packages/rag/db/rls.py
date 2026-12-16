"""Row-level security helpers (step 1.6).

Three database roles exist (created by migration 0003):

* ``rag_app``  - runtime role for tenant work. Every table is protected by a policy that compares
  ``tenant_id`` with the transaction-local setting ``app.tenant_id``. No setting => no rows.
* ``rag_auth`` - narrow read access to identity tables (users, memberships, tenants) so that a
  request can be authenticated *before* its tenant is known; it can also append audit events.
* the connection/owner role (migrations, platform tasks) - never used for tenant requests.

The application connects with its normal login and switches role per transaction with
``SET LOCAL ROLE``; the switch and the tenant setting end automatically with the transaction, so a
pooled connection can never carry tenant A's context into tenant B's request.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

APP_ROLE = "rag_app"
AUTH_ROLE = "rag_auth"
TENANT_SETTING = "app.tenant_id"


def begin_tenant_scope(session: Session, tenant_id: uuid.UUID) -> None:
    """Switch the current transaction to the runtime role bound to ``tenant_id``."""
    session.execute(text(f"SET LOCAL ROLE {APP_ROLE}"))
    session.execute(
        text("SELECT set_config(:name, :value, true)"),
        {"name": TENANT_SETTING, "value": str(tenant_id)},
    )


def begin_auth_scope(session: Session) -> None:
    """Switch the current transaction to the identity-lookup role (no tenant)."""
    session.execute(text(f"SET LOCAL ROLE {AUTH_ROLE}"))


@contextmanager
def tenant_session(factory: sessionmaker[Session], tenant_id: uuid.UUID) -> Iterator[Session]:
    """A session whose single transaction is confined to one tenant by RLS."""
    with factory() as session, session.begin():
        begin_tenant_scope(session, tenant_id)
        yield session


@contextmanager
def auth_session(factory: sessionmaker[Session]) -> Iterator[Session]:
    with factory() as session, session.begin():
        begin_auth_scope(session)
        yield session
