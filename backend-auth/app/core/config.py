"""Configuración centralizada de la aplicación.

Todas las variables sensibles (claves, secretos, cadenas de conexión) se leen
desde variables de entorno / archivo .env. Nunca se escriben valores reales
directamente en el código (RNF02 — sección 8 del prompt del equipo).
"""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Base de datos
    database_url: str = (
        "postgresql+psycopg://documentor:documentor_dev_password@localhost:5432/documentor"
    )

    # Seguridad
    jwt_secret_key: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # IA
    ai_provider: str = "mock"  # "mock" | "openai" | "gemini"
    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    # Gemini (Google): alternativa gratuita a OpenAI para AIService. Usa el
    # endpoint de Gemini compatible con la librería openai (misma clase
    # cliente, solo cambia base_url/api_key/modelo). Se consigue gratis en
    # aistudio.google.com; no reemplaza EMBEDDING_PROVIDER (RF09), que sigue
    # siendo "mock" | "openai".
    gemini_api_key: str = ""
    gemini_chat_model: str = "gemini-3.6-flash"
    embedding_provider: str = "mock"  # "mock" | "openai"
    embedding_dimensions: int = 1536

    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Archivos
    max_upload_size_mb: int = 10
    upload_storage_dir: str = "./storage/uploads"
    generated_storage_dir: str = "./storage/generated"

    # Reglas de negocio
    max_regenerations_per_section: int = 5
    ai_max_retries: int = 2

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
