"""ContextService — coherencia entre secciones (RF09, sección 16 del prompt).

Combina dos fuentes de contexto antes de generar o regenerar una sección:

1. Los campos reutilizables ya conocidos del documento (FieldMappingService,
   RF08 — mapeo estructurado, sin IA).
2. Una búsqueda semántica real en PGVector (EmbeddingService +
   EmbeddingRepository) sobre las respuestas/secciones ya aprobadas del
   mismo documento, para traer lo más relevante aunque no esté en el mapeo
   fijo. Esto es lo que hace de PGVector algo más que un requisito
   decorativo: sin él, sólo se reutilizarían los campos explícitamente
   mapeados.

El resultado es un texto de contexto que se envía como parte del prompt a
`AIService`, reduciendo contradicciones (nombres de proyecto distintos,
tecnologías inconsistentes, etc.).
"""
import uuid

from sqlalchemy.orm import Session

from app.repositories.embedding_repository import EmbeddingRepository
from app.services.embedding_service import EmbeddingService
from app.services.field_mapping_service import FieldMappingService

MAX_SEMANTIC_RESULTS = 5


class ContextService:
    def __init__(self, db: Session):
        self.db = db
        self.embedding_repo = EmbeddingRepository(db)
        self.embedding_service = EmbeddingService()
        self.field_mapping_service = FieldMappingService(db)

    def index_text(self, document_id: uuid.UUID, content: str, section_id: uuid.UUID | None = None, metadata: dict | None = None) -> None:
        """Genera y guarda el embedding de un texto aprobado/relevante (RF09)."""
        if not content or not content.strip():
            return
        vector = self.embedding_service.embed_text(content)
        self.embedding_repo.add(
            document_id=document_id,
            content=content,
            embedding=vector,
            section_id=section_id,
            metadata=metadata or {},
        )

    def build_context_for_section(self, document_id: uuid.UUID, section_title: str, instructions: str) -> str:
        parts: list[str] = []

        reused = self.field_mapping_service.get_all_reused_values(document_id)
        if reused:
            campos = "; ".join(f"{k}: {v}" for k, v in reused.items())
            parts.append(f"Información ya conocida del proyecto (reutilizable): {campos}.")

        query = f"{section_title}. {instructions}"
        query_embedding = self.embedding_service.embed_text(query)
        similares = self.embedding_repo.search_similar(document_id, query_embedding, limit=MAX_SEMANTIC_RESULTS)
        if similares:
            recuperado = " / ".join(s.content[:400] for s in similares)
            parts.append(f"Fragmentos relevantes recuperados semánticamente de otras secciones: {recuperado}.")

        if not parts:
            return "Sin contexto previo disponible todavía."
        return " ".join(parts)
