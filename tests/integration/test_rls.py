"""Row-level security (step 1.6) and tenant isolation through the runtime login (step 1.7).

Every test uses the restricted runtime login (``rag_runtime_test``), exactly as the application
will, and the committed multi-tenant ``world`` fixture. The superuser only seeds and verifies.
"""

import uuid

import pytest
import sqlalchemy as sa
from sqlalchemy.exc import DBAPIError, InternalError, ProgrammingError
from sqlalchemy.orm import Session

from rag.db.models import AuditEvent, Document, Membership, Tenant, User
from rag.db.rls import auth_session, begin_tenant_scope, tenant_session

from .conftest import World

TENANT_TABLES = [
    "membership",
    "document",
    "document_revision",
    "ingestion_job",
    "user_group",
    "user_group_member",
    "document_acl",
]


def count(db: Session, table: str) -> int:
    return int(db.scalar(sa.text(f"SELECT count(*) FROM {table}")) or 0)  # noqa: S608


def test_rls_is_enabled_and_forced_on_every_table(world: World) -> None:
    with world.admin_session() as db:
        rows = db.execute(
            sa.text(
                "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class "
                "WHERE relname = ANY(:names)"
            ),
            {"names": [*TENANT_TABLES, "audit_event", "tenant", "app_user"]},
        ).all()
    assert len(rows) == len(TENANT_TABLES) + 3
    assert all(r.relrowsecurity and r.relforcerowsecurity for r in rows), rows


def test_tenant_a_sees_only_its_own_documents(world: World) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        titles = set(db.scalars(sa.select(Document.title)))
        tenant_ids = set(db.scalars(sa.select(Document.tenant_id)))
    assert titles == {"سیاست ارسال", "مالی", "حذف‌شده"}
    assert tenant_ids == {world.tenant["a"]}


def test_tenant_b_sees_only_its_own_documents(world: World) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["b"]) as db:
        assert set(db.scalars(sa.select(Document.title))) == {"Shop B policy"}


@pytest.mark.parametrize("table", TENANT_TABLES)
def test_without_a_tenant_every_tenant_table_is_empty(world: World, table: str) -> None:
    """Fail closed: the runtime role without ``app.tenant_id`` sees nothing."""
    with world.runtime_factory()() as db, db.begin():
        db.execute(sa.text("SET LOCAL ROLE rag_app"))
        assert count(db, table) == 0


def test_a_tenant_cannot_insert_rows_for_another_tenant(world: World) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        db.add(Document(tenant_id=world.tenant["b"], title="planted", source_type="txt"))
        with pytest.raises(DBAPIError, match="row-level security"):
            db.flush()


def test_a_tenant_cannot_move_its_row_to_another_tenant(world: World) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        with pytest.raises(DBAPIError, match="row-level security"):
            db.execute(
                sa.text("UPDATE document SET tenant_id = :b WHERE id = :d"),
                {"b": world.tenant["b"], "d": world.document["a_public"]},
            )


def test_update_and_delete_of_another_tenants_rows_change_nothing(world: World) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        updated = db.execute(
            sa.text("UPDATE document SET title = 'hacked' WHERE tenant_id = :b"),
            {"b": world.tenant["b"]},
        )
        deleted = db.execute(
            sa.text("DELETE FROM document WHERE tenant_id = :b"), {"b": world.tenant["b"]}
        )
        assert updated.rowcount == 0  # type: ignore[attr-defined]
        assert deleted.rowcount == 0  # type: ignore[attr-defined]
    with world.admin_session() as admin:
        assert (
            admin.scalar(sa.select(Document.title).where(Document.id == world.document["b_doc"]))
            == "Shop B policy"
        )


def test_a_tenant_sees_only_itself_in_the_tenant_table(world: World) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        assert set(db.scalars(sa.select(Tenant.slug))) == {"shop-a"}


def test_a_tenant_sees_only_its_own_members_in_the_user_table(world: World) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["b"]) as db:
        assert set(db.scalars(sa.select(User.email))) == {"dave@example.com", "erin@example.com"}
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        emails = set(db.scalars(sa.select(User.email)))
    assert "dave@example.com" not in emails
    assert {"alice@example.com", "erin@example.com"} <= emails


def test_tenant_memberships_are_isolated(world: World) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["b"]) as db:
        assert {m.tenant_id for m in db.scalars(sa.select(Membership))} == {world.tenant["b"]}


# ---------- audit trail ----------
def test_a_tenant_can_append_and_read_only_its_own_audit_events(world: World) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        db.add(AuditEvent(tenant_id=world.tenant["a"], action="test.append"))
        db.flush()
        actions = set(db.scalars(sa.select(AuditEvent.action)))
        db.rollback()
    assert "seed.b" not in actions
    assert "seed.platform" not in actions
    assert {"seed.a", "test.append"} <= actions


@pytest.mark.parametrize("tenant_key", ["b", None])
def test_a_tenant_cannot_write_audit_events_for_others_or_for_the_platform(
    world: World, tenant_key: str | None
) -> None:
    target = world.tenant[tenant_key] if tenant_key else None
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        db.add(AuditEvent(tenant_id=target, action="forged"))
        with pytest.raises(DBAPIError, match="row-level security"):
            db.flush()


