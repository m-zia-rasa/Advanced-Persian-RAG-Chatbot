"""Closed vocabularies shared by code and database CHECK constraints (single source of truth)."""

from enum import StrEnum


class LanguageProfile(StrEnum):
    FA_AF = "fa-AF"
    FA_IR = "fa-IR"
    AUTO = "auto"


class TenantStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DELETED = "deleted"


class UserStatus(StrEnum):
    ACTIVE = "active"
    DISABLED = "disabled"


class Role(StrEnum):
    """Tenant roles. ``platform_admin`` is a flag on the user, not a membership role."""

    TENANT_OWNER = "tenant_owner"
    TENANT_ADMIN = "tenant_admin"
    KNOWLEDGE_EDITOR = "knowledge_editor"
    END_USER = "end_user"


class SourceType(StrEnum):
    DOCX = "docx"
    PDF = "pdf"
    TXT = "txt"


class DocumentStatus(StrEnum):
    DRAFT = "draft"  # no active revision yet
    ACTIVE = "active"
    DELETION_PENDING = "deletion_pending"
    DELETED = "deleted"


class RevisionState(StrEnum):
    """Document-revision state machine (IMPLEMENTATION_PLAN section 4.1)."""

    UPLOADED = "uploaded"
    VALIDATING = "validating"
    QUARANTINED = "quarantined"
    PARSING = "parsing"
    OCR_IF_NEEDED = "ocr_if_needed"
    QUALITY_CHECK = "quality_check"
    REVIEW_REQUIRED = "review_required"
    PARSED = "parsed"
    NORMALIZED = "normalized"
    CHUNKED = "chunked"
    EMBEDDED = "embedded"
    INDEXED_STAGED = "indexed_staged"
    APPROVED = "approved"
    ACTIVE = "active"
    SUPERSEDED = "superseded"
    DELETION_PENDING = "deletion_pending"
    DELETED = "deleted"
    FAILED = "failed"


class JobState(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
