"""Configuración de pruebas del microservicio auth-service.

Usa una base de datos PostgreSQL de pruebas real, la misma que usa
`backend/tests/conftest.py` (`documentor_test`) — en producción ambos
microservicios comparten la base de datos, cada uno mapeando solo sus
propias tablas; aquí se prueba igual: este servicio solo toca `users`.
"""
import os

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://documentor:documentor_dev_password@localhost:5432/documentor_test",
)
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.database import Base, engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture(autouse=True)
def clean_tables():
    yield
    with engine.connect() as conn:
        conn.execute(text('TRUNCATE TABLE "users" CASCADE'))
        conn.commit()


@pytest.fixture()
def client():
    return TestClient(app)
