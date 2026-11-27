import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.template import Template, TemplateSection, TemplateFieldMapping


class TemplateRepository:
    """RNF05 (Mantenibilidad) — Acceso a las plantillas configurables
    (`Template`/`TemplateSection`/`TemplateFieldMapping`). El IEEE 830 es sólo
    una fila sembrada por `seed_ieee830.py`; agregar una plantilla nueva no
    requiere tocar este repositorio ni el motor de generación."""
    def __init__(self, db: Session):
        self.db = db

    def get_active_default(self) -> Optional[Template]:
        """Devuelve la primera plantilla activa (hoy: IEEE 830).

        En el futuro, con varias plantillas activas, esto se reemplaza por
        una selección explícita del usuario (`template_id` en la petición);
        el resto del motor ya está preparado para eso porque todo trabaja
        por `template_id`, nunca por nombre fijo.
        """
        stmt = (
            select(Template)
            .where(Template.active.is_(True))
            .options(selectinload(Template.sections).selectinload(TemplateSection.questions))
            .order_by(Template.created_at.asc())
        )
        return self.db.execute(stmt).scalars().first()

    def get_by_id(self, template_id: uuid.UUID) -> Optional[Template]:
        stmt = (
            select(Template)
            .where(Template.id == template_id)
            .options(selectinload(Template.sections).selectinload(TemplateSection.questions))
        )
        return self.db.execute(stmt).scalars().first()

    def list_active(self) -> list[Template]:
        stmt = select(Template).where(Template.active.is_(True)).order_by(Template.created_at.asc())
        return list(self.db.execute(stmt).scalars().all())

    def get_field_mappings(self, template_id: uuid.UUID) -> list[TemplateFieldMapping]:
        stmt = select(TemplateFieldMapping).where(TemplateFieldMapping.template_id == template_id)
        return list(self.db.execute(stmt).scalars().all())

    def get_section(self, section_id: uuid.UUID) -> Optional[TemplateSection]:
        return self.db.get(TemplateSection, section_id)
