"""AuthViewModel — traduce peticiones HTTP de autenticación a servicios de
negocio y arma las respuestas (RF17 adaptado, RNF02, sección 8 del prompt).
"""
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.exceptions.errors import ConflictError, UnauthorizedError
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenOut, UserLogin, UserOut, UserRegister


class AuthViewModel:
    def __init__(self, db: Session):
        self.db = db
        self.user_repo = UserRepository(db)

    def register(self, payload: UserRegister) -> TokenOut:
        if self.user_repo.get_by_email(payload.email):
            raise ConflictError("Ya existe una cuenta registrada con ese correo electrónico.")
        user = self.user_repo.create(
            name=payload.name, email=payload.email, password_hash=hash_password(payload.password)
        )
        token = create_access_token(subject=str(user.id))
        return TokenOut(access_token=token, user=UserOut.model_validate(user))

    def login(self, payload: UserLogin) -> TokenOut:
        user = self.user_repo.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise UnauthorizedError("Correo electrónico o contraseña incorrectos.")
        token = create_access_token(subject=str(user.id))
        return TokenOut(access_token=token, user=UserOut.model_validate(user))

    def me(self, user: User) -> UserOut:
        return UserOut.model_validate(user)
