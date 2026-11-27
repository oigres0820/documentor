import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.document import (
    Document,
    DocumentSection,
    Question,
    Response,
    FieldValue,
    RegenerationLog,
    SectionStatus,
)


class DocumentRepository:
    """Todas las consultas filtran siempre por `user_id` (RNF02): un usuario
    nunca puede leer, editar ni borrar documentos de otro usuario."""

    def __init__(self, db: Session):
        self.db = db

    # --- Documents -------------------------------------------------
    def create(self, user_id: uuid.UUID, template_id: uuid.UUID, original_filename: str) -> Document:
        doc = Document(user_id=user_id, template_id=template_id, original_filename=original_filename)
        self.db.add(doc)
        self.db.commit()
        self.db.refresh(doc)
        return doc

    def get_for_user(self, document_id: uuid.UUID, user_id: uuid.UUID) -> Optional[Document]:
        stmt = (
            select(Document)
            .where(Document.id == document_id, Document.user_id == user_id)
            .options(selectinload(Document.sections))
        )
        return self.db.execute(stmt).scalars().first()

    def list_for_user(self, user_id: uuid.UUID) -> list[Document]:
        stmt = (
            select(Document)
            .where(Document.user_id == user_id)
            .order_by(Document.created_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def delete(self, document: Document) -> None:
        self.db.delete(document)
        self.db.commit()

    def save(self, document: Document) -> Document:
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    # --- Sections ----------------------------------------------------
    def create_section(
        self,
        document_id: uuid.UUID,
        template_section_id: uuid.UUID,
        content: str = "",
        status: SectionStatus = SectionStatus.PENDING,
    ) -> DocumentSection:
        section = DocumentSection(
            document_id=document_id,
            template_section_id=template_section_id,
            content=content,
            status=status,
        )
        self.db.add(section)
        return section

    def get_section_for_user(
        self, document_id: uuid.UUID, section_id: uuid.UUID, user_id: uuid.UUID
    ) -> Optional[DocumentSection]:
        stmt = (
            select(DocumentSection)
            .join(Document, Document.id == DocumentSection.document_id)
            .where(
                DocumentSection.id == section_id,
                DocumentSection.document_id == document_id,
                Document.user_id == user_id,
            )
        )
        return self.db.execute(stmt).scalars().first()

    def save_section(self, section: DocumentSection) -> DocumentSection:
        self.db.add(section)
        self.db.commit()
        self.db.refresh(section)
        return section

    # --- Questions / Responses ---------------------------------------
    def add_question(self, document_section_id: uuid.UUID, question_text: str, order_index: int, is_followup: bool = False) -> Question:
        question = Question(
            document_section_id=document_section_id,
            question=question_text,
            order_index=order_index,
            is_followup=is_followup,
        )
        self.db.add(question)
        self.db.commit()
        self.db.refresh(question)
        return question

    def get_question_for_user(self, question_id: uuid.UUID, user_id: uuid.UUID) -> Optional[Question]:
        stmt = (
            select(Question)
            .join(DocumentSection, DocumentSection.id == Question.document_section_id)
            .join(Document, Document.id == DocumentSection.document_id)
            .where(Question.id == question_id, Document.user_id == user_id)
        )
        return self.db.execute(stmt).scalars().first()

    def upsert_response(self, question: Question, document_id: uuid.UUID, answer: str) -> Response:
        if question.response is not None:
            question.response.answer = answer
        else:
            response = Response(question_id=question.id, document_id=document_id, answer=answer)
            self.db.add(response)
        question.answered = True
        self.db.add(question)
        self.db.commit()
        self.db.refresh(question)
        return question.response

    # --- Field values (RF08) -----------------------------------------
    def get_field_value(self, document_id: uuid.UUID, field_key: str) -> Optional[FieldValue]:
        stmt = select(FieldValue).where(
            FieldValue.document_id == document_id, FieldValue.field_key == field_key
        )
        return self.db.execute(stmt).scalars().first()

    def upsert_field_value(self, document_id: uuid.UUID, field_key: str, field_value: str) -> FieldValue:
        existing = self.get_field_value(document_id, field_key)
        if existing:
            existing.field_value = field_value
            self.db.add(existing)
            self.db.commit()
            self.db.refresh(existing)
            return existing
        field_value_row = FieldValue(document_id=document_id, field_key=field_key, field_value=field_value)
        self.db.add(field_value_row)
        self.db.commit()
        self.db.refresh(field_value_row)
        return field_value_row

    def list_field_values(self, document_id: uuid.UUID) -> list[FieldValue]:
        stmt = select(FieldValue).where(FieldValue.document_id == document_id)
        return list(self.db.execute(stmt).scalars().all())

    # --- Regeneration log (RF14) ---------------------------------------
    def log_regeneration(self, document_section_id: uuid.UUID) -> None:
        self.db.add(RegenerationLog(document_section_id=document_section_id))
        self.db.commit()

    def count_regenerations(self, document_section_id: uuid.UUID) -> int:
        stmt = select(RegenerationLog).where(RegenerationLog.document_section_id == document_section_id)
        return len(list(self.db.execute(stmt).scalars().all()))
