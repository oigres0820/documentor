"""RNF02 (Seguridad) — Dependencia de autenticación JWT usada por todos los
endpoints privados (`Depends(get_current_user)`). Valida firma y expiración
del token (`core/security.py`), y su resultado (`User`) es lo que cada
viewmodel usa para filtrar datos por `user_id`, garantizando que un usuario
nunca pueda leer ni modificar información de otro."""
import uuid

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ExpiredTokenError, InvalidTokenError, decode_access_token
from app.exceptions.errors import UnauthorizedError
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise UnauthorizedError("Debes iniciar sesión para acceder a este recurso.")
    try:
        payload = decode_access_token(credentials.credentials)
    except ExpiredTokenError as exc:
        raise UnauthorizedError("Tu sesión ha expirado. Inicia sesión nuevamente.") from exc
    except InvalidTokenError as exc:
        raise UnauthorizedError("Token de autenticación inválido.") from exc

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError("Token de autenticación inválido.")

    user = db.get(User, uuid.UUID(user_id))
    if user is None:
        raise UnauthorizedError("El usuario asociado a este token ya no existe.")
    return user
