"""EmbeddingService — uso real de PGVector (RF09, RNF06, sección 7 del prompt).

Genera vectores para el contenido que el usuario proporciona (respuestas,
secciones aprobadas) y expone búsqueda semántica para que ContextService
recupere la información más relevante al generar una sección nueva.

`EMBEDDING_PROVIDER=mock` (por defecto, sin API key) usa un embedding
determinístico basado en hashing de tokens: no es semántico "de verdad",
pero es estable, reproducible, y permite ejercitar la arquitectura completa
de almacenamiento y búsqueda vectorial en PGVector de extremo a extremo.
`EMBEDDING_PROVIDER=openai` usa `text-embedding-3-small` (1536 dimensiones)
para obtener similitud semántica real, sin cambiar ni una línea del resto
del sistema.

RNF06 (Portabilidad): get_embedding_provider() es el punto único de
intercambio de proveedor (mock/OpenAI) mediante variable de entorno, sin
tocar ContextService ni EmbeddingRepository.
"""
from __future__ import annotations

import hashlib
import math
import re
from abc import ABC, abstractmethod

from app.core.config import get_settings

settings = get_settings()

_TOKEN_RE = re.compile(r"[a-záéíóúñü0-9]+", re.IGNORECASE)


class EmbeddingProvider(ABC):
    @abstractmethod
    def embed(self, text: str) -> list[float]:
        ...


class MockEmbeddingProvider(EmbeddingProvider):
    """Embedding hash-based determinístico (bag-of-tokens), dimensión configurable.

    Cada token del texto contribuye a una posición pseudo-aleatoria (pero
    determinística) del vector; el resultado se normaliza. Dos textos que
    comparten muchas palabras quedan más cerca en distancia de coseno que
    dos textos sin relación — suficiente para probar el flujo de
    almacenamiento/recuperación, aunque no capture semántica real como un
    modelo entrenado.
    """

    def __init__(self, dimensions: int):
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = _TOKEN_RE.findall(text.lower())
        if not tokens:
            tokens = ["vacio"]
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign
        norm = math.sqrt(sum(v * v for v in vector)) or 1.0
        return [v / norm for v in vector]


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self):
        from openai import OpenAI

        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_embedding_model

    def embed(self, text: str) -> list[float]:
        response = self.client.embeddings.create(model=self.model, input=text)
        return response.data[0].embedding


def get_embedding_provider() -> EmbeddingProvider:
    if settings.embedding_provider == "openai":
        return OpenAIEmbeddingProvider()
    return MockEmbeddingProvider(settings.embedding_dimensions)


class EmbeddingService:
    def __init__(self, provider: EmbeddingProvider | None = None):
        self.provider = provider or get_embedding_provider()

    def embed_text(self, text: str) -> list[float]:
        return self.provider.embed(text)
