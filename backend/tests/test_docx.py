"""Pruebas de generación del documento final .docx (RF11, RF15, RF16)."""
import io

from docx import Document as DocxDocument

from tests.conftest import answer_all_questions


def test_download_fails_when_required_sections_not_approved(client, auth_headers, uploaded_document):
    document_id, _ = uploaded_document
    response = client.get(f"/api/documents/{document_id}/download", headers=auth_headers)
    assert response.status_code == 422
    assert "obligatorias" in response.json()["detail"]


def test_full_flow_generates_valid_downloadable_docx(client, auth_headers, uploaded_document):
    document_id, sections = uploaded_document

    required_sections = [(title, s) for title, s in sections.items() if s["required"]]
    for title, section in required_sections:
        answer_all_questions(
            client, auth_headers, document_id, section["id"], f"Respuesta completa y detallada para {title}."
        )
        gen = client.post(
            f"/api/documents/{document_id}/sections/{section['id']}/generate", headers=auth_headers, json={}
        )
        assert gen.status_code == 200, gen.text
        approve = client.post(
            f"/api/documents/{document_id}/sections/{section['id']}/approve", headers=auth_headers
        )
        assert approve.status_code == 200

    preview = client.get(f"/api/documents/{document_id}/preview", headers=auth_headers)
    assert preview.status_code == 200
    assert preview.json()["status"] in ("IN_PROGRESS", "PENDING_REVIEW", "APPROVED")

    download = client.get(f"/api/documents/{document_id}/download", headers=auth_headers)
    assert download.status_code == 200
    assert download.headers["content-type"] == (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )

    docx_doc = DocxDocument(io.BytesIO(download.content))
    headings = [p.text for p in docx_doc.paragraphs if p.style.name.startswith("Heading")]
    for title, _section in required_sections:
        assert title in headings

    full_text = "\n".join(p.text for p in docx_doc.paragraphs)
    assert "revisado y aprobado por el autor" in full_text  # aviso de responsabilidad del estudiante


def test_document_status_becomes_completed_after_download(client, auth_headers, uploaded_document):
    document_id, sections = uploaded_document
    for title, section in [(t, s) for t, s in sections.items() if s["required"]]:
        answer_all_questions(client, auth_headers, document_id, section["id"], f"Respuesta para {title}.")
        client.post(f"/api/documents/{document_id}/sections/{section['id']}/generate", headers=auth_headers, json={})
        client.post(f"/api/documents/{document_id}/sections/{section['id']}/approve", headers=auth_headers)

    client.get(f"/api/documents/{document_id}/download", headers=auth_headers)
    doc_response = client.get(f"/api/documents/{document_id}", headers=auth_headers)
    assert doc_response.json()["status"] == "COMPLETED"
