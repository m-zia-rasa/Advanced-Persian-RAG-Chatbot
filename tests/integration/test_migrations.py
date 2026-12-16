import sqlalchemy as sa
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory

from rag.db.base import Base
from rag.db.session import to_sqlalchemy_url

from .conftest import alembic_config

EXPECTED_TABLES = {
    "tenant",
    "app_user",
    "membership",
    "document",
    "document_revision",
    "ingestion_job",
    "audit_event",
    "user_group",
    "user_group_member",
    "document_acl",
    "alembic_version",
}


def table_names(url: str) -> set[str]:
    engine = sa.create_engine(to_sqlalchemy_url(url))
    try:
        return set(sa.inspect(engine).get_table_names())
    finally:
        engine.dispose()


def test_there_is_exactly_one_migration_head() -> None:
    cfg = alembic_config("postgresql://unused/unused")
    assert len(ScriptDirectory.from_config(cfg).get_heads()) == 1


def test_upgrade_creates_all_tables(migrated_url: str) -> None:
    assert table_names(migrated_url) == EXPECTED_TABLES


def test_upgrade_downgrade_upgrade_cycle(new_database: str) -> None:
    cfg = alembic_config(new_database)
    command.upgrade(cfg, "head")
    assert table_names(new_database) == EXPECTED_TABLES
    command.downgrade(cfg, "base")
    assert table_names(new_database) == {"alembic_version"}
    command.upgrade(cfg, "head")
    assert table_names(new_database) == EXPECTED_TABLES


def test_database_schema_matches_the_models(migrated_url: str) -> None:
    engine = sa.create_engine(to_sqlalchemy_url(migrated_url))
    try:
        with engine.connect() as connection:
            context = MigrationContext.configure(connection)
            diffs = compare_metadata(context, Base.metadata)
    finally:
        engine.dispose()
    assert diffs == [], f"models and migration differ: {diffs}"
