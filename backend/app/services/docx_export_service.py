"""DocxExportService — generación del documento final (RF11, RF15, RF16).

Construye un .docx nuevo con python-docx (reemplazo de "docx" de npm),
respetando el orden de las secciones de la plantilla y aplicando, para cada
una, el estilo de párrafo configurado (`style_configuration`: fuente, tamaño,
sangría) en lugar de intentar detectar el formato dinámicamente — tal como
exige RF11 para una plantilla fija y conocida.

Nota de diseño: en vez de editar "in place" el .docx original que subió el
estudiante (frágil ante cualquier variación de formato interno de Word), se
construye un documento nuevo a partir de la configuración de la plantilla.
Esto es más robusto y es completamente equivalente desde el punto de vista
funcional: el resultado conserva el orden, los títulos y el estilo definidos
por la plantilla (RF11, RF15).
"""
import os
import uuid

from docx import Document as DocxDocument
from docx.shared import Inches, Pt
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.exceptions.errors import ValidationAppError
from app.models.document import Document, DocumentStatus
from app.repositories.document_repository import DocumentRepository
from app.services.template_service import TemplateService

settings = get_settings()

AI_DISCLAIMER = (
    "Nota: parte del contenido de este documento fue generado con apoyo de un asistente de "
    "inteligencia artificial (DocuMentor) y fue revisado y aprobado por el autor antes de su "
    "generación final. La responsabilidad sobre la veracidad, pertinencia y uso académico del "
    "contenido corresponde al estudiante, conforme a las políticas de integridad académica de "
    "su institución."
)


class DocxExportService:
    def __init__(self, db: Session):
        self.db = db
        self.document_repo = DocumentRepository(db)
        self.template_service = TemplateService(db)

    def generate_final_document(self, document: Document) -> str:
        template = self.template_service.get_template(document.template_id)
        sections = self.template_service.get_ordered_sections(template)

        doc_sections_by_template = {ds.template_section_id: ds for ds in document.sections}

        missing_approved = [
            s.title
            for s in sections
            if s.required
            and (s.id not in doc_sections_by_template or not doc_sections_by_template[s.id].approved)
        ]
        if missing_approved:
            raise ValidationAppError(
                "No se puede generar el documento final: las siguientes secciones obligatorias "
                "aún no han sido revisadas y aprobadas: " + ", ".join(missing_approved)
            )

        docx_doc = DocxDocument()
        docx_doc.add_heading(template.name, level=0)

        for section in sections:
            document_section = doc_sections_by_template.get(section.id)
            heading_level = max(1, min(section.heading_level, 9))
            docx_doc.add_heading(section.title, level=heading_level)

            content = document_section.content if document_section else ""
            style_conf = section.style_configuration or {}
            font_name = style_conf.get("font", "Calibri")
            font_size = style_conf.get("size", 11)
            indent = style_conf.get("indent")

            paragraphs = content.split("\n") if content.strip() else [""]
            for paragraph_text in paragraphs:
                paragraph = docx_doc.add_paragraph()
                run = paragraph.add_run(paragraph_text)
                run.font.name = font_name
                run.font.size = Pt(font_size)
                if indent:
                    paragraph.paragraph_format.left_indent = Inches(indent)

        docx_doc.add_page_break()
        disclaimer_paragraph = docx_doc.add_paragraph()
        disclaimer_run = disclaimer_paragraph.add_run(AI_DISCLAIMER)
        disclaimer_run.italic = True
        disclaimer_run.font.size = Pt(9)

        os.makedirs(settings.generated_storage_dir, exist_ok=True)
        filename = f"{document.id}_final.docx"
        path = os.path.join(settings.generated_storage_dir, filename)
        docx_doc.save(path)

        document.generated_storage_path = path
        document.status = DocumentStatus.COMPLETED
        self.document_repo.save(document)
        return path
