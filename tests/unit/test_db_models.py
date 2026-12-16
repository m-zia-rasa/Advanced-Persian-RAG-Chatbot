import pytest
import sqlalchemy as sa

import rag.db.models  # noqa: F401
from rag.core.enums import (
    DocumentStatus,
    JobState,
    LanguageProfile,
    RevisionState,
    Role,
    SourceType,
    TenantStatus,
    UserStatus,
)
from rag.db.base import NAMING_CONVENTION, Base, in_list
from rag.db.session import make_engine, to_sqlalchemy_url

PLATFORM_LEVEL_TABLES = {"tenant", "app_user"}


def test_all_expected_tables_are_registered() -> None:
    assert set(Base.metadata.tables) == {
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
    }


def test_every_tenant_scoped_table_has_a_tenant_id_column() -> None:
    """Guard for future tables: RLS (step 1.6) depends on this column existing everywhere."""
    for name, table in Base.metadata.tables.items():
        if name in PLATFORM_LEVEL_TABLES:
            continue
        assert "tenant_id" in table.c, f"{name} has no tenant_id"


def test_child_tables_reference_parents_through_composite_tenant_keys() -> None:
    revision_fks = {
        tuple(c.name for c in fk.columns): fk.referred_table.name
        for fk in Base.metadata.tables["document_revision"].foreign_key_constraints
    }
    assert revision_fks[("tenant_id", "document_id")] == "document"
    job_fks = {
        tuple(c.name for c in fk.columns): fk.referred_table.name
        for fk in Base.metadata.tables["ingestion_job"].foreign_key_constraints
    }
    assert job_fks[("tenant_id", "revision_id")] == "document_revision"


@pytest.mark.parametrize(
    ("table", "enum"),
    [
        ("tenant", TenantStatus),
        ("tenant", LanguageProfile),
        ("app_user", UserStatus),
        ("membership", Role),
        ("document", SourceType),
        ("document", DocumentStatus),
        ("document_revision", RevisionState),
        ("ingestion_job", JobState),
    ],
)
def test_check_constraints_contain_every_enum_value(table: str, enum: type) -> None:
    checks = [
        str(c.sqltext)
        for c in Base.metadata.tables[table].constraints
        if isinstance(c, sa.CheckConstraint)
    ]
    joined = " ".join(checks)
    for member in enum:  # type: ignore[attr-defined]
        assert f"'{member.value}'" in joined


def test_revision_states_follow_the_plan_state_machine() -> None:
    expected = {
        "uploaded", "validating", "quarantined", "parsing", "ocr_if_needed", "quality_check",
        "review_required", "parsed", "normalized", "chunked", "embedded", "indexed_staged",
        "approved", "active", "superseded", "deletion_pending", "deleted", "failed",
    }  # fmt: skip
    assert {s.value for s in RevisionState} == expected


def test_in_list_renders_sql() -> None:
    assert in_list("role", Role) == (
        "role IN ('tenant_owner', 'tenant_admin', 'knowledge_editor', 'end_user')"
    )


def test_naming_convention_is_applied() -> None:
    assert Base.metadata.naming_convention == NAMING_CONVENTION
    assert Base.metadata.tables["tenant"].primary_key.name == "pk_tenant"


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("postgresql://u:p@h:5432/db", "postgresql+psycopg://u:p@h:5432/db"),
        ("postgres://u:p@h/db", "postgresql+psycopg://u:p@h/db"),
        ("postgresql+psycopg://u:p@h/db", "postgresql+psycopg://u:p@h/db"),
    ],
)
def test_url_is_switched_to_the_psycopg_driver(given: str, expected: str) -> None:
    assert to_sqlalchemy_url(given) == expected


def test_make_engine_without_configuration_fails_clearly(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    from rag.core.config import get_settings

    get_settings.cache_clear()
    monkeypatch.chdir("/")  # make sure no .env is picked up
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        make_engine()
    get_settings.cache_clear()


def test_engine_uses_a_short_connect_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    def fake_create_engine(url: str, **kwargs: object) -> object:
        captured.update(kwargs)
        return object()

    monkeypatch.setattr("rag.db.session.create_engine", fake_create_engine)
    make_engine("postgresql://u:p@127.0.0.1:55432/rag")
    assert captured["connect_args"] == {"connect_timeout": 10}
