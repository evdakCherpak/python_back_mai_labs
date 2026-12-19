from uuid import UUID, uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from src.domain.policies import RateLimitExceeded, ServiceError


def install_errors(app: FastAPI) -> None:
    @app.middleware("http")
    async def correlate(request: Request, call_next):
        try:
            identifier = UUID(request.headers.get("X-Request-ID", ""))
        except ValueError:
            identifier = uuid4()
        request.state.request_id = str(identifier)
        response = await call_next(request)
        response.headers["X-Request-ID"] = str(identifier)
        return response

    def problem(request: Request, status: int, code: str, message: str):
        return JSONResponse(
            {
                "status": status,
                "code": code,
                "message": message,
                "path": request.url.path,
                "request_id": request.state.request_id,
            },
            status_code=status,
            media_type="application/problem+json",
        )

    @app.exception_handler(ServiceError)
    async def service_error(request: Request, error: ServiceError):
        response = problem(request, error.status, error.code, str(error))
        if isinstance(error, RateLimitExceeded):
            response.headers["Retry-After"] = str(error.retry_after)
        return response

    @app.exception_handler(RequestValidationError)
    async def validation(request: Request, _error: RequestValidationError):
        return problem(request, 422, "INVALID_REQUEST", "Invalid request parameters")

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException):
        return problem(request, error.status_code, "HTTP_ERROR", str(error.detail).rstrip("."))
