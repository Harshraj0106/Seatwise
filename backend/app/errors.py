"""One JSON error shape for the whole API: {"detail": str, "code": str}."""

from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


def error(status: int, detail: str, code: str, headers=None) -> JSONResponse:
    return JSONResponse({"detail": detail, "code": code}, status, headers=headers)


def register_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def on_http(_: Request, exc: HTTPException):
        # Framework-raised errors (404 route, 405 method) get the standard status name as code.
        code = HTTPStatus(exc.status_code).name
        return error(exc.status_code, str(exc.detail), code, getattr(exc, "headers", None))

    @app.exception_handler(Exception)
    async def on_crash(_: Request, __: Exception):
        # Starlette re-raises after this handler runs, so the server still logs the traceback;
        # the client only ever sees a generic message.
        return error(500, "Internal server error", "INTERNAL_ERROR")
