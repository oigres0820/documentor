"""Endpoint auxiliar (no exigido literalmente por la sección 26 del prompt,
pero permitido: "puedes modificar los endpoints si existe una mejor
organización REST") para que el frontend pueda mostrar información de la
plantilla activa antes de cargar un documento.

También es la fuente de datos de HU-02 / caso de uso UML "Explicar
secciones": `TemplateSectionOut.instructions` (sembrado por
`seed_ieee830.py`) es lo que `ChatView` muestra al estudiante cuando pulsa
"¿Qué debe contener esta sección?"."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.schemas.template import TemplateOut
from app.services.template_service import TemplateService

router = APIRouter(prefix="/api/templates", tags=["templates"])


@router.get("/active", response_model=TemplateOut)
def get_active_template(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return TemplateService(db).get_default_template()