@pytest.mark.parametrize(
    "statement",
    ["UPDATE audit_event SET action = 'x'", "DELETE FROM audit_event", "TRUNCATE audit_event"],
)
def test_the_runtime_role_cannot_modify_the_audit_trail(world: World, statement: str) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        with pytest.raises(DBAPIError, match="permission denied"):
            db.execute(sa.text(statement))


# ---------- privileges of the runtime roles ----------
@pytest.mark.parametrize("table", [*TENANT_TABLES, "tenant", "app_user"])
def test_the_runtime_role_cannot_truncate_tables(world: World, table: str) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        with pytest.raises(DBAPIError, match="permission denied"):
            db.execute(sa.text(f"TRUNCATE {table} CASCADE"))


def test_the_runtime_role_cannot_create_tenants_or_users(world: World) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        with pytest.raises(DBAPIError, match="permission denied"):
            db.execute(sa.text("INSERT INTO tenant (slug, name) VALUES ('evil', 'Evil')"))
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        with pytest.raises(DBAPIError, match="permission denied"):
            db.execute(sa.text("INSERT INTO app_user (email) VALUES ('evil@example.com')"))


def test_the_auth_role_can_read_identity_tables_but_nothing_else(world: World) -> None:
    with auth_session(world.runtime_factory()) as db:
        assert count(db, "app_user") == len(world.user)
        assert count(db, "tenant") == len(world.tenant)
        assert count(db, "membership") == 9
    for table in ("document", "document_revision", "user_group"):
        with auth_session(world.runtime_factory()) as db:
            with pytest.raises(DBAPIError, match="permission denied"):
                count(db, table)


def test_the_auth_role_cannot_write_identity_tables(world: World) -> None:
    with auth_session(world.runtime_factory()) as db:
        with pytest.raises(DBAPIError, match="permission denied"):
            db.execute(sa.text("UPDATE app_user SET is_platform_admin = true"))


def test_the_auth_role_can_append_audit_events_but_not_read_them(world: World) -> None:
    with auth_session(world.runtime_factory()) as db:
        # Plain INSERT without RETURNING: the auth role may append but has no SELECT privilege.
        db.execute(
            sa.text("INSERT INTO audit_event (tenant_id, action) VALUES (NULL, 'login.failed')")
        )
        with pytest.raises(DBAPIError, match="permission denied"):
            count(db, "audit_event")


# ---------- the context cannot leak or be escaped ----------
def test_tenant_context_does_not_leak_through_a_reused_connection(world: World) -> None:
    engine = sa.create_engine(
        world.runtime_url.replace("postgresql://", "postgresql+psycopg://"),
        pool_size=1,
        max_overflow=0,
    )
    factory = sa.orm.sessionmaker(engine, expire_on_commit=False)
    with tenant_session(factory, world.tenant["a"]) as db:
        pid_first = db.scalar(sa.text("SELECT pg_backend_pid()"))
        assert count(db, "document") == 3
    with factory() as db, db.begin():
        db.execute(sa.text("SET LOCAL ROLE rag_app"))
        pid_second = db.scalar(sa.text("SELECT pg_backend_pid()"))
        leaked = db.scalar(sa.text("SELECT current_setting('app.tenant_id', true)"))
        assert count(db, "document") == 0
    engine.dispose()
    assert pid_first == pid_second, "the test must reuse the very same connection"
    assert leaked in (None, "")


def test_outside_a_transaction_scope_the_login_has_no_table_privileges(world: World) -> None:
    """NOINHERIT: after ``RESET ROLE`` the restricted login can read nothing (no escape)."""
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        db.execute(sa.text("RESET ROLE"))
        with pytest.raises(DBAPIError, match="permission denied"):
            count(db, "document")


@pytest.mark.parametrize("role", ["postgres", "rag_admin", "pg_read_all_data"])
def test_the_runtime_login_cannot_switch_to_a_powerful_role(world: World, role: str) -> None:
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        db.execute(sa.text("RESET ROLE"))
        with pytest.raises((DBAPIError, ProgrammingError, InternalError)):
            db.execute(sa.text(f'SET ROLE "{role}"'))


def test_begin_tenant_scope_binds_the_tenant_for_the_transaction_only(world: World) -> None:
    with world.runtime_factory()() as db:
        with db.begin():
            begin_tenant_scope(db, world.tenant["b"])
            assert db.scalar(sa.text("SELECT app_tenant_id()")) == world.tenant["b"]
        with db.begin():
            db.execute(sa.text("SET LOCAL ROLE rag_app"))
            assert db.scalar(sa.text("SELECT app_tenant_id()")) is None


def test_a_random_tenant_id_sees_nothing(world: World) -> None:
    with tenant_session(world.runtime_factory(), uuid.uuid4()) as db:
        for table in TENANT_TABLES:
            assert count(db, table) == 0
