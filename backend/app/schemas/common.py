from pydantic import BaseModel


class ErrorOut(BaseModel):
    """Formato uniforme de error para el usuario final (siempre en español)."""

    detail: str
    code: str = "ERROR"
