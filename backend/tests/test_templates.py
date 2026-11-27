"""Pruebas del sistema de plantillas configurable (RF02, RF08, sección 10)."""
from app.core.database import SessionLocal
from app.models.template import Template
from app.utils.seed_ieee830 import SECTIONS, seed as seed_ieee830


def test_ieee830_template_is_seeded_and_active(client, auth_headers):
    response = client.get("/api/templates/active", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "SRS IEEE 830"
    assert body["active"] is True
    assert len(body["sections"]) == len(SECTIONS)


def test_seed_is_idempotent(client):
    seed_ieee830()
    seed_ieee830()
    db = SessionLocal()
    try:
        count = db.query(Template).filter(Template.name == "SRS IEEE 830").count()
        assert count == 1
    finally:
        db.close()


def test_template_sections_carry_configurable_field_mappings(client, auth_headers):
    response = client.get("/api/templates/active", headers=auth_headers)
    body = response.json()
    all_field_keys = set()
    for section in body["sections"]:
        for question in section["questions"]:
            if question["field_key"]:
                all_field_keys.add(question["field_key"])
    # Estos campos deben existir para que RF08 (reutilización) tenga algo que reutilizar.
    assert {"project_name", "team_members", "technologies"}.issubset(all_field_keys)
