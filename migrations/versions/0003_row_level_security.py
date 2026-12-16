"""row-level security: runtime roles, tenant policies and grants

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-14

Creates the roles ``rag_app`` (tenant work) and ``rag_auth`` (identity lookup), the function
``app_tenant_id()`` and one policy per table. Every tenant-scoped table has RLS *enabled and
forced*; policies carry both USING and WITH CHECK. Roles are cluster-wide: the downgrade removes
policies and grants but keeps the roles (they may be used by other databases).
Requires a role allowed to CREATE ROLE (superuser in the dev stack).
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

TENANT_TABLES = [
    "membership",
    "document",
    "document_revision",
    "ingestion_job",
    "user_group",
    "user_group_member",
    "document_acl",
]
ALL_RLS_TABLES = [*TENANT_TABLES, "audit_event", "tenant", "app_user"]


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rag_app') THEN
                CREATE ROLE rag_app NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rag_auth') THEN
                CREATE ROLE rag_auth NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
            END IF;
            -- let the migrating role switch to them (needed when it is not a superuser)
            EXECUTE format('GRANT rag_app, rag_auth TO %I', current_user);
        END $$;
        """
    )
    op.execute(
        """
        CREATE FUNCTION app_tenant_id() RETURNS uuid
        LANGUAGE sql STABLE AS
        $$ SELECT nullif(current_setting('app.tenant_id', true), '')::uuid $$;
        """
    )
    op.execute("GRANT USAGE ON SCHEMA public TO rag_app, rag_auth")
    op.execute("GRANT EXECUTE ON FUNCTION app_tenant_id() TO rag_app, rag_auth")

    for table in ALL_RLS_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")

    for table in TENANT_TABLES:
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON {table} FOR ALL TO rag_app
            USING (tenant_id = app_tenant_id())
            WITH CHECK (tenant_id = app_tenant_id())
            """
        )
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO rag_app")

    # audit trail: tenant rows can be read and appended, never changed (also blocked by triggers)
    op.execute(
        "CREATE POLICY tenant_read ON audit_event FOR SELECT TO rag_app "
        "USING (tenant_id = app_tenant_id())"
    )
    op.execute(
        "CREATE POLICY tenant_append ON audit_event FOR INSERT TO rag_app "
        "WITH CHECK (tenant_id = app_tenant_id())"
    )
    op.execute("CREATE POLICY auth_append ON audit_event FOR INSERT TO rag_auth WITH CHECK (true)")
    op.execute("GRANT SELECT, INSERT ON audit_event TO rag_app")
    op.execute("GRANT INSERT ON audit_event TO rag_auth")
    op.execute("GRANT USAGE ON SEQUENCE audit_event_id_seq TO rag_app, rag_auth")

    # tenant: a tenant sees only itself; identity lookup may read all (no write access)
    op.execute(
        "CREATE POLICY own_tenant ON tenant FOR SELECT TO rag_app USING (id = app_tenant_id())"
    )
    op.execute("CREATE POLICY auth_read ON tenant FOR SELECT TO rag_auth USING (true)")
    op.execute("GRANT SELECT ON tenant TO rag_app, rag_auth")

    # users are platform-level: tenant work sees only members of its own tenant
    op.execute(
        """
        CREATE POLICY tenant_members ON app_user FOR SELECT TO rag_app
        USING (EXISTS (SELECT 1 FROM membership m
                       WHERE m.user_id = app_user.id AND m.tenant_id = app_tenant_id()))
        """
    )
    op.execute("CREATE POLICY auth_read ON app_user FOR SELECT TO rag_auth USING (true)")
    op.execute("GRANT SELECT ON app_user TO rag_app, rag_auth")

    # identity lookup also needs memberships (which tenants does this user belong to?)
    op.execute("CREATE POLICY auth_read ON membership FOR SELECT TO rag_auth USING (true)")
    op.execute("GRANT SELECT ON membership TO rag_auth")


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS auth_read ON membership")
    op.execute("REVOKE SELECT ON membership FROM rag_auth")
    op.execute("DROP POLICY IF EXISTS auth_read ON app_user")
    op.execute("DROP POLICY IF EXISTS tenant_members ON app_user")
    op.execute("REVOKE SELECT ON app_user FROM rag_app, rag_auth")
    op.execute("DROP POLICY IF EXISTS auth_read ON tenant")
    op.execute("DROP POLICY IF EXISTS own_tenant ON tenant")
    op.execute("REVOKE SELECT ON tenant FROM rag_app, rag_auth")
    op.execute("REVOKE USAGE ON SEQUENCE audit_event_id_seq FROM rag_app, rag_auth")
    op.execute("REVOKE SELECT, INSERT ON audit_event FROM rag_app")
    op.execute("REVOKE INSERT ON audit_event FROM rag_auth")
    op.execute("DROP POLICY IF EXISTS auth_append ON audit_event")
    op.execute("DROP POLICY IF EXISTS tenant_append ON audit_event")
    op.execute("DROP POLICY IF EXISTS tenant_read ON audit_event")
    for table in TENANT_TABLES:
        op.execute(f"REVOKE SELECT, INSERT, UPDATE, DELETE ON {table} FROM rag_app")
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
    for table in ALL_RLS_TABLES:
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
    op.execute("REVOKE EXECUTE ON FUNCTION app_tenant_id() FROM rag_app, rag_auth")
    op.execute("REVOKE USAGE ON SCHEMA public FROM rag_app, rag_auth")
    op.execute("DROP FUNCTION IF EXISTS app_tenant_id()")
