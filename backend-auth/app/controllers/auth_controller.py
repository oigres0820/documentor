"""Router de autenticación.

RF17 (adaptado, ver ARQUITECTURA.md §1): la especificación original de RF17
usa una sesión anónima de 24h sin cuenta de usuario; DocuMentor cambia esto
por cuentas reales con JWT (RNF02), lo que habilita el historial de
documentos y el aislamiento estricto entre usuarios en todos los endpoints.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.schemas.auth import TokenOut, UserLogin, UserOut, UserRegister
from app.viewmodels.auth_viewmodel import AuthViewModel

router = APIRouter(prefix="/api/auth", tags=["auth"])


# RNF02 — Registro: contraseña hasheada con bcrypt (nunca en texto plano) y
# emisión de un JWT firmado (ver core/security.py).
@router.post("/register", response_model=TokenOut, status_code=201)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    return AuthViewModel(db).register(payload)


# RNF02 — Login: verifica la contraseña contra el hash bcrypt almacenado y
# emite un nuevo JWT si es válida.
@router.post("/login", response_model=TokenOut)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    return AuthViewModel(db).login(payload)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return AuthViewModel(db).me(current_user)
