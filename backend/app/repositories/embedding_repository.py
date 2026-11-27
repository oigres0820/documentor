import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.embedding import DocumentEmbedding


class EmbeddingRepository:
    """RF09 — Acceso a la memoria semántica (PGVector): guarda y busca los
    embeddings de secciones/respuestas ya aprobadas, usados por
    `ContextService` para mantener coherencia entre secciones."""

    def __init__(self, db: Session):
        self.db = db

    def add(
        self,
        document_id: uuid.UUID,
        content: str,
        embedding: list[float],
        section_id: Optional[uuid.UUID] = None,
        metadata: Optional[dict] = None,
    ) -> DocumentEmbedding:
        row = DocumentEmbedding(
            document_id=document_id,
            section_id=section_id,
            content=content,
            embedding=embedding,
            doc_metadata=metadata or {},
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def search_similar(
        self, document_id: uuid.UUID, query_embedding: list[float], limit: int = 5
    ) -> list[DocumentEmbedding]:
        """RF09 — Búsqueda por similitud de coseno (operador `<=>` de PGVector),
        restringida al documento actual (aislamiento por usuario se garantiza
        aguas arriba, porque sólo se llama con documentos ya validados del
        usuario autenticado)."""
        stmt = (
            select(DocumentEmbedding)
            .where(DocumentEmbedding.document_id == document_id)
            .order_by(DocumentEmbedding.embedding.cosine_distance(query_embedding))
            .limit(limit)
        )
        return list(self.db.execute(stmt).scalars().all())
