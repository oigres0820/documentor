"""GenerationService — generación, regeneración y revisión humana
(RF07, RF09, RF10, RF13, RF14; secciones 15, 17, 18)."""
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.exceptions.errors import RegenerationLimitError, ValidationAppError
from app.models.document import DocumentSection, SectionStatus
from app.models.template import TemplateSection
from app.repositories.document_repository import DocumentRepository
from app.services.ai_service import AIService
from app.services.context_service import ContextService
from app.services.question_service import QuestionService

settings = get_settings()


class GenerationService:
    def __init__(self, db: Session):
        self.db = db
        self.document_repo = DocumentRepository(db)
        self.context_service = ContextService(db)
        self.ai_service = AIService()
        self.question_service = QuestionService(db)

    def _assert_can_generate(self, document_section: DocumentSection, skip_missing: bool) -> None:
        if skip_missing:
            return
        if not self.question_service.all_required_answered(document_section):
            raise ValidationAppError(
                "Aún hay preguntas obligatorias sin responder en esta sección. "
                "Respóndelas o indica explícitamente que deseas omitirlas."
            )

    def generate_section(
        self,
        document_section: DocumentSection,
        template_section: TemplateSection,
        skip_missing: bool = False,
        variation: int = 0,
    ) -> DocumentSection:
        self._assert_can_generate(document_section, skip_missing)

        answers = self.question_service.collect_answers(document_section)
        context = self.context_service.build_context_for_section(
            document_section.document_id, template_section.title, template_section.instructions
        )
        content = self.ai_service.generate_section_content(
            template_section.title, template_section.instructions, answers, context, variation=variation
        )

        document_section.content = content
        document_section.status = SectionStatus.PENDING_REVIEW
        document_section.approved = False
        return self.document_repo.save_section(document_section)

    def regenerate_section(
        self, document_section: DocumentSection, template_section: TemplateSection
    ) -> DocumentSection:
        current_count = self.document_repo.count_regenerations(document_section.id)
        if current_count >= settings.max_regenerations_per_section:
            raise RegenerationLimitError(
                f"Se alcanzó el límite máximo de {settings.max_regenerations_per_section} "
                "regeneraciones para esta sección. Puedes editar el contenido manualmente."
            )
        self.document_repo.log_regeneration(document_section.id)
        # RF14/HU-06: cada regeneración pasa un número de intento distinto
        # (current_count + 1) para que el contenido generado sea una
        # alternativa real, no una copia idéntica de la propuesta anterior.
        section = self.generate_section(
            document_section, template_section, skip_missing=True, variation=current_count + 1
        )
        section.regeneration_count = current_count + 1
        return self.document_repo.save_section(section)

    def edit_content(self, document_section: DocumentSection, new_content: str) -> DocumentSection:
        """RF13 / RF14 (rechazar y editar manualmente): edición de texto plano."""
        document_section.content = new_content
        document_section.status = SectionStatus.PENDING_REVIEW
        document_section.approved = False
        return self.document_repo.save_section(document_section)

    def approve_section(
        self, document_section: DocumentSection, template_section: TemplateSection
    ) -> DocumentSection:
        document_section.approved = True
        document_section.status = SectionStatus.APPROVED
        saved = self.document_repo.save_section(document_section)

        # RF09: el contenido aprobado alimenta la memoria semántica para dar
        # coherencia a las secciones siguientes.
        self.context_service.index_text(
            document_section.document_id,
            f"{template_section.title}: {saved.content}",
            section_id=document_section.id,
            metadata={"type": "seccion_aprobada"},
        )
        return saved
