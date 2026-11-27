"""Router HTTP de secciones (RF05-RF14, sección 26): preguntas guiadas,
respuestas, generación/regeneración con IA, edición manual y aprobación.
Toda la orquestación vive en `SectionViewModel`; aquí sólo se expone la ruta
HTTP y se exige un usuario autenticado (RNF02) por endpoint.
"""
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.schemas.document import (
    DocumentSectionOut,
    GenerateSectionIn,
    QuestionOut,
    ResponseIn,
    SectionContentUpdateIn,
)
from app.viewmodels.section_viewmodel import SectionViewModel

router = APIRouter(prefix="/api/documents/{document_id}/sections", tags=["sections"])


@router.get("", response_model=list[DocumentSectionOut])
def list_sections(
    document_id: uuid.UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return SectionViewModel(db).list_sections(current_user, document_id)


@router.get("/{section_id}", response_model=DocumentSectionOut)
def get_section(
    document_id: uuid.UUID,
    section_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SectionViewModel(db).get_section(current_user, document_id, section_id)


# RF05 — Devuelve la siguiente pregunta guiada pendiente de esta sección
# (o None si ya se recopiló toda la información necesaria).
@router.post("/{section_id}/questions", response_model=QuestionOut | None)
def next_question(
    document_id: uuid.UUID,
    section_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SectionViewModel(db).get_next_question(current_user, document_id, section_id)


# RF06/RF07/RF08 — Registra la respuesta (RF06); si es insuficiente genera
# una pregunta de seguimiento (RF07); si corresponde a un campo mapeado, lo
# reutiliza automáticamente en las demás secciones (RF08).
@router.post("/{section_id}/responses", response_model=QuestionOut | None)
def submit_response(
    document_id: uuid.UUID,
    section_id: uuid.UUID,
    payload: ResponseIn,
    skip: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SectionViewModel(db).submit_response(current_user, document_id, section_id, payload.answer, skip=skip)


# RF06 — Permite editar una respuesta ya proporcionada ("Editar respuesta
# anterior" en el chat) sin perder el resto del progreso de la sección.
@router.put("/{section_id}/responses/{question_id}", status_code=204)
def edit_response(
    document_id: uuid.UUID,
    section_id: uuid.UUID,
    question_id: uuid.UUID,
    payload: ResponseIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    SectionViewModel(db).edit_response(current_user, document_id, section_id, question_id, payload.answer)
    return None


# RF09/RF10 — Genera contenido con IA (RF10) usando el contexto de
# coherencia entre secciones (RF09); deja el resultado en PENDING_REVIEW.
@router.post("/{section_id}/generate", response_model=DocumentSectionOut)
def generate_section(
    document_id: uuid.UUID,
    section_id: uuid.UUID,
    payload: GenerateSectionIn = GenerateSectionIn(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SectionViewModel(db).generate(current_user, document_id, section_id, payload.skip_missing)


# RF14 — Regenera el contenido (misma información capturada, nueva
# propuesta de IA); GenerationService limita esto a 5 veces por sección
# devolviendo HTTP 429 al superarlo (ver generation_service.py).
@router.post("/{section_id}/regenerate", response_model=DocumentSectionOut)
def regenerate_section(
    document_id: uuid.UUID,
    section_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SectionViewModel(db).regenerate(current_user, document_id, section_id)


# RF13 — Edición manual del contenido (campo de texto simple), cubre el
# "rechazar y redactar" de RF14.
@router.put("/{section_id}", response_model=DocumentSectionOut)
def edit_section_content(
    document_id: uuid.UUID,
    section_id: uuid.UUID,
    payload: SectionContentUpdateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SectionViewModel(db).edit_content(current_user, document_id, section_id, payload.content)


# RF14 — Aprueba el contenido de la sección como definitivo (requisito
# previo, junto con las demás secciones obligatorias, para RF15).
@router.post("/{section_id}/approve", response_model=DocumentSectionOut)
def approve_section(
    document_id: uuid.UUID,
    section_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SectionViewModel(db).approve(current_user, document_id, section_id)
