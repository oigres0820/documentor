"""Utilidades de lectura de documentos .docx con python-docx (RF02).

Reemplaza a "mammoth" (propuesto en el IEEE 830 original) manteniendo el
mismo comportamiento: localizar cada sección predefinida por coincidencia
EXACTA de su título de encabezado, sin inferencia genérica de estructura.
"""
from dataclasses import dataclass, field

from docx import Document as DocxDocument
from docx.document import Document as DocxDocumentType

from app.utils.text_utils import normalize_heading


@dataclass
class ExtractedSection:
    raw_title: str
    heading_level: int
    content: str = ""


def _heading_level(paragraph) -> int | None:
    style_name = (paragraph.style.name or "") if paragraph.style else ""
    if style_name.lower().startswith("heading"):
        try:
            return int(style_name.split(" ")[-1])
        except ValueError:
            return 1
    if style_name.lower().startswith("titulo") or style_name.lower().startswith("título"):
        return 1
    return None


def extract_sections(docx_doc: DocxDocumentType) -> dict[str, ExtractedSection]:
    """Recorre los párrafos del documento y agrupa el texto que sigue a cada
    encabezado, hasta el siguiente encabezado. Devuelve un diccionario cuya
    clave es el título normalizado (para comparación exacta) y el valor
    conserva el título original y el contenido asociado."""
    sections: dict[str, ExtractedSection] = {}
    current_key: str | None = None

    for paragraph in docx_doc.paragraphs:
        level = _heading_level(paragraph)
        text = paragraph.text.strip()
        if level is not None and text:
            key = normalize_heading(text)
            sections[key] = ExtractedSection(raw_title=text, heading_level=level, content="")
            current_key = key
            continue
        if current_key and text:
            sections[current_key].content = (sections[current_key].content + "\n" + text).strip()

    return sections


def read_docx_bytes(content: bytes) -> DocxDocumentType:
    import io

    return DocxDocument(io.BytesIO(content))
