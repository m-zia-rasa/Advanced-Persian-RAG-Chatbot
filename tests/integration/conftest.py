"""Integration fixtures: a throw-away PostgreSQL database migrated with Alembic.

Needs a reachable server: start the dev stack (``python scripts/tasks.py up``) so that
``DATABASE_URL`` in ``.env`` works, or export ``DATABASE_URL`` yourself. Otherwise tests skip.
"""

import secrets
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import psycopg
import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session, sessionmaker

from rag.core.config import Settings
from rag.core.enums import DocumentStatus, Role, TenantStatus, UserStatus
from rag.db.models import (
    AuditEvent,
    Document,
    DocumentAcl,
    DocumentRevision,
    Membership,
    Tenant,
    User,
    UserGroup,
    UserGroupMember,
)
from rag.db.provision import provision_runtime_role
from rag.db.session import make_session_factory, to_sqlalchemy_url

ROOT = Path(__file__).resolve().parents[2]


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    here = Path(__file__).parent
    for item in items:
        if here in Path(str(item.fspath)).parents:
            item.add_marker(pytest.mark.integration)


@pytest.fixture(scope="session")
def admin_url() -> str:
    secret = Settings().database_url
    if secret is None:
        pytest.skip("DATABASE_URL not set - run `python scripts/tasks.py env-init` and `up`")
    url = secret.get_secret_value()
    try:
        with psycopg.connect(url, connect_timeout=3):
            pass
    except psycopg.OperationalError as exc:
        message = str(exc)
        if "authentication failed" in message:
            # A database answers but rejects the password: a real configuration problem.
            pytest.fail(
                "PostgreSQL rejected the password from DATABASE_URL (another program on the "
                "same port, or an old data volume). Run: python scripts/tasks.py db-check\n"
                + message.splitlines()[0]
            )
        pytest.skip(f"PostgreSQL not reachable ({message}) - run `python scripts/tasks.py up`")
    return url


def alembic_config(url: str) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return cfg


def _swap_database(url: str, name: str) -> str:
    return str(sa.make_url(url).set(database=name).render_as_string(hide_password=False))


@pytest.fixture
def new_database(admin_url: str) -> Iterator[str]:
    """Factory-less helper: yields the URL of an empty temporary database."""
    name = f"rag_test_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(f'CREATE DATABASE "{name}"')
    try:
        yield _swap_database(admin_url, name)
    finally:
        with psycopg.connect(admin_url, autocommit=True) as conn:
            conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


@pytest.fixture(scope="session")
def migrated_url(admin_url: str) -> Iterator[str]:
    """One database migrated to ``head``, shared by tests that only read the schema."""
    name = f"rag_test_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(f'CREATE DATABASE "{name}"')
    url = _swap_database(admin_url, name)
    command.upgrade(alembic_config(url), "head")
    try:
        yield url
    finally:
        with psycopg.connect(admin_url, autocommit=True) as conn:
            conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


@pytest.fixture
def session(migrated_url: str) -> Iterator[Session]:
    """A session inside a transaction that is always rolled back (tests leave no data)."""
    engine = sa.create_engine(to_sqlalchemy_url(migrated_url), connect_args={"connect_timeout": 10})
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(bind=connection, expire_on_commit=False) as db:
            yield db
        if transaction.is_active:
            transaction.rollback()
    engine.dispose()


# ---------------------------------------------------------------------------------------------
# A small committed "world" with several tenants, used by the isolation/identity/API tests.
# ---------------------------------------------------------------------------------------------
RUNTIME_ROLE = "rag_runtime_test"


@dataclass(frozen=True)
class World:
    admin_url: str  # owner/superuser login of the temporary database
    runtime_url: str  # restricted login the application must use
    tenant: dict[str, uuid.UUID]
    user: dict[str, uuid.UUID]
    document: dict[str, uuid.UUID]
    slug: dict[str, str]

    def runtime_factory(self) -> sessionmaker[Session]:
        engine = sa.create_engine(
            to_sqlalchemy_url(self.runtime_url),
            connect_args={"connect_timeout": 10},
            pool_pre_ping=True,
        )
        return make_session_factory(engine)

    def admin_session(self) -> Session:
        return Session(sa.create_engine(to_sqlalchemy_url(self.admin_url)))


@pytest.fixture(scope="session")
def runtime_password(admin_url: str) -> Iterator[str]:
    password = secrets.token_urlsafe(24)
    yield password
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(f'DROP ROLE IF EXISTS "{RUNTIME_ROLE}"')


