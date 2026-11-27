"""SectionViewModel — preguntas guiadas, respuestas, generación, regeneración,
edición y aprobación de secciones (RF05-RF14, sección 26)."""
import uuid

from sqlalchemy.orm import Session

from app.exceptions.errors import NotFoundError
from app.models.document import Document, DocumentSection
from app.models.template import TemplateSection
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.repositories.template_repository import TemplateRepository
from app.schemas.document import DocumentSectionOut, QuestionOut
from app.services.generation_service import GenerationService
from app.services.question_service import QuestionService
from app.viewmodels.document_viewmodel import DocumentViewModel


class SectionViewModel:
    def __init__(self, db: Session):
        self.db = db
        self.document_repo = DocumentRepository(db)
        self.template_repo = TemplateRepository(db)
        self.question_service = QuestionService(db)
        self.generation_service = GenerationService(db)
        self.document_vm = DocumentViewModel(db)

    def _get_section_context(
        self, user: User, document_id: uuid.UUID, section_id: uuid.UUID
    ) -> tuple[Document, DocumentSection, TemplateSection]:
        document = self.document_vm.get_document_or_404(document_id, user)
        section = self.document_repo.get_section_for_user(document_id, section_id, user.id)
        if section is None:
            raise NotFoundError("La sección solicitada no existe en este documento.")
        template_section = self.template_repo.get_section(section.template_section_id)
        if template_section is None:
            raise NotFoundError("La configuración de la sección de la plantilla ya no existe.")
        return document, section, template_section

    def to_out(self, section: DocumentSection, template_section: TemplateSection) -> DocumentSectionOut:
        return DocumentSectionOut(
            id=section.id,
            template_section_id=section.template_section_id,
            title=template_section.title,
            content=section.content,
            status=section.status,
            regeneration_count=section.regeneration_count,
            approved=section.approved,
            required=template_section.required,
            order_index=template_section.order_index,
        )

    def list_sections(self, user: User, document_id: uuid.UUID) -> list[DocumentSectionOut]:
        document = self.document_vm.get_document_or_404(document_id, user)
        results = []
        for section in document.sections:
            template_section = self.template_repo.get_section(section.template_section_id)
            results.append(self.to_out(section, template_section))
        return sorted(results, key=lambda s: s.order_index)

    def get_section(self, user: User, document_id: uuid.UUID, section_id: uuid.UUID) -> DocumentSectionOut:
        _, section, template_section = self._get_section_context(user, document_id, section_id)
        return self.to_out(section, template_section)

    def get_next_question(self, user: User, document_id: uuid.UUID, section_id: uuid.UUID) -> QuestionOut | None:
        _, section, template_section = self._get_section_context(user, document_id, section_id)
        question = self.question_service.get_next_question(section, template_section)
        return QuestionOut.model_validate(question) if question else None

    def submit_response(
        self, user: User, document_id: uuid.UUID, section_id: uuid.UUID, answer: str, skip: bool = False
    ) -> QuestionOut | None:
        _, section, template_section = self._get_section_context(user, document_id, section_id)
        question = self.question_service.get_next_question(section, template_section)
        if question is None:
            raise NotFoundError("No hay ninguna pregunta pendiente para responder en esta sección.")
        next_question = self.question_service.submit_answer(section, template_section, question, answer, skip=skip)
        return QuestionOut.model_validate(next_question) if next_question else None

    def edit_response(
        self, user: User, document_id: uuid.UUID, section_id: uuid.UUID, question_id: uuid.UUID, answer: str
    ) -> None:
        _, section, _ = self._get_section_context(user, document_id, section_id)
        self.question_service.edit_response(section, question_id, user.id, answer)

    def generate(
        self, user: User, document_id: uuid.UUID, section_id: uuid.UUID, skip_missing: bool = False
    ) -> DocumentSectionOut:
        _, section, template_section = self._get_section_context(user, document_id, section_id)
        updated = self.generation_service.generate_section(section, template_section, skip_missing)
        return self.to_out(updated, template_section)

    def regenerate(self, user: User, document_id: uuid.UUID, section_id: uuid.UUID) -> DocumentSectionOut:
        _, section, template_section = self._get_section_context(user, document_id, section_id)
        updated = self.generation_service.regenerate_section(section, template_section)
        return self.to_out(updated, template_section)

    def edit_content(
        self, user: User, document_id: uuid.UUID, section_id: uuid.UUID, content: str
    ) -> DocumentSectionOut:
        _, section, template_section = self._get_section_context(user, document_id, section_id)
        updated = self.generation_service.edit_content(section, content)
        return self.to_out(updated, template_section)

    def approve(self, user: User, document_id: uuid.UUID, section_id: uuid.UUID) -> DocumentSectionOut:
        _, section, template_section = self._get_section_context(user, document_id, section_id)
        updated = self.generation_service.approve_section(section, template_section)
        return self.to_out(updated, template_section)
