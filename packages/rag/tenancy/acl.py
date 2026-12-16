"""Document visibility rules (D-035).

* A document with no ACL rows is visible to every member of its tenant.
* A document with ACL rows is visible only to members of the listed groups.
* Tenant owners and admins see every document of their tenant.
* Deleted and deletion-pending documents are never visible here.

``document_visibility_filter`` is the one place retrieval (Phase 5) must use to filter documents.
"""

from sqlalchemy import ColumnElement, and_, exists, or_, select

from rag.core.enums import DocumentStatus, Role
from rag.db.models import Document, DocumentAcl, UserGroupMember
from rag.tenancy.principal import TenantContext

ACL_BYPASS_ROLES = frozenset({Role.TENANT_OWNER, Role.TENANT_ADMIN})


def document_visibility_filter(context: TenantContext) -> ColumnElement[bool]:
    base = and_(
        Document.tenant_id == context.tenant_id,
        Document.status.notin_(
            [DocumentStatus.DELETED.value, DocumentStatus.DELETION_PENDING.value]
        ),
    )
    if context.role in ACL_BYPASS_ROLES:
        return base
    has_rules = exists().where(DocumentAcl.document_id == Document.id)
    my_groups = select(UserGroupMember.group_id).where(
        UserGroupMember.tenant_id == context.tenant_id,
        UserGroupMember.user_id == context.user_id,
    )
    allowed = exists().where(
        DocumentAcl.document_id == Document.id, DocumentAcl.group_id.in_(my_groups)
    )
    return and_(base, or_(~has_rules, allowed))
