import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import String, Boolean, Integer, DateTime, ForeignKey, func, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Template(Base):
    """Una plantilla configurable (por ejemplo, "SRS IEEE 830 v1").

    El IEEE 830 es sólo la PRIMERA fila de esta tabla: el motor no conoce
    ninguna plantilla por su nombre, sólo trabaja con estas entidades.
    """

    __tablename__ = "templates"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    version: Mapped[int] = mapped_column(Integer, default=1)
    type: Mapped[str] = mapped_column(String(100), default="academic_srs")
    configuration: Mapped[dict] = mapped_column(JSONB, default=dict)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    sections: Mapped[list["TemplateSection"]] = relationship(
        back_populates="template", cascade="all, delete-orphan", order_by="TemplateSection.order_index"
    )
    field_mappings: Mapped[list["TemplateFieldMapping"]] = relationship(
        back_populates="template", cascade="all, delete-orphan"
    )
    documents: Mapped[list["Document"]] = relationship(back_populates="template")  # noqa: F821


class TemplateSection(Base):
    """Una sección (o subsección) configurable dentro de una plantilla."""

    __tablename__ = "template_sections"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    template_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("templates.id", ondelete="CASCADE"), nullable=False
    )
    parent_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("template_sections.id", ondelete="CASCADE"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    instructions: Mapped[str] = mapped_column(
        Text, default="", doc="Instrucciones para la IA al generar esta sección"
    )
    required: Mapped[bool] = mapped_column(Boolean, default=True)
    heading_level: Mapped[int] = mapped_column(Integer, default=1)
    style_configuration: Mapped[dict] = mapped_column(JSONB, default=dict)
    placeholder_markers: Mapped[list] = mapped_column(JSONB, default=list)

    template: Mapped["Template"] = relationship(back_populates="sections")
    parent: Mapped[Optional["TemplateSection"]] = relationship(remote_side=[id])
    questions: Mapped[list["TemplateQuestion"]] = relationship(
        back_populates="template_section",
        cascade="all, delete-orphan",
        order_by="TemplateQuestion.order_index",
    )


class TemplateQuestion(Base):
    """Pregunta base configurada para una sección de la plantilla (RF05)."""

    __tablename__ = "template_questions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    template_section_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("template_sections.id", ondelete="CASCADE"), nullable=False
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    field_key: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, doc="Campo reutilizable que alimenta esta pregunta (RF08)"
    )

    template_section: Mapped["TemplateSection"] = relationship(back_populates="questions")


class TemplateFieldMapping(Base):
    """Mapeo predefinido de reutilización de campos entre secciones (RF08)."""

    __tablename__ = "template_field_mappings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    template_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("templates.id", ondelete="CASCADE"), nullable=False
    )
    field_key: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    target_section_ids: Mapped[list] = mapped_column(
        JSONB, default=list, doc="IDs de template_sections donde se reutiliza este campo"
    )

    template: Mapped["Template"] = relationship(back_populates="field_mappings")
