"""DocumentService — carga y análisis de documentos (RF01-RF04, sección 9 y 11).

Responsable de validar el archivo cargado, almacenarlo, y analizar su
estructura comparándola contra la plantilla configurada activa (por defecto,
el IEEE 830 sembrado por `seed_ieee830.py`).
"""
import logging
import os
import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.exceptions.errors import ValidationAppError
from app.models.document import Document, DocumentStatus, SectionStatus
from app.repositories.document_repository import DocumentRepository
from app.services.template_service import TemplateService
from app.utils.docx_utils import extract_sections, read_docx_bytes
from app.utils.text_utils import contains_placeholder, normalize_heading

logger = logging.getLogger("documentor.documents")
settings = get_settings()

ALLOWED_EXTENSIONS = {"docx"}
ALLOWED_MIME_TYPES = {
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/zip",
    "application/octet-stream",  # algunos navegadores no envían el MIME correcto
}


@dataclass
class AnalyzeResult:
    total_sections: int
    existing_sections: int
    missing_required_sections: list[str]
    pending_sections: list[str]


class DocumentService:
    def __init__(self, db: Session):
        self.db = db
        self.document_repo = DocumentRepository(db)
        self.template_service = TemplateService(db)

    # --- Validación (RF01, RF04) ---------------------------------------
    def _validate_upload(self, filename: str, content: bytes, content_type: str | None) -> None:
        if not filename or "." not in filename:
            raise ValidationAppError("El archivo debe tener una extensión .docx.")

        extension = filename.rsplit(".", 1)[-1].lower()
        if extension == "doc":
            raise ValidationAppError(
                "El formato .doc (Word 97-2003) no es compatible con esta versión. "
                "Guarda tu plantilla como .docx desde Word ('Guardar como' → Documento de Word) "
                "y vuelve a intentar la carga."
            )
        if extension not in ALLOWED_EXTENSIONS:
            raise ValidationAppError(
                f"Formato de archivo no soportado (.{extension}). Sube un documento .docx."
            )

        if len(content) == 0:
            raise ValidationAppError("El archivo está vacío.")
        if len(content) > settings.max_upload_size_bytes:
            raise ValidationAppError(
                f"El archivo supera el tamaño máximo permitido de {settings.max_upload_size_mb} MB."
            )

        if content_type and content_type not in ALLOWED_MIME_TYPES:
            raise ValidationAppError(
                "El tipo de archivo enviado no corresponde a un documento de Word (.docx) válido."
            )

        try:
            read_docx_bytes(content)
        except Exception as exc:
            raise ValidationAppError(
                "No fue posible leer el documento: está dañado, protegido con contraseña, "
                "o no es un archivo .docx válido."
            ) from exc

    def _save_file(self, document_id: uuid.UUID, filename: str, content: bytes) -> str:
        os.makedirs(settings.upload_storage_dir, exist_ok=True)
        safe_name = f"{document_id}_{filename}"
        path = os.path.join(settings.upload_storage_dir, safe_name)
        with open(path, "wb") as f:
            f.write(content)
        return path

    def create_document(self, user_id: uuid.UUID, filename: str, content: bytes, content_type: str | None) -> Document:
        self._validate_upload(filename, content, content_type)
        template = self.template_service.get_default_template()
        document = self.document_repo.create(user_id, template.id, filename)
        path = self._save_file(document.id, filename, content)
        document.storage_path = path
        document.status = DocumentStatus.UPLOADED
        return self.document_repo.save(document)

    # --- Análisis (RF02, RF03) -------------------------------------------
    def analyze_document(self, document: Document) -> AnalyzeResult:
        template = self.template_service.get_template(document.template_id)
        template_sections = self.template_service.get_ordered_sections(template)

        try:
            with open(document.storage_path, "rb") as f:
                docx_doc = read_docx_bytes(f.read())
        except Exception as exc:
            document.status = DocumentStatus.ERROR
            document.error_message = "No fue posible reprocesar el archivo almacenado."
            self.document_repo.save(document)
            raise ValidationAppError(document.error_message) from exc

        heading_map = extract_sections(docx_doc)

        existing_titles: list[str] = []
        missing_required: list[str] = []
        pending_titles: list[str] = []

        document.status = DocumentStatus.ANALYZING
        self.document_repo.save(document)

        for section in template_sections:
            key = normalize_heading(section.title)
            extracted = heading_map.get(key)
            content = extracted.content if extracted else ""

            if extracted is not None:
                existing_titles.append(section.title)
            elif section.required:
                missing_required.append(section.title)

            is_pending = (not content.strip()) or contains_placeholder(content, section.placeholder_markers)
            if is_pending:
                pending_titles.append(section.title)

            # Corrección: una sección que YA trae contenido real en el
            # documento cargado (RF02/RF03) no debe quedar en estado
            # "PENDING" (que en el frontend la envía al flujo de preguntas
            # guiadas, RF05) — eso obligaría a repetir la generación aun
            # cuando el estudiante ya diligenció esa sección manualmente.
            # Se crea directamente en "PENDING_REVIEW" (el mismo estado que
            # usa el contenido generado por IA antes de aprobarse, RF14),
            # para que el estudiante pueda revisarla/editarla/aprobarla sin
            # pasar por el chat de IA.
            self.document_repo.create_section(
                document_id=document.id,
                template_section_id=section.id,
                content="" if is_pending else content,
                status=SectionStatus.PENDING if is_pending else SectionStatus.PENDING_REVIEW,
            )

        self.db.commit()

        if missing_required:
            document.status = DocumentStatus.ERROR
            document.error_message = (
                "El documento cargado no corresponde a la plantilla esperada. "
                "Faltan las siguientes secciones obligatorias: " + ", ".join(missing_required)
            )
            self.document_repo.save(document)
            raise ValidationAppError(document.error_message)

        document.status = DocumentStatus.IN_PROGRESS if pending_titles else DocumentStatus.PENDING_REVIEW
        self.document_repo.save(document)

        return AnalyzeResult(
            total_sections=len(template_sections),
            existing_sections=len(existing_titles),
            missing_required_sections=missing_required,
            pending_sections=pending_titles,
        )
