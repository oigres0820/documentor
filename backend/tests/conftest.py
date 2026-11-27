"""Configuración compartida de pruebas.

Usa una base de datos PostgreSQL de pruebas real (con PGVector habilitado),
separada de la de desarrollo, para poder verificar de extremo a extremo el
comportamiento de los repositorios y servicios (incluida la búsqueda
semántica), no sólo con mocks.
"""
import io
import os

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://documentor:documentor_dev_password@localhost:5432/documentor_test",
)
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("AI_PROVIDER", "mock")
os.environ.setdefault("EMBEDDING_PROVIDER", "mock")
os.environ.setdefault("UPLOAD_STORAGE_DIR", "./storage/test_uploads")
os.environ.setdefault("GENERATED_STORAGE_DIR", "./storage/test_generated")

import pytest
from docx import Document as DocxDocument
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.user import User
from app.utils.seed_ieee830 import SECTIONS, seed as seed_ieee830

settings = get_settings()

NON_TEMPLATE_TABLES = [
    "responses",
    "regeneration_logs",
    "questions",
    "document_embeddings",
    "field_values",
    "document_sections",
    "documents",
    "users",
]


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    with engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    seed_ieee830()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def clean_tables():
    yield
    with engine.connect() as conn:
        for table in NON_TEMPLATE_TABLES:
            conn.execute(text(f'TRUNCATE TABLE "{table}" CASCADE'))
        conn.commit()


@pytest.fixture()
def client():
    return TestClient(app)


def _register_and_login(client: TestClient, email: str) -> dict:
    """Crea el usuario directamente en la base de datos compartida y firma
    su JWT localmente, en vez de llamar a /api/auth/register + /login.

    Desde que DocuMentor se dividió en 2 microservicios, el registro/login
    "de verdad" vive en `backend-auth/` (su propia suite de pruebas,
    `backend-auth/tests/test_auth.py`, cubre ese flujo end-to-end). Este
    servicio (`core`) nunca emite tokens en producción — solo los valida —
    así que sus pruebas no necesitan levantar el otro microservicio: les
    basta con un usuario real en la tabla `users` compartida y un JWT
    firmado con el mismo `JWT_SECRET_KEY`, que es exactamente lo que
    `core` recibiría de auth-service en producción.
    """
    db = SessionLocal()
    try:
        user = User(name="Usuario de Prueba", email=email, password_hash=hash_password("password123"))
        db.add(user)
        db.commit()
        db.refresh(user)
        token = create_access_token(subject=str(user.id))
    finally:
        db.close()
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def auth_headers(client):
    return _register_and_login(client, "usuario.prueba@test.com")


@pytest.fixture()
def other_auth_headers(client):
    return _register_and_login(client, "otro.usuario@test.com")


def build_blank_template_docx(complete: bool = False) -> bytes:
    """Genera un .docx con todos los encabezados obligatorios de la plantilla
    IEEE 830 sembrada, con contenido vacío (placeholder) o de ejemplo."""
    doc = DocxDocument()
    for title, required, _instructions, _questions in SECTIONS:
        doc.add_heading(title, level=1)
        if complete:
            doc.add_paragraph(f"Contenido de ejemplo ya diligenciado para la sección {title}.")
        else:
            doc.add_paragraph("[Inserte aquí el texto]")
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def build_incomplete_structure_docx() -> bytes:
    """Genera un .docx al que le faltan encabezados obligatorios (para
    probar el rechazo por estructura incorrecta, RF02/RF04)."""
    doc = DocxDocument()
    doc.add_heading("Introducción", level=1)
    doc.add_paragraph("Contenido de introducción.")
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


@pytest.fixture()
def uploaded_document(client, auth_headers):
    """Sube y analiza una plantilla en blanco; devuelve (document_id, sections_by_title)."""
    content = build_blank_template_docx()
    response = client.post(
        "/api/documents",
        headers=auth_headers,
        files={
            "file": (
                "plantilla.docx",
                content,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    document_id = response.json()["id"]
    client.post(f"/api/documents/{document_id}/analyze", headers=auth_headers)
    sections_response = client.get(f"/api/documents/{document_id}/sections", headers=auth_headers)
    sections_by_title = {s["title"]: s for s in sections_response.json()}
    return document_id, sections_by_title


def answer_all_questions(client, headers, document_id, section_id, answer: str):
    while True:
        r = client.post(f"/api/documents/{document_id}/sections/{section_id}/questions", headers=headers)
        if r.json() is None:
            break
        client.post(
            f"/api/documents/{document_id}/sections/{section_id}/responses",
            headers=headers,
            json={"answer": answer},
        )
