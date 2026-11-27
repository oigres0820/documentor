"""TemplateService — sistema de plantillas configurable (RNF05, sección 10 del prompt).

El motor nunca conoce "IEEE 830" por nombre: sólo sabe leer `Template`,
`TemplateSection`, `TemplateQuestion` y `TemplateFieldMapping` desde la base
de datos. El IEEE 830 es simplemente la plantilla sembrada por
`app/utils/seed_ieee830.py`. Agregar una plantilla nueva, o modificar el
IEEE 830 (otra sección, otra pregunta, otro estilo), es un cambio de datos,
no de código.
"""
import uuid
from typing import Optional

from sqlalchemy.orm import Session

from app.exceptions.errors import NotFoundError
from app.models.template import Template, TemplateSection
from app.repositories.template_repository import TemplateRepository


class TemplateService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = TemplateRepository(db)

    def get_default_template(self) -> Template:
        template = self.repo.get_active_default()
        if template is None:
            raise NotFoundError(
                "No hay ninguna plantilla activa configurada. Ejecuta el script de "
                "inicialización (seed_ieee830) o crea una plantilla nueva."
            )
        return template

    def get_template(self, template_id: uuid.UUID) -> Template:
        template = self.repo.get_by_id(template_id)
        if template is None:
            raise NotFoundError("La plantilla solicitada no existe.")
        return template

    def list_templates(self) -> list[Template]:
        return self.repo.list_active()

    def get_ordered_sections(self, template: Template) -> list[TemplateSection]:
        # Sólo secciones de primer nivel en el orden definido; las subsecciones
        # (parent_id) se anidan bajo su padre cuando corresponda.
        return sorted(
            [s for s in template.sections if s.parent_id is None], key=lambda s: s.order_index
        )

    def get_field_key_for_question(self, section: TemplateSection, question_id: uuid.UUID) -> Optional[str]:
        for q in section.questions:
            if q.id == question_id:
                return q.field_key
        return None