def _seed(url: str) -> tuple[dict[str, uuid.UUID], dict[str, uuid.UUID], dict[str, uuid.UUID]]:
    engine = sa.create_engine(to_sqlalchemy_url(url))
    with Session(engine) as db, db.begin():
        tenants = {
            "a": Tenant(slug="shop-a", name="Shop A"),
            "b": Tenant(slug="shop-b", name="Shop B"),
            "c": Tenant(slug="shop-c", name="Suspended", status=TenantStatus.SUSPENDED.value),
        }
        db.add_all(tenants.values())
        specs = {
            "alice": ("alice@example.com", {}),  # owner of A
            "bob": ("bob@example.com", {}),  # end user of A
            "carol": ("carol@example.com", {}),  # editor of A, in group finance
            "dave": ("dave@example.com", {}),  # admin of B
            "erin": ("erin@example.com", {}),  # member of A and B
            "frank": ("frank@example.com", {"is_platform_admin": True}),  # no membership
            "gina": ("gina@example.com", {"status": UserStatus.DISABLED.value}),  # disabled, A
            "hank": ("hank@example.com", {}),  # member of suspended C
            "iris": ("iris@example.com", {"auth_subject": "oidc|iris"}),  # OIDC identity, A
        }
        users = {k: User(email=e, **extra) for k, (e, extra) in specs.items()}
        db.add_all(users.values())
        db.flush()
        roles = [
            ("a", "alice", Role.TENANT_OWNER),
            ("a", "bob", Role.END_USER),
            ("a", "carol", Role.KNOWLEDGE_EDITOR),
            ("b", "dave", Role.TENANT_ADMIN),
            ("a", "erin", Role.END_USER),
            ("b", "erin", Role.END_USER),
            ("a", "gina", Role.END_USER),
            ("c", "hank", Role.END_USER),
            ("a", "iris", Role.END_USER),
        ]
        for t, u, role in roles:
            db.add(Membership(tenant_id=tenants[t].id, user_id=users[u].id, role=role.value))
        group = UserGroup(tenant_id=tenants["a"].id, name="finance")
        db.add(group)
        db.flush()
        db.add(
            UserGroupMember(tenant_id=tenants["a"].id, group_id=group.id, user_id=users["carol"].id)
        )
        docs = {
            "a_public": Document(
                tenant_id=tenants["a"].id, title="سیاست ارسال", source_type="docx"
            ),
            "a_finance": Document(tenant_id=tenants["a"].id, title="مالی", source_type="pdf"),
            "a_deleted": Document(
                tenant_id=tenants["a"].id,
                title="حذف‌شده",
                source_type="txt",
                status=DocumentStatus.DELETED.value,
            ),
            "b_doc": Document(tenant_id=tenants["b"].id, title="Shop B policy", source_type="docx"),
        }
        db.add_all(docs.values())
        db.flush()
        db.add(
            DocumentAcl(
                tenant_id=tenants["a"].id, document_id=docs["a_finance"].id, group_id=group.id
            )
        )
        for key in ("a_public", "b_doc"):
            db.add(
                DocumentRevision(
                    tenant_id=docs[key].tenant_id,
                    document_id=docs[key].id,
                    revision_number=1,
                    original_object_key=f"{key}/1",
                    sha256="c" * 64,
                    size_bytes=10,
                )
            )
        db.add(AuditEvent(tenant_id=tenants["a"].id, action="seed.a"))
        db.add(AuditEvent(tenant_id=tenants["b"].id, action="seed.b"))
        db.add(AuditEvent(tenant_id=None, action="seed.platform"))
        ids = (
            {k: v.id for k, v in tenants.items()},
            {k: v.id for k, v in users.items()},
            {k: v.id for k, v in docs.items()},
        )
    engine.dispose()
    return ids


@pytest.fixture(scope="module")
def world(admin_url: str, runtime_password: str) -> Iterator[World]:
    name = f"rag_world_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(f'CREATE DATABASE "{name}"')
    owner_url = _swap_database(admin_url, name)
    command.upgrade(alembic_config(owner_url), "head")
    provision_runtime_role(owner_url, RUNTIME_ROLE, runtime_password)
    tenants, users, documents = _seed(owner_url)
    runtime_url = str(
        sa.make_url(owner_url)
        .set(username=RUNTIME_ROLE, password=runtime_password)
        .render_as_string(hide_password=False)
    )
    try:
        yield World(
            admin_url=owner_url,
            runtime_url=runtime_url,
            tenant=tenants,
            user=users,
            document=documents,
            slug={"a": "shop-a", "b": "shop-b", "c": "shop-c"},
        )
    finally:
        with psycopg.connect(admin_url, autocommit=True) as conn:
            conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
