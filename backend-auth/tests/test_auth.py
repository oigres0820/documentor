"""Pruebas del microservicio auth-service (RNF02, sección 29 del prompt).

Las pruebas de aislamiento entre usuarios sobre /api/documents viven en
`backend/tests/test_documents.py` (ese endpoint pertenece al otro
microservicio, `core`); aquí solo se prueba lo que este servicio posee:
registro, login y /me.
"""
from app.core.database import SessionLocal
from app.models.user import User


def test_register_creates_user_with_hashed_password(client):
    response = client.post(
        "/api/auth/register",
        json={"name": "Ana Pérez", "email": "ana@test.com", "password": "supersecreta123"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["user"]["email"] == "ana@test.com"
    assert "access_token" in body

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "ana@test.com").first()
        assert user is not None
        assert user.password_hash != "supersecreta123"
        assert user.password_hash.startswith("$2b$")  # hash bcrypt
    finally:
        db.close()


def test_register_duplicate_email_is_rejected(client):
    payload = {"name": "Ana Pérez", "email": "duplicado@test.com", "password": "supersecreta123"}
    client.post("/api/auth/register", json=payload)
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 409
    assert response.json()["code"] == "CONFLICTO"


def test_login_with_wrong_password_is_rejected(client):
    client.post(
        "/api/auth/register",
        json={"name": "Ana Pérez", "email": "ana2@test.com", "password": "supersecreta123"},
    )
    response = client.post("/api/auth/login", json={"email": "ana2@test.com", "password": "incorrecta"})
    assert response.status_code == 401
    assert response.json()["code"] == "NO_AUTORIZADO"


def test_login_success_returns_valid_token(client):
    client.post(
        "/api/auth/register",
        json={"name": "Ana Pérez", "email": "ana3@test.com", "password": "supersecreta123"},
    )
    response = client.post("/api/auth/login", json={"email": "ana3@test.com", "password": "supersecreta123"})
    assert response.status_code == 200
    token = response.json()["access_token"]

    me_response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "ana3@test.com"


def test_me_without_token_is_unauthorized(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_me_with_invalid_token_is_unauthorized(client):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer token-invalido"})
    assert response.status_code == 401
    assert response.json()["code"] == "NO_AUTORIZADO"
