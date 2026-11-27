import uuid
from typing import Optional

from pydantic import BaseModel, ConfigDict


class TemplateQuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    question_text: str
    order_index: int
    field_key: Optional[str] = None


class TemplateSectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: str
    order_index: int
    required: bool
    heading_level: int
    instructions: str
    questions: list[TemplateQuestionOut] = []


class TemplateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    description: str
    version: int
    type: str
    active: bool
    sections: list[TemplateSectionOut] = []
