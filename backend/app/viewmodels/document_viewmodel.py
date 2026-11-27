"""DocumentViewModel — orquesta DocumentService/TemplateService para las
peticiones HTTP de documentos: carga, análisis, listado, vista previa,
descarga y eliminación (RF01-RF04, RF12, RF15-RF17, sección 26)."""
import uuid

from sqlalchemy.orm import Session

from app.exceptions.errors import NotFoundError
from app.models.document import Document
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.repositories.template_repository import TemplateRepository
from app.schemas.document import AnalyzeResultOut, DocumentOut, PreviewOut, PreviewSectionOut
from app.services.docx_export_service import DocxExportService
from app.services.document_service import DocumentService
from app.services.template_service import TemplateService


class DocumentViewModel:
    def __init__(self, db: Session):
        self.db = db
        self.document_repo = DocumentRepository(db)
        self.template_repo = TemplateRepository(db)
        self.document_service = DocumentService(db)
        self.template_service = TemplateService(db)
        self.docx_export_service = DocxExportService(db)

    def get_document_or_404(self, document_id: uuid.UUID, user: User) -> Document:
        document = self.document_repo.get_for_user(document_id, user.id)
        if document is None:
            raise NotFoundError("El documento solicitado no existe o no te pertenece.")
        return document

    def list_documents(self, user: User) -> list[DocumentOut]:
        documents = self.document_repo.list_for_user(user.id)
        return [DocumentOut.model_validate(d) for d in documents]

    def upload_document(self, user: User, filename: str, content: bytes, content_type: str | None) -> DocumentOut:
        document = self.document_service.create_document(user.id, filename, content, content_type)
        return DocumentOut.model_validate(document)

    def analyze_document(self, user: User, document_id: uuid.UUID) -> AnalyzeResultOut:
        document = self.get_document_or_404(document_id, user)
        result = self.document_service.analyze_document(document)
        self.db.refresh(document)
        return AnalyzeResultOut(
            document_id=document.id,
            status=document.status,
            total_sections=result.total_sections,
            existing_sections=result.existing_sections,
            missing_required_sections=result.missing_required_sections,
            pending_sections=result.pending_sections,
        )

    def delete_document(self, user: User, document_id: uuid.UUID) -> None:
        document = self.get_document_or_404(document_id, user)
        self.document_repo.delete(document)

    def get_preview(self, user: User, document_id: uuid.UUID) -> PreviewOut:
        document = self.get_document_or_404(document_id, user)
        template = self.template_service.get_template(document.template_id)
        sections_by_template = {s.template_section_id: s for s in document.sections}
        ordered_template_sections = self.template_service.get_ordered_sections(template)

        preview_sections = []
        for tpl_section in ordered_template_sections:
            ds = sections_by_template.get(tpl_section.id)
            preview_sections.append(
                PreviewSectionOut(
                    title=tpl_section.title,
                    order_index=tpl_section.order_index,
                    content=ds.content if ds else "",
                    status=ds.status if ds else "PENDING",
                    approved=ds.approved if ds else False,
                )
            )
        return PreviewOut(document_id=document.id, status=document.status, sections=preview_sections)

    def download_path(self, user: User, document_id: uuid.UUID) -> tuple[str, str]:
        document = self.get_document_or_404(document_id, user)
        path = self.docx_export_service.generate_final_document(document)
        base_name = document.original_filename.rsplit(".", 1)[0]
        download_name = f"{base_name}_DocuMentor.docx"
        return path, download_name
