"""Tenants, users and memberships."""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from rag.core.enums import LanguageProfile, Role, TenantStatus, UserStatus
from rag.db.base import Base, in_list

UUID_DEFAULT = text("gen_random_uuid()")


class Tenant(Base):
    __tablename__ = "tenant"
    __table_args__ = (
        CheckConstraint(r"slug ~ '^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$'", name="slug_format"),
        CheckConstraint(in_list("status", TenantStatus), name="status_valid"),
        CheckConstraint(
            in_list("language_profile", LanguageProfile), name="language_profile_valid"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, server_default=UUID_DEFAULT
    )
    slug: Mapped[str] = mapped_column(String(63), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    language_profile: Mapped[str] = mapped_column(
        String(10), default=LanguageProfile.FA_AF.value, server_default=LanguageProfile.FA_AF.value
    )
    status: Mapped[str] = mapped_column(
        String(20), default=TenantStatus.ACTIVE.value, server_default=TenantStatus.ACTIVE.value
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    """Platform-level identity (not tenant-scoped). Table name avoids the SQL keyword ``user``."""

    __tablename__ = "app_user"
    __table_args__ = (
        Index("uq_app_user_email_lower", func.lower(text("email")), unique=True),
        CheckConstraint(in_list("status", UserStatus), name="status_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, server_default=UUID_DEFAULT
    )
    email: Mapped[str] = mapped_column(String(320))
    auth_subject: Mapped[str | None] = mapped_column(String(255), default=None, unique=True)
    display_name: Mapped[str | None] = mapped_column(String(200), default=None)
    status: Mapped[str] = mapped_column(
        String(20), default=UserStatus.ACTIVE.value, server_default=UserStatus.ACTIVE.value
    )
    is_platform_admin: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Membership(Base):
    """A user's role inside one tenant."""

    __tablename__ = "membership"
    __table_args__ = (
        CheckConstraint(in_list("role", Role), name="role_valid"),
        Index("uq_membership_tenant_id_user_id", "tenant_id", "user_id", unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, server_default=UUID_DEFAULT
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("app_user.id"), index=True)
    role: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
