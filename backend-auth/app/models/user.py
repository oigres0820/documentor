import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class User(Base):
    """RF17 (adaptado) / RNF02 — Cuenta de usuario real con JWT.

    Este microservicio (auth-service) es el ÚNICO que escribe en la tabla
    `users`: aquí vive el registro, el login y la emisión de tokens. El
    microservicio `core` (documentos, plantillas, secciones) solo LEE el
    `user_id` que viene dentro del JWT para filtrar datos por usuario — no
    reimplementa ni duplica la lógica de autenticación.

    Nota: a diferencia del modelo `User` del core (que sí declara la
    relación `documents`), este modelo deliberadamente NO declara esa
    relación, porque este servicio no conoce la tabla `documents` — cada
    microservicio solo mapea las tablas que necesita.
    """

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
