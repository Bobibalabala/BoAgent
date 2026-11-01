"""把异常转成统一信封。"""

import logging

from fastapi import FastAPI
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from boagent.core.http.exceptions import AppError
from boagent.core.http.responses import Envelope
from boagent.core.http.responses import error_envelope

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    """Bind envelope handlers. Subclasses of ``AppError`` share the same handler."""
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(ValueError, handle_value_error)
    app.add_exception_handler(Exception, handle_uncaught_error)


async def handle_app_error(
    request: Request,
    exc: AppError,
) -> JSONResponse:
    return _json(
        status=exc.status,
        envelope=error_envelope(
            request,
            code=exc.code,
            message=exc.message,
        ),
    )


async def handle_validation_error(
    request: Request,
    _exc: RequestValidationError,
) -> JSONResponse:
    return _json(
        status=422,
        envelope=error_envelope(
            request,
            code=42200,
            message='validation failed',
        ),
    )


async def handle_value_error(
    request: Request,
    exc: ValueError,
) -> JSONResponse:
    return _json(
        status=400,
        envelope=error_envelope(
            request,
            code=40000,
            message=str(exc) or 'bad request',
        ),
    )


async def handle_uncaught_error(
    request: Request,
    _exc: Exception,
) -> JSONResponse:
    logger.exception('uncaught exception')
    return _json(
        status=500,
        envelope=error_envelope(
            request,
            code=50000,
            message='internal error',
        ),
    )


def _json(
    *,
    status: int,
    envelope: Envelope,
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=envelope.model_dump(mode='json'),
    )
