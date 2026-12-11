"""One JSON error shape for the whole API: {"detail": str, "code": str}."""

from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


class AppError(Exception):
    """A business-rule failure. Services raise these; the handler below renders them."""

    status = 400

    def __init__(self, detail: str, code: str, headers: dict | None = None):
        super().__init__(detail)
        self.detail = detail
        self.code = code
        self.headers = headers


class Unauthorized(AppError):
    status = 401


class Forbidden(AppError):
    status = 403


class NotFound(AppError):
    status = 404


class Conflict(AppError):
    status = 409


class Invalid(AppError):
    """A rule that needs app state (like "now"), reported exactly like a schema error."""

    status = 422

    def __init__(self, field: str, message: str):
        super().__init__("Validation failed", "VALIDATION_ERROR")
        self.errors = [{"field": field, "message": message}]


def error(status: int, detail: str, code: str, headers=None, errors=None) -> JSONResponse:
    body = {"detail": detail, "code": code}
    if errors:
        body["errors"] = errors
    return JSONResponse(body, status, headers=headers)


def _field(loc: tuple) -> str:
    # ("body", "tickets") -> "tickets", ("query", "min_price") -> "min_price", ("body",) -> "body"
    return ".".join(str(p) for p in loc[1:]) or str(loc[0])


def register_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def on_app_error(_: Request, exc: AppError):
        return error(exc.status, exc.detail, exc.code, exc.headers, getattr(exc, "errors", None))

    @app.exception_handler(RequestValidationError)
    async def on_invalid(_: Request, exc: RequestValidationError):
        # Field-level errors let the frontend show messages next to the right input.
        errors = [
            {"field": _field(e["loc"]), "message": e["msg"].removeprefix("Value error, ")}
            for e in exc.errors()
        ]
        return error(422, "Validation failed", "VALIDATION_ERROR", errors=errors)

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
