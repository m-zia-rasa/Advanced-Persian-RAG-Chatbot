"""``POST /documents``: upload one file as the raw request body (step 3.2).

    POST /documents?file_name=policy.docx&title=...      Content-Type: the file's type

The body is read in pieces and refused as soon as it passes the size limit.
"""

from functools import lru_cache
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, sessionmaker
from starlette.concurrency import run_in_threadpool

from rag.api.deps import get_session_factory, requires
from rag.audit import record_event
from rag.core.config import Settings, get_settings
from rag.db.rls import tenant_session
from rag.ingestion.upload import QuotaExceeded, register_upload
from rag.ingestion.validation import Scanner, validate_upload
from rag.storage.base import ObjectStore
from rag.storage.filesystem import FilesystemObjectStore
from rag.tenancy.principal import TenantContext
from rag.tenancy.rbac import Action

router = APIRouter()


@lru_cache
def get_object_store() -> ObjectStore:
    return FilesystemObjectStore(get_settings().object_store_path)


def get_scanner() -> Scanner | None:
    return None  # no malware scanner is configured yet; the report says so


def _clean(text: str) -> str:
    """Drop control and invisible direction characters from a name or title."""
    return "".join(c for c in text if c.isprintable() or c == "\u200c").strip()


def _problem(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"problems": [{"code": code, "message": message}]}, status_code=status)


@router.post("/documents", status_code=201)
async def upload_document(
    request: Request,
    context: Annotated[TenantContext, Depends(requires(Action.DOCUMENT_UPLOAD))],
    factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
    store: Annotated[ObjectStore, Depends(get_object_store)],
    scanner: Annotated[Scanner | None, Depends(get_scanner)],
    settings: Annotated[Settings, Depends(get_settings)],
    file_name: Annotated[str, Query(min_length=1, max_length=255)],
    title: Annotated[str | None, Query(max_length=500)] = None,
) -> JSONResponse:
    name = _clean(file_name.replace("\\", "/").rsplit("/", 1)[-1])
    trace_id = getattr(request.state, "request_id", None)

    def refuse(status: int, code: str, message: str) -> JSONResponse:
        with tenant_session(factory, context.tenant_id) as session:
            record_event(
                session,
                action="upload.rejected",
                tenant_id=context.tenant_id,
                actor_user_id=context.user_id,
                details={"reason": code, "file_name": name},
                trace_id=trace_id,
            )
        return _problem(status, code, message)

    limit = settings.max_upload_bytes
    declared_length = request.headers.get("content-length", "")
    body = bytearray()
    too_large = declared_length.isdigit() and int(declared_length) > limit
    if not too_large:
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > limit:
                too_large = True
                break
    if too_large:
        message = f"the file is larger than {limit} bytes"
        return await run_in_threadpool(refuse, 413, "too_large", message)

    def process() -> JSONResponse:
        data = bytes(body)
        verdict = validate_upload(name, request.headers.get("content-type"), data, scanner)
        if verdict.outcome == "rejected":
            problem = verdict.problems[0]
            return refuse(415, problem.code, problem.message)
        stem = name.rsplit(".", 1)[0]
        try:
            stored = register_upload(
                factory,
                store,
                context,
                data=data,
                verdict=verdict,
                file_name=name,
                title=_clean(title or "") or stem[:500] or name,
                max_tenant_bytes=settings.max_tenant_storage_bytes,
                scanned=scanner is not None,
                trace_id=trace_id,
            )
        except QuotaExceeded:
            return refuse(413, "quota_exceeded", "the storage limit of this tenant is reached")
        content: dict[str, Any] = {
            "document_id": str(stored.document_id),
            "revision_id": str(stored.revision_id),
            "state": stored.state,
            "duplicate": stored.duplicate,
            "report": stored.report,
        }
        created = 201 if verdict.outcome == "accepted" else 422
        status = 200 if stored.duplicate else created
        return JSONResponse(content, status_code=status)

    return await run_in_threadpool(process)
