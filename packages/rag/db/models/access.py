"""Groups and document access rules (ACL).

Semantics (decision D-035): a document without ACL rows is visible to every member of its tenant;
once it has rows it is visible only to members of the listed groups (tenant owners/admins always
see everything of their tenant). All references are composite with ``tenant_id``.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from rag.db.base import Base
from rag.db.models.tenancy import UUID_DEFAULT


class UserGroup(Base):
    __tablename__ = "user_group"
    __table_args__ = (
        UniqueConstraint("tenant_id", "name", name="uq_user_group_tenant_name"),
        UniqueConstraint("tenant_id", "id", name="uq_user_group_tenant_id_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, server_default=UUID_DEFAULT
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UserGroupMember(Base):
    __tablename__ = "user_group_member"
    __table_args__ = (
        UniqueConstraint("group_id", "user_id", name="uq_user_group_member_group_user"),
        ForeignKeyConstraint(
            ["tenant_id", "group_id"],
            ["user_group.tenant_id", "user_group.id"],
            name="fk_user_group_member_group",
        ),
        # Only members of the tenant can be in its groups.
        ForeignKeyConstraint(
            ["tenant_id", "user_id"],
            ["membership.tenant_id", "membership.user_id"],
            name="fk_user_group_member_membership",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, server_default=UUID_DEFAULT
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), index=True)
    group_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)


class DocumentAcl(Base):
    """Grants the members of ``group_id`` access to ``document_id``."""

    __tablename__ = "document_acl"
    __table_args__ = (
        UniqueConstraint("document_id", "group_id", name="uq_document_acl_document_group"),
        ForeignKeyConstraint(
            ["tenant_id", "document_id"],
            ["document.tenant_id", "document.id"],
            name="fk_document_acl_document",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "group_id"],
            ["user_group.tenant_id", "user_group.id"],
            name="fk_document_acl_group",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, server_default=UUID_DEFAULT
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), index=True)
    document_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    group_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
