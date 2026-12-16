"""Map security errors to HTTP responses (generic bodies, no hints about what exists)."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from rag.tenancy.errors import AccessDenied, AuthenticationError, TenantSelectionRequired


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AuthenticationError)
    async def _unauthenticated(_: Request, __: AuthenticationError) -> JSONResponse:
        return JSONResponse(
            {"detail": "unauthenticated"}, status_code=401, headers={"WWW-Authenticate": "Bearer"}
        )

    @app.exception_handler(AccessDenied)
    async def _forbidden(_: Request, __: AccessDenied) -> JSONResponse:
        return JSONResponse({"detail": "forbidden"}, status_code=403)

    @app.exception_handler(TenantSelectionRequired)
    async def _select_tenant(_: Request, __: TenantSelectionRequired) -> JSONResponse:
        return JSONResponse({"detail": "tenant selection required"}, status_code=400)
