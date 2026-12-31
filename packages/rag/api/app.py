"""Application factory. Run locally:  python -m uvicorn rag.api.app:create_app --factory"""

from __future__ import annotations

import re
import uuid

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import RequestResponseEndpoint

from rag import __version__
from rag.api.documents import router as documents_router
from rag.api.errors import register_error_handlers
from rag.api.health import router as health_router
from rag.core.config import Settings, get_settings

REQUEST_ID_HEADER = "X-Request-ID"
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")


async def request_id_middleware(request: Request, call_next: RequestResponseEndpoint) -> Response:
    """Attach a request id (client-supplied only if it is safe) for logs and audit trails."""
    supplied = request.headers.get(REQUEST_ID_HEADER, "")
    request_id = supplied if _SAFE_REQUEST_ID.fullmatch(supplied) else uuid.uuid4().hex
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers[REQUEST_ID_HEADER] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    development = settings.app_env in ("dev", "test")
    app = FastAPI(
        title="Persian/Dari RAG Platform",
        version=__version__,
        docs_url="/docs" if development else None,  # no interactive docs outside development
        redoc_url=None,
        openapi_url="/openapi.json" if development else None,
    )
    app.middleware("http")(request_id_middleware)
    register_error_handlers(app)
    app.include_router(health_router)
    app.include_router(documents_router)
    return app
