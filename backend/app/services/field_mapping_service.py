"""FieldMappingService — reutilización de información (RF08, sección 14).

Implementa el mapeo PREDEFINIDO y estructurado que pide RF08: cuando el
usuario responde una pregunta ligada a un `field_key` (por ejemplo
`project_name`), el valor se copia automáticamente a `field_values` del
documento, y queda disponible para pre-rellenar preguntas de otras secciones
que compartan ese mismo campo — sin ningún análisis semántico de por medio,
tal como exige el requisito.

La recuperación semántica (PGVector) es una capa ADICIONAL manejada por
`ContextService`/`EmbeddingService`, no un reemplazo de este mecanismo.
"""
import uuid

from sqlalchemy.orm import Session

from app.repositories.document_repository import DocumentRepository


class FieldMappingService:
    def __init__(self, db: Session):
        self.db = db
        self.document_repo = DocumentRepository(db)

    def record_answer_field(self, document_id: uuid.UUID, field_key: str | None, answer: str) -> None:
        """Si la pregunta respondida alimenta un campo reutilizable, lo guarda."""
        if not field_key:
            return
        self.document_repo.upsert_field_value(document_id, field_key, answer)

    def get_reused_value(self, document_id: uuid.UUID, field_key: str | None) -> str | None:
        """Si ya existe un valor para ese campo en este documento, lo reutiliza
        (RF08). El usuario puede luego editarlo de forma independiente por
        sección sin afectar el valor original, porque esto sólo se usa como
        sugerencia inicial, no como enlace permanente."""
        if not field_key:
            return None
        existing = self.document_repo.get_field_value(document_id, field_key)
        return existing.field_value if existing else None

    def get_all_reused_values(self, document_id: uuid.UUID) -> dict[str, str]:
        return {fv.field_key: fv.field_value for fv in self.document_repo.list_field_values(document_id)}
