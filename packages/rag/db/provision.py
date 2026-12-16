"""Create the restricted login role the application must use in staging/production.

Why: ``SET LOCAL ROLE rag_app`` confines a transaction, but a session logged in as a superuser (or
as the table owner) could undo it with ``RESET ROLE`` / ``SET ROLE``. The runtime login therefore
is a plain role with NOINHERIT membership in ``rag_app`` and ``rag_auth``: without ``SET ROLE`` it
has no table privileges at all, and it is not a member of any powerful role.
"""

from __future__ import annotations

import psycopg
from psycopg import sql


def provision_runtime_role(admin_url: str, name: str, password: str) -> None:
    """Create or update ``name`` (idempotent). Needs a role allowed to CREATE ROLE."""
    if len(password) < 16:
        raise ValueError("the runtime password must be at least 16 characters")
    options = sql.SQL("LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT")
    with psycopg.connect(admin_url, autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (name,)).fetchone()
        verb = sql.SQL("ALTER ROLE") if exists else sql.SQL("CREATE ROLE")
        conn.execute(
            sql.SQL("{} {} {} PASSWORD {}").format(
                verb, sql.Identifier(name), options, sql.Literal(password)
            )
        )
        for role in ("rag_app", "rag_auth"):
            conn.execute(
                sql.SQL("GRANT {} TO {} WITH INHERIT FALSE, SET TRUE").format(
                    sql.Identifier(role), sql.Identifier(name)
                )
            )
