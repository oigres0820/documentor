import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.document import DocumentStatus, SectionStatus


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    template_id: uuid.UUID
    original_filename: str
    status: DocumentStatus
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class DocumentSectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    template_section_id: uuid.UUID
    title: str = ""
    content: str
    status: SectionStatus
    regeneration_count: int
    approved: bool
    required: bool = True
    order_index: int = 0


class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    question: str
    order_index: int
    is_followup: bool
    answered: bool


class ResponseIn(BaseModel):
    answer: str = Field(min_length=1)


class ResponseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    question_id: uuid.UUID
    answer: str


class GenerateSectionIn(BaseModel):
    skip_missing: bool = Field(
        default=False,
        description="Permite generar aunque falten campos obligatorios, sólo si el usuario lo pide explícitamente (RF07).",
    )


class SectionContentUpdateIn(BaseModel):
    content: str = Field(min_length=0)


class PreviewSectionOut(BaseModel):
    title: str
    order_index: int
    content: str
    status: SectionStatus
    approved: bool


class PreviewOut(BaseModel):
    document_id: uuid.UUID
    status: DocumentStatus
    sections: list[PreviewSectionOut]


class AnalyzeResultOut(BaseModel):
    document_id: uuid.UUID
    status: DocumentStatus
    total_sections: int
    existing_sections: int
    missing_required_sections: list[str]
    pending_sections: list[str]
