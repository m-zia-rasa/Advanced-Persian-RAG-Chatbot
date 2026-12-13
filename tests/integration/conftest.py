"""Integration fixtures: a throw-away PostgreSQL database migrated with Alembic.

Needs a reachable server: start the dev stack (``python scripts/tasks.py up``) so that
``DATABASE_URL`` in ``.env`` works, or export ``DATABASE_URL`` yourself. Otherwise tests skip.
"""

import uuid
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session

from rag.core.config import Settings
from rag.db.session import to_sqlalchemy_url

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
    engine = sa.create_engine(to_sqlalchemy_url(migrated_url))
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(bind=connection, expire_on_commit=False) as db:
            yield db
        if transaction.is_active:
            transaction.rollback()
    engine.dispose()
