"""Import every model so that ``Base.metadata`` is complete (Alembic, tests)."""

from rag.db.models.access import DocumentAcl, UserGroup, UserGroupMember
from rag.db.models.audit import AuditEvent
from rag.db.models.documents import Document, DocumentRevision
from rag.db.models.jobs import IngestionJob
from rag.db.models.tenancy import Membership, Tenant, User

__all__ = [
    "AuditEvent",
    "Document",
    "DocumentAcl",
    "DocumentRevision",
    "IngestionJob",
    "Membership",
    "Tenant",
    "User",
    "UserGroup",
    "UserGroupMember",
]
