"""Punto de entrada del microservicio de autenticación (auth-service).

DocuMentor está dividido en 2 microservicios independientes, cada uno con su
propio proceso FastAPI/Uvicorn, su propio Dockerfile y su propia
responsabilidad de negocio:

  1. auth-service (este servicio)  — registro, login y emisión de JWT.
     Único dueño de la tabla `users`.
  2. core-service (`backend/`)     — documentos, plantillas, secciones e
     IA. Valida los JWT emitidos por auth-service (mismo `JWT_SECRET_KEY`
     compartido vía variables de entorno) pero no emite tokens ni expone
     /register ni /login.

Ambos servicios comparten la misma base de datos PostgreSQL (cada uno solo
mapea sus propias tablas con SQLAlchemy) y quedan expuestos al exterior a
través de un único gateway Nginx (`gateway/nginx.conf`), que enruta por
prefijo de ruta: /api/auth -> auth-service, /api/* -> core-service.
"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.controllers import auth_controller
from app.core.config import get_settings
from app.middleware.error_handler import register_error_handlers

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

settings = get_settings()

app = FastAPI(
    title="DocuMentor Auth Service",
    description=(
        "Microservicio de autenticación de DocuMentor — registro, login y "
        "emisión/validación de JWT (PostgreSQL, bcrypt, python-jose)."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_error_handlers(app)

app.include_router(auth_controller.router)


@app.get("/api/health", tags=["health"])
def health_check():
    return {"status": "ok", "service": "auth"}
