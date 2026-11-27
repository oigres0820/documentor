"""Manejo centralizado de errores (RF04, RNF03).

Convierte cualquier excepción de negocio (`AppError`, p. ej. una carga o
formato inválido — RF04), o cualquier excepción no prevista (RNF03:
fiabilidad, sin interrumpir la sesión ni exponer detalles internos), en una
respuesta JSON uniforme y en español, sin exponer detalles internos
(stack traces, mensajes de driver de BD, etc.) al usuario.
"""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.exceptions.errors import AppError

logger = logging.getLogger("documentor")


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError):
        logger.warning("AppError %s en %s: %s", exc.code, request.url.path, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError):
        logger.warning("Error de validación en %s: %s", request.url.path, exc.errors())
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Los datos enviados no son válidos. Revisa los campos e intenta de nuevo.",
                "code": "VALIDACION",
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception):
        logger.exception("Error no controlado en %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Ocurrió un error inesperado en el servidor. Intenta nuevamente más tarde.",
                "code": "ERROR_INTERNO",
            },
        )
