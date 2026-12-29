"""Documents and their immutable revisions.

Tenant consistency is enforced by the database itself: every child row carries ``tenant_id`` and
references its parent through a *composite* foreign key ``(tenant_id, id)``, so a row of tenant A
can never point at a row of tenant B (defence in depth next to RLS, step 1.6).
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from rag.core.enums import DocumentStatus, RevisionState, SourceType
from rag.db.base import Base, in_list
from rag.db.models.tenancy import UUID_DEFAULT


class Document(Base):
    __tablename__ = "document"
    __table_args__ = (
        CheckConstraint(in_list("source_type", SourceType), name="source_type_valid"),
        CheckConstraint(in_list("status", DocumentStatus), name="status_valid"),
        UniqueConstraint("tenant_id", "id", name="uq_document_tenant_id_id"),
        # The active revision must belong to this very document and tenant.
        ForeignKeyConstraint(
            ["tenant_id", "active_revision_id", "id"],
            [
                "document_revision.tenant_id",
                "document_revision.id",
                "document_revision.document_id",
            ],
            name="fk_document_active_revision",
            use_alter=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, server_default=UUID_DEFAULT
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), index=True)
    title: Mapped[str] = mapped_column(String(500))
    source_type: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(
        String(20), default=DocumentStatus.DRAFT.value, server_default=DocumentStatus.DRAFT.value
    )
    active_revision_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, default=None)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("app_user.id"), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DocumentRevision(Base):
    """One immutable version of a document's original file plus its processing state."""

    __tablename__ = "document_revision"
    __table_args__ = (
        CheckConstraint(in_list("state", RevisionState), name="state_valid"),
        CheckConstraint("revision_number >= 1", name="revision_number_positive"),
        CheckConstraint("size_bytes >= 0", name="size_bytes_non_negative"),
        CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="sha256_format"),
        UniqueConstraint("document_id", "revision_number", name="uq_document_revision_number"),
        UniqueConstraint("tenant_id", "id", name="uq_document_revision_tenant_id_id"),
        UniqueConstraint(
            "tenant_id", "id", "document_id", name="uq_document_revision_tenant_id_id_document_id"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "document_id"],
            ["document.tenant_id", "document.id"],
            name="fk_document_revision_document",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, server_default=UUID_DEFAULT
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), index=True)
    document_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    revision_number: Mapped[int] = mapped_column(Integer)
    state: Mapped[str] = mapped_column(
        String(30),
        default=RevisionState.UPLOADED.value,
        server_default=RevisionState.UPLOADED.value,
    )
    original_object_key: Mapped[str] = mapped_column(String(1024))
    sha256: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    mime_type: Mapped[str | None] = mapped_column(String(200), default=None)
    parser_name: Mapped[str | None] = mapped_column(String(100), default=None)
    parser_version: Mapped[str | None] = mapped_column(String(50), default=None)
    quality_report: Mapped[dict[str, object] | None] = mapped_column(JSONB, default=None)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("app_user.id"), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
