"""QuestionService — preguntas guiadas (RF05, RF06, RF07, sección 13).

Por cada sección pendiente:
1. Asegura que existan las preguntas base configuradas en la plantilla.
2. Si un campo ya se conoce (reutilización, RF08), autocompleta la respuesta
   sin volver a preguntar.
3. Devuelve la siguiente pregunta sin responder.
4. Al recibir una respuesta, evalúa si es suficiente; si no lo es, formula
   una pregunta de seguimiento (máximo 2, para evitar bucles infinitos) antes
   de permitir avanzar.
"""
import uuid

from sqlalchemy.orm import Session

from app.exceptions.errors import NotFoundError, ValidationAppError
from app.models.document import DocumentSection, Question, SectionStatus
from app.models.template import TemplateSection
from app.repositories.document_repository import DocumentRepository
from app.services.ai_service import AIService
from app.services.context_service import ContextService
from app.services.field_mapping_service import FieldMappingService

MIN_ANSWER_LENGTH = 15
MAX_FOLLOWUPS_PER_SECTION = 2
INSUFFICIENT_ANSWERS = {"no se", "no se aun", "n/a", "no aplica", "??", "..."}


class QuestionService:
    def __init__(self, db: Session):
        self.db = db
        self.document_repo = DocumentRepository(db)
        self.field_mapping_service = FieldMappingService(db)
        self.context_service = ContextService(db)
        self.ai_service = AIService()

    def _ensure_base_questions(self, document_section: DocumentSection, template_section: TemplateSection) -> None:
        if document_section.questions:
            return
        for tpl_question in template_section.questions:
            question = self.document_repo.add_question(
                document_section.id, tpl_question.question_text, tpl_question.order_index
            )
            reused_value = self.field_mapping_service.get_reused_value(
                document_section.document_id, tpl_question.field_key
            )
            if reused_value is not None:
                self.document_repo.upsert_response(question, document_section.document_id, reused_value)

        if not template_section.questions:
            # Plantilla sin preguntas configuradas: generamos una pregunta genérica vía IA.
            generic = self.ai_service.generate_question(
                template_section.title, template_section.instructions, "Sin contexto previo."
            )
            self.document_repo.add_question(document_section.id, generic, 0)

        document_section.status = SectionStatus.ANSWERING
        self.document_repo.save_section(document_section)

    def get_next_question(
        self, document_section: DocumentSection, template_section: TemplateSection
    ) -> Question | None:
        self._ensure_base_questions(document_section, template_section)
        self.db.refresh(document_section)
        for question in sorted(document_section.questions, key=lambda q: q.order_index):
            if not question.answered:
                return question
        return None

    @staticmethod
    def _is_insufficient(answer: str) -> bool:
        normalized = answer.strip().lower()
        if len(normalized) < MIN_ANSWER_LENGTH:
            return True
        if normalized in INSUFFICIENT_ANSWERS:
            return True
        return False

    def submit_answer(
        self,
        document_section: DocumentSection,
        template_section: TemplateSection,
        question: Question,
        answer: str,
        skip: bool = False,
    ) -> Question | None:
        """Guarda la respuesta y decide si hace falta una pregunta de
        seguimiento (RF07). Devuelve la siguiente pregunta pendiente, o None
        si la sección quedó completa."""
        self.document_repo.upsert_response(question, document_section.document_id, answer)

        # RF08: si esta pregunta alimenta un campo reutilizable, se guarda.
        field_key = None
        for tpl_q in template_section.questions:
            if tpl_q.question_text == question.question and tpl_q.order_index == question.order_index:
                field_key = tpl_q.field_key
                break
        if field_key:
            self.field_mapping_service.record_answer_field(document_section.document_id, field_key, answer)

        # RF09: indexar la respuesta para recuperación semántica futura.
        self.context_service.index_text(
            document_section.document_id,
            f"{template_section.title}: {answer}",
            section_id=document_section.id,
            metadata={"type": "respuesta"},
        )

        if not skip and self._is_insufficient(answer):
            followups = [q for q in document_section.questions if q.is_followup]
            if len(followups) < MAX_FOLLOWUPS_PER_SECTION:
                context = self.context_service.build_context_for_section(
                    document_section.document_id, template_section.title, template_section.instructions
                )
                followup_text = self.ai_service.generate_followup_question(
                    template_section.title, answer, context
                )
                next_order = max((q.order_index for q in document_section.questions), default=0) + 1
                return self.document_repo.add_question(
                    document_section.id, followup_text, next_order, is_followup=True
                )

        self.db.refresh(document_section)
        return self.get_next_question(document_section, template_section)

    def edit_response(self, document_section: DocumentSection, question_id: uuid.UUID, user_id: uuid.UUID, new_answer: str) -> None:
        question = self.document_repo.get_question_for_user(question_id, user_id)
        if question is None or question.document_section_id != document_section.id:
            raise NotFoundError("La pregunta indicada no existe para esta sección.")
        self.document_repo.upsert_response(question, document_section.document_id, new_answer)

    def all_required_answered(self, document_section: DocumentSection) -> bool:
        if not document_section.questions:
            return False
        return all(q.answered for q in document_section.questions)

    def collect_answers(self, document_section: DocumentSection) -> list[str]:
        answers = []
        for question in sorted(document_section.questions, key=lambda q: q.order_index):
            if question.response is not None:
                answers.append(question.response.answer)
        return answers
