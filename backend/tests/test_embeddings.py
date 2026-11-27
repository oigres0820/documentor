"""Pruebas de PGVector: creación de embeddings, almacenamiento y búsqueda
semántica (sección 7 y 29 del prompt)."""
import uuid

from app.core.database import SessionLocal
from app.models.document import Document, DocumentStatus
from app.models.user import User
from app.repositories.embedding_repository import EmbeddingRepository
from app.services.embedding_service import EmbeddingService
from app.services.template_service import TemplateService
from app.core.security import hash_password


def test_embedding_service_produces_consistent_vectors():
    service = EmbeddingService()
    vector_a = service.embed_text("El proyecto se llama DocuMentor")
    vector_b = service.embed_text("El proyecto se llama DocuMentor")
    vector_c = service.embed_text("Las tecnologías utilizadas son PostgreSQL y FastAPI")

    assert len(vector_a) > 0
    assert vector_a == vector_b  # determinístico para el mismo texto
    assert vector_a != vector_c


def _make_document(db) -> Document:
    template_service = TemplateService(db)
    template = template_service.get_default_template()
    user = User(name="Test", email=f"{uuid.uuid4()}@test.com", password_hash=hash_password("x"))
    db.add(user)
    db.flush()
    document = Document(user_id=user.id, template_id=template.id, original_filename="x.docx", status=DocumentStatus.IN_PROGRESS)
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def test_semantic_search_returns_most_similar_content_first():
    db = SessionLocal()
    try:
        document = _make_document(db)
        embedding_service = EmbeddingService()
        embedding_repo = EmbeddingRepository(db)

        texts = [
            "El proyecto DocuMentor usa FastAPI y PostgreSQL con PGVector.",
            "El equipo de desarrollo está conformado por dos estudiantes.",
            "El clima en Bucaramanga es cálido durante todo el año.",
        ]
        for text in texts:
            embedding_repo.add(document.id, text, embedding_service.embed_text(text))

        query_vector = embedding_service.embed_text("¿Qué tecnologías usa el sistema DocuMentor?")
        results = embedding_repo.search_similar(document.id, query_vector, limit=1)

        assert len(results) == 1
        assert "FastAPI" in results[0].content
    finally:
        db.close()


def test_approving_section_indexes_content_for_future_context(client, auth_headers, uploaded_document):
    from tests.conftest import answer_all_questions

    document_id, sections = uploaded_document
    section_id = sections["Perspectiva del producto"]["id"]

    answer_all_questions(
        client,
        auth_headers,
        document_id,
        section_id,
        "El sistema es independiente y se compone de un frontend, un backend y una base de datos.",
    )
    client.post(f"/api/documents/{document_id}/sections/{section_id}/generate", headers=auth_headers, json={})
    approve_response = client.post(
        f"/api/documents/{document_id}/sections/{section_id}/approve", headers=auth_headers
    )
    assert approve_response.status_code == 200

    db = SessionLocal()
    try:
        repo = EmbeddingRepository(db)
        results = repo.search_similar(
            uuid.UUID(document_id), EmbeddingService().embed_text("perspectiva del producto"), limit=10
        )
        assert any("Perspectiva del producto" in r.content for r in results)
    finally:
        db.close()
