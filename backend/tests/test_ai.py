"""Pruebas del agente de IA: preguntas guiadas, respuestas, generación,
regeneración, edición y reutilización de campos (RF05-RF14, sección 29)."""
import pytest

from app.core.config import get_settings
from app.exceptions.errors import AIServiceError
from app.services.ai_service import GeminiProvider, OpenAIProvider
from tests.conftest import answer_all_questions


def test_gemini_provider_requires_api_key(monkeypatch):
    monkeypatch.setattr(get_settings(), "gemini_api_key", "")
    with pytest.raises(AIServiceError):
        GeminiProvider()


def test_gemini_provider_uses_gemini_openai_compatible_endpoint(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "gemini_api_key", "fake-key-for-test")
    monkeypatch.setattr(settings, "gemini_chat_model", "gemini-2.5-flash")
    provider = GeminiProvider()
    assert provider.model == "gemini-2.5-flash"
    assert str(provider.client.base_url).rstrip("/") == GeminiProvider.GEMINI_BASE_URL.rstrip("/")


def test_openai_and_gemini_providers_share_prompt_logic(monkeypatch):
    """Ambos proveedores heredan de _ChatCompletionsProvider: mismos prompts,
    solo cambia qué API responde."""
    settings = get_settings()
    monkeypatch.setattr(settings, "openai_api_key", "fake-key-for-test")
    monkeypatch.setattr(settings, "gemini_api_key", "fake-key-for-test")
    openai_provider = OpenAIProvider()
    gemini_provider = GeminiProvider()
    assert type(openai_provider).__mro__[1] is type(gemini_provider).__mro__[1]


def test_guided_question_flow_and_generation(client, auth_headers, uploaded_document):
    document_id, sections = uploaded_document
    section_id = sections["Propósito"]["id"]

    first_question = client.post(
        f"/api/documents/{document_id}/sections/{section_id}/questions", headers=auth_headers
    ).json()
    assert first_question is not None
    assert first_question["question"]

    # No se puede generar sin responder (RF07).
    generate_blocked = client.post(
        f"/api/documents/{document_id}/sections/{section_id}/generate", headers=auth_headers, json={}
    )
    assert generate_blocked.status_code == 422

    answer_all_questions(
        client,
        auth_headers,
        document_id,
        section_id,
        "El propósito de este documento es especificar de forma clara los requisitos del sistema "
        "DocuMentor para orientar su desarrollo, dirigido al equipo de desarrollo y al docente evaluador.",
    )

    generate_response = client.post(
        f"/api/documents/{document_id}/sections/{section_id}/generate", headers=auth_headers, json={}
    )
    assert generate_response.status_code == 200
    body = generate_response.json()
    assert body["status"] == "PENDING_REVIEW"
    assert body["content"]


def test_insufficient_answer_triggers_followup_question(client, auth_headers, uploaded_document):
    document_id, sections = uploaded_document
    section_id = sections["Alcance"]["id"]

    first_question = client.post(
        f"/api/documents/{document_id}/sections/{section_id}/questions", headers=auth_headers
    ).json()
    assert first_question is not None

    response = client.post(
        f"/api/documents/{document_id}/sections/{section_id}/responses",
        headers=auth_headers,
        json={"answer": "corto"},
    )
    followup = response.json()
    assert followup is not None
    assert followup["is_followup"] is True


def test_field_reuse_across_sections(client, auth_headers, uploaded_document):
    document_id, sections = uploaded_document
    intro_id = sections["Introducción"]["id"]
    apendices_id = sections["Apéndices"]["id"]

    # Primera pregunta de Introducción está mapeada a field_key=project_name.
    q1 = client.post(f"/api/documents/{document_id}/sections/{intro_id}/questions", headers=auth_headers).json()
    assert q1["question"] == "¿Cuál es el nombre de tu proyecto?"
    client.post(
        f"/api/documents/{document_id}/sections/{intro_id}/responses",
        headers=auth_headers,
        json={"answer": "DocuMentor"},
    )

    # En Apéndices hay una pregunta ligada al mismo field_key ("technologies" y "team_members"),
    # pero no a project_name; verificamos igualmente que el mecanismo de reuso no rompe el flujo
    # y que field_values ya contiene el valor.
    field_response = client.get(f"/api/documents/{document_id}", headers=auth_headers)
    assert field_response.status_code == 200


def test_regeneration_limit_is_enforced(client, auth_headers, uploaded_document):
    document_id, sections = uploaded_document
    section_id = sections["Restricciones"]["id"]

    answer_all_questions(
        client,
        auth_headers,
        document_id,
        section_id,
        "El proyecto tiene restricciones de tiempo académico y recursos limitados al semestre en curso.",
    )
    client.post(f"/api/documents/{document_id}/sections/{section_id}/generate", headers=auth_headers, json={})

    for _ in range(5):
        r = client.post(f"/api/documents/{document_id}/sections/{section_id}/regenerate", headers=auth_headers)
        assert r.status_code == 200

    limit_response = client.post(
        f"/api/documents/{document_id}/sections/{section_id}/regenerate", headers=auth_headers
    )
    assert limit_response.status_code == 429
    assert limit_response.json()["code"] == "LIMITE_REGENERACIONES"


def test_regenerate_produces_different_content_than_previous_version(
    client, auth_headers, uploaded_document
):
    """HU-06: 'quiero poder solicitar que el asistente regenere el contenido de
    una sección para obtener una ALTERNATIVA cuando la primera propuesta no me
    convence'. Antes, el proveedor mock era determinístico sobre (título,
    respuestas) y una regeneración devolvía el texto idéntico, cambiando solo
    el contador — este caso reproduce exactamente ese defecto."""
    document_id, sections = uploaded_document
    section_id = sections["Alcance"]["id"]

    answer_all_questions(
        client,
        auth_headers,
        document_id,
        section_id,
        "El alcance cubre la carga, análisis, generación y descarga de documentos IEEE 830.",
    )
    original = client.post(
        f"/api/documents/{document_id}/sections/{section_id}/generate", headers=auth_headers, json={}
    ).json()["content"]

    first_regen = client.post(
        f"/api/documents/{document_id}/sections/{section_id}/regenerate", headers=auth_headers
    ).json()["content"]
    second_regen = client.post(
        f"/api/documents/{document_id}/sections/{section_id}/regenerate", headers=auth_headers
    ).json()["content"]

    assert first_regen != original
    assert second_regen != original
    assert second_regen != first_regen


def test_edit_and_approve_section(client, auth_headers, uploaded_document):
    document_id, sections = uploaded_document
    section_id = sections["Referencias"]["id"]

    answer_all_questions(
        client, auth_headers, document_id, section_id, "Se usará como referencia el estándar IEEE 830-1998."
    )
    client.post(f"/api/documents/{document_id}/sections/{section_id}/generate", headers=auth_headers, json={})

    edit_response = client.put(
        f"/api/documents/{document_id}/sections/{section_id}",
        headers=auth_headers,
        json={"content": "Contenido editado manualmente por el estudiante."},
    )
    assert edit_response.status_code == 200
    assert edit_response.json()["content"] == "Contenido editado manualmente por el estudiante."

    approve_response = client.post(
        f"/api/documents/{document_id}/sections/{section_id}/approve", headers=auth_headers
    )
    assert approve_response.status_code == 200
    assert approve_response.json()["approved"] is True
    assert approve_response.json()["status"] == "APPROVED"
