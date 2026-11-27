"""Excepciones de negocio propias de la aplicación.

Todas llevan un mensaje en español listo para mostrarse al usuario final
(RF04, RNF03) y un código HTTP asociado que traduce el middleware de errores.
Nunca se exponen stack traces ni detalles internos al cliente.
"""


class AppError(Exception):
    status_code: int = 500
    code: str = "ERROR_INTERNO"

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class ValidationAppError(AppError):
    status_code = 422
    code = "VALIDACION"


class NotFoundError(AppError):
    status_code = 404
    code = "NO_ENCONTRADO"


class UnauthorizedError(AppError):
    status_code = 401
    code = "NO_AUTORIZADO"


class ForbiddenError(AppError):
    status_code = 403
    code = "PROHIBIDO"


class ConflictError(AppError):
    status_code = 409
    code = "CONFLICTO"


class RegenerationLimitError(AppError):
    status_code = 429
    code = "LIMITE_REGENERACIONES"


class AIServiceError(AppError):
    status_code = 503
    code = "SERVICIO_IA_NO_DISPONIBLE"
