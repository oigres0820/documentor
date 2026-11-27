"""Router HTTP de documentos (RF01, RF03, RF12, RF15-RF17, sección 26).

Cada endpoint delega toda la lógica de negocio en `DocumentViewModel` (patrón
MVVM): este archivo sólo mapea verbo/ruta HTTP -> caso de uso, sin reglas de
negocio propias. `get_current_user` (RNF02) exige un JWT válido en todos los
endpoints, y cada método del viewmodel filtra por `user_id` para que un
usuario nunca pueda ver ni modificar documentos de otro (aislamiento, RNF02).
"""
import uuid

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.schemas.document import AnalyzeResultOut, DocumentOut, PreviewOut
from app.viewmodels.document_viewmodel import DocumentViewModel

router = APIRouter(prefix="/api/documents", tags=["documents"])


# RF01 — Carga de la plantilla: recibe el .docx, valida y almacena (ver
# DocumentService._validate_upload para las reglas de formato/tamaño/MIME).
@router.post("", response_model=DocumentOut, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content = await file.read()
    return DocumentViewModel(db).upload_document(current_user, file.filename, content, file.content_type)


# RF17 (adaptado) — Historial de documentos del usuario autenticado, en vez de
# la sesión anónima de 24h del IEEE 830 original (ver ARQUITECTURA.md §1).
@router.get("", response_model=list[DocumentOut])
def list_documents(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return DocumentViewModel(db).list_documents(current_user)


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return DocumentViewModel(db).get_document_or_404(document_id, current_user)


# RF17 (adaptado) — Eliminación manual del historial (equivalente al borrado
# automático de la sesión de 24h del documento original).
@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    DocumentViewModel(db).delete_document(current_user, document_id)
    return None


# RF02/RF03/RF04 — Analiza la estructura del .docx cargado contra la
# plantilla activa: detecta secciones existentes, pendientes y obligatorias
# faltantes (ver DocumentService.analyze_document).
@router.post("/{document_id}/analyze", response_model=AnalyzeResultOut)
def analyze_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return DocumentViewModel(db).analyze_document(current_user, document_id)


# RF12 — Vista previa en texto plano del documento (secciones aprobadas y
# pendientes), sin reproducir el formato visual final.
@router.get("/{document_id}/preview", response_model=PreviewOut)
def preview_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return DocumentViewModel(db).get_preview(current_user, document_id)


# RF15/RF16 — Genera (si hace falta) y entrega el documento final .docx para
# su descarga directa desde la interfaz web.
@router.get("/{document_id}/download")
def download_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    path, download_name = DocumentViewModel(db).download_path(current_user, document_id)
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=download_name,
    )
