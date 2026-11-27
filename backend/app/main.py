"""Punto de entrada del microservicio "core" (documentos, plantillas,
secciones, IA).

RNF01 (Rendimiento) — FastAPI + Uvicorn ejecutan cada endpoint de forma
asíncrona, sin bloquear el proceso mientras se espera al proveedor de IA o a
PostgreSQL.
RNF02 (Seguridad) — `CORSMiddleware` restringe qué orígenes (`CORS_ORIGINS`)
pueden llamar a la API; los endpoints privados exigen además un JWT válido
(ver `middleware/auth.py`). Este servicio ya NO emite tokens ni expone
/register, /login ni /me — eso vive en el microservicio independiente
`backend-auth/` (ver `docs/ARQUITECTURA.md`, sección de microservicios).
Aquí solo se DECODIFICA el JWT (con el mismo `JWT_SECRET_KEY` compartido)
para saber qué usuario hace la petición.
RNF06 (Portabilidad) — la app es un proceso Python estándar (Uvicorn),
ejecutable igual en Docker (`docker-compose.yml`) o de forma nativa en
cualquier sistema operativo con Python 3.12+.
"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.controllers import documents_controller, sections_controller, templates_controller
from app.core.config import get_settings
from app.middleware.error_handler import register_error_handlers

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

settings = get_settings()

app = FastAPI(
    title="DocuMentor Core Service",
    description=(
        "Asistente de IA para documentación universitaria — microservicio "
        "core: documentos, plantillas, secciones e IA (FastAPI, "
        "PostgreSQL + PGVector, JWT validado contra auth-service, MVVM)."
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

app.include_router(templates_controller.router)
app.include_router(documents_controller.router)
app.include_router(sections_controller.router)


# RNF04 (Disponibilidad) — endpoint simple de verificación de estado, útil
# para monitoreo y para confirmar rápidamente que el backend está en línea.
@app.get("/api/health", tags=["health"])
def health_check():
    return {
        "status": "ok",
        "service": "core",
        "ai_provider": settings.ai_provider,
        "embedding_provider": settings.embedding_provider,
    }
