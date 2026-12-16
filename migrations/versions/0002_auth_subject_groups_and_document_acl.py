"""auth subject on users, user groups and document ACL rules

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-14
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_group",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_user_group_tenant_id")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_group")),
        sa.UniqueConstraint("tenant_id", "id", name="uq_user_group_tenant_id_id"),
        sa.UniqueConstraint("tenant_id", "name", name="uq_user_group_tenant_name"),
    )
    op.create_index(op.f("ix_user_group_tenant_id"), "user_group", ["tenant_id"], unique=False)
    op.create_table(
        "document_acl",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "document_id"],
            ["document.tenant_id", "document.id"],
            name="fk_document_acl_document",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "group_id"],
            ["user_group.tenant_id", "user_group.id"],
            name="fk_document_acl_group",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"], name=op.f("fk_document_acl_tenant_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_acl")),
        sa.UniqueConstraint("document_id", "group_id", name="uq_document_acl_document_group"),
    )
    op.create_index(
        op.f("ix_document_acl_document_id"), "document_acl", ["document_id"], unique=False
    )
    op.create_index(op.f("ix_document_acl_group_id"), "document_acl", ["group_id"], unique=False)
    op.create_index(op.f("ix_document_acl_tenant_id"), "document_acl", ["tenant_id"], unique=False)
    op.create_table(
        "user_group_member",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "group_id"],
            ["user_group.tenant_id", "user_group.id"],
            name="fk_user_group_member_group",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "user_id"],
            ["membership.tenant_id", "membership.user_id"],
            name="fk_user_group_member_membership",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"], name=op.f("fk_user_group_member_tenant_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_group_member")),
        sa.UniqueConstraint("group_id", "user_id", name="uq_user_group_member_group_user"),
    )
    op.create_index(
        op.f("ix_user_group_member_group_id"), "user_group_member", ["group_id"], unique=False
    )
    op.create_index(
        op.f("ix_user_group_member_tenant_id"), "user_group_member", ["tenant_id"], unique=False
    )
    op.create_index(
        op.f("ix_user_group_member_user_id"), "user_group_member", ["user_id"], unique=False
    )
    op.add_column("app_user", sa.Column("auth_subject", sa.String(length=255), nullable=True))
    op.create_unique_constraint(op.f("uq_app_user_auth_subject"), "app_user", ["auth_subject"])


def downgrade() -> None:
    op.drop_constraint(op.f("uq_app_user_auth_subject"), "app_user", type_="unique")
    op.drop_column("app_user", "auth_subject")
    op.drop_index(op.f("ix_user_group_member_user_id"), table_name="user_group_member")
    op.drop_index(op.f("ix_user_group_member_tenant_id"), table_name="user_group_member")
    op.drop_index(op.f("ix_user_group_member_group_id"), table_name="user_group_member")
    op.drop_table("user_group_member")
    op.drop_index(op.f("ix_document_acl_tenant_id"), table_name="document_acl")
    op.drop_index(op.f("ix_document_acl_group_id"), table_name="document_acl")
    op.drop_index(op.f("ix_document_acl_document_id"), table_name="document_acl")
    op.drop_table("document_acl")
    op.drop_index(op.f("ix_user_group_tenant_id"), table_name="user_group")
    op.drop_table("user_group")
