"""Pruebas de carga y análisis de documentos (RF01-RF04, sección 29)."""
from tests.conftest import build_blank_template_docx, build_incomplete_structure_docx


def _upload(client, headers, filename, content, content_type):
    return client.post(
        "/api/documents",
        headers=headers,
        files={"file": (filename, content, content_type)},
    )


def test_upload_valid_docx_succeeds(client, auth_headers):
    content = build_blank_template_docx()
    response = _upload(
        client,
        auth_headers,
        "plantilla.docx",
        content,
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    assert response.status_code == 201
    assert response.json()["status"] == "UPLOADED"


def test_upload_rejects_invalid_extension(client, auth_headers):
    response = _upload(client, auth_headers, "plantilla.pdf", b"contenido", "application/pdf")
    assert response.status_code == 422
    assert "docx" in response.json()["detail"].lower()


def test_upload_rejects_legacy_doc_format_with_clear_message(client, auth_headers):
    response = _upload(
        client, auth_headers, "plantilla.doc", b"contenido", "application/msword"
    )
    assert response.status_code == 422
    assert ".doc" in response.json()["detail"]


def test_upload_rejects_file_over_10mb(client, auth_headers):
    big_content = b"0" * (11 * 1024 * 1024)
    response = _upload(
        client,
        auth_headers,
        "grande.docx",
        big_content,
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    assert response.status_code == 422
    assert "10 MB" in response.json()["detail"]


def test_upload_rejects_corrupt_file(client, auth_headers):
    response = _upload(
        client,
        auth_headers,
        "corrupto.docx",
        b"esto no es un docx valido",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    assert response.status_code == 422
    assert "dañado" in response.json()["detail"] or "protegido" in response.json()["detail"]


def test_analyze_blank_template_detects_all_sections_as_pending(client, auth_headers):
    content = build_blank_template_docx()
    upload = _upload(
        client,
        auth_headers,
        "plantilla.docx",
        content,
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    document_id = upload.json()["id"]

    response = client.post(f"/api/documents/{document_id}/analyze", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "IN_PROGRESS"
    assert body["missing_required_sections"] == []
    assert len(body["pending_sections"]) == body["total_sections"]


def test_analyze_complete_document_marks_sections_ready_for_review_not_pending(client, auth_headers):
    """RF03: una sección que ya trae contenido real en el documento cargado
    (no vacía, sin placeholder) no debe quedar en estado 'PENDING' — eso la
    enviaría al flujo de preguntas guiadas (RF05) como si no tuviera nada.
    Debe quedar en 'PENDING_REVIEW' (igual que el contenido generado por IA
    antes de aprobarse), lista para que el estudiante la revise/edite/apruebe
    directamente. Caso encontrado en verificación manual: al subir una
    plantilla ya diligenciada, todas las secciones se mostraban como
    "Pendiente" con 0% de progreso pese a tener contenido real."""
    content = build_blank_template_docx(complete=True)
    upload = _upload(
        client,
        auth_headers,
        "plantilla_llena.docx",
        content,
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    document_id = upload.json()["id"]

    analyze_response = client.post(f"/api/documents/{document_id}/analyze", headers=auth_headers)
    assert analyze_response.status_code == 200
    body = analyze_response.json()
    assert body["status"] == "PENDING_REVIEW"
    assert body["pending_sections"] == []

    sections_response = client.get(f"/api/documents/{document_id}/sections", headers=auth_headers)
    sections = sections_response.json()
    assert len(sections) == body["total_sections"]
    for section in sections:
        assert section["status"] == "PENDING_REVIEW"
        assert section["content"]
        assert section["approved"] is False


def test_analyze_rejects_document_missing_required_sections(client, auth_headers):
    content = build_incomplete_structure_docx()
    upload = _upload(
        client,
        auth_headers,
        "incompleta.docx",
        content,
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    document_id = upload.json()["id"]

    response = client.post(f"/api/documents/{document_id}/analyze", headers=auth_headers)
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDACION"

    doc_response = client.get(f"/api/documents/{document_id}", headers=auth_headers)
    assert doc_response.json()["status"] == "ERROR"


def test_list_and_delete_document(client, auth_headers, uploaded_document):
    document_id, _ = uploaded_document
    list_response = client.get("/api/documents", headers=auth_headers)
    assert any(d["id"] == document_id for d in list_response.json())

    delete_response = client.delete(f"/api/documents/{document_id}", headers=auth_headers)
    assert delete_response.status_code == 204

    get_response = client.get(f"/api/documents/{document_id}", headers=auth_headers)
    assert get_response.status_code == 404


def test_user_cannot_access_documents_of_another_user(client, auth_headers, other_auth_headers, uploaded_document):
    """Aislamiento entre usuarios (RNF02). Nota: el JWT en sí lo emite el
    microservicio auth-service (ver backend-auth/tests/test_auth.py); aquí
    solo verificamos que, dado un JWT válido de OTRO usuario, el core nunca
    deja ver documentos ajenos."""
    document_id, _ = uploaded_document
    response = client.get(f"/api/documents/{document_id}", headers=other_auth_headers)
    assert response.status_code == 404

    list_response = client.get("/api/documents", headers=other_auth_headers)
    assert list_response.status_code == 200
    assert all(d["id"] != document_id for d in list_response.json())
