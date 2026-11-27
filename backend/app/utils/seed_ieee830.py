"""Script de siembra: carga el IEEE 830 como la PRIMERA plantilla configurable
(sección 3 y 10 del prompt del equipo).

Importante: este script sólo INSERTA DATOS. Ninguna sección, pregunta o
mapeo de campos del IEEE 830 está escrita como código en el motor
(`TemplateService`, `DocumentService`, `QuestionService`, `GenerationService`,
`DocxExportService`): todos ellos trabajan de forma genérica sobre
`Template`/`TemplateSection`/`TemplateQuestion`/`TemplateFieldMapping`. Por
eso, para modificar el IEEE 830 (agregar una sección, cambiar una pregunta,
ajustar un estilo) basta con editar estas filas — no el motor — y para
agregar una plantilla nueva basta con escribir un script de siembra análogo
a este, o insertar los datos por un futuro panel de administración.

Ejecutar con: `python -m app.utils.seed_ieee830`
"""
import logging

from app.core.database import SessionLocal
from app.models.template import Template, TemplateFieldMapping, TemplateQuestion, TemplateSection

logger = logging.getLogger("documentor.seed")

DEFAULT_STYLE = {"font": "Arial", "size": 11, "indent": 0.5}
COMMON_PLACEHOLDERS = [
    "[Fecha]", "[Rev]", "[Descripcion]", "[Firma o sello]", "[Nombre]",
    "por definir", "[UTS]", "inserte aquí",
]

# (title, required, instructions, questions[(text, field_key)])
SECTIONS: list[tuple[str, bool, str, list[tuple[str, str | None]]]] = [
    (
        "Introducción",
        True,
        "Redacta una introducción general del documento y del proyecto DocuMentor, explicando "
        "su propósito y contexto en tono técnico y profesional.",
        [
            ("¿Cuál es el nombre de tu proyecto?", "project_name"),
            ("Describe brevemente en qué consiste tu proyecto y qué problema busca resolver.", None),
        ],
    ),
    (
        "Propósito",
        True,
        "Explica el propósito de este documento de especificación de requisitos (SRS): para qué "
        "sirve y a quién está dirigido.",
        [("¿Cuál es el propósito específico de este documento (SRS) para tu proyecto?", "project_purpose")],
    ),
    (
        "Alcance",
        True,
        "Describe el alcance del sistema: qué incluye y qué queda fuera de la primera versión.",
        [
            (
                "¿Cuál es el alcance de tu proyecto? Indica qué funcionalidades incluye la primera "
                "versión y qué queda fuera.",
                "project_scope",
            )
        ],
    ),
    (
        "Personal involucrado",
        True,
        "Lista el personal involucrado en el desarrollo del proyecto, su rol y responsabilidades.",
        [("¿Quiénes conforman el equipo de desarrollo y cuál es el rol de cada integrante?", "team_members")],
    ),
    (
        "Definiciones, acrónimos y abreviaturas",
        False,
        "Define los términos técnicos, acrónimos y abreviaturas usados en el documento.",
        [("¿Qué términos técnicos, acrónimos o abreviaturas importantes debería definir el documento?", None)],
    ),
    (
        "Referencias",
        False,
        "Lista las referencias bibliográficas o normativas utilizadas (estándares, normativas locales, "
        "documentación de librerías).",
        [("¿Qué normas, estándares o fuentes bibliográficas debe citar el documento?", None)],
    ),
    (
        "Perspectiva del producto",
        True,
        "Describe la perspectiva general del producto: cómo se relaciona con otros sistemas y cuál es "
        "su arquitectura general.",
        [
            (
                "¿Cómo describirías la perspectiva general de tu sistema? ¿Es independiente o se "
                "relaciona con otros sistemas?",
                None,
            )
        ],
    ),
    (
        "Funcionalidad del producto",
        True,
        "Describe las funciones principales que ofrece el sistema al usuario, en tono técnico.",
        [
            ("¿Cuáles son las funciones o características principales de tu sistema?", "main_features"),
            ("¿Qué tecnologías principales utiliza o utilizará el sistema?", "technologies"),
        ],
    ),
    (
        "Características de los usuarios",
        True,
        "Describe los tipos de usuario del sistema y sus características (formación, habilidades, "
        "actividades).",
        [
            (
                "¿Quiénes son los usuarios principales del sistema y qué características tienen "
                "(formación, habilidades)?",
                None,
            )
        ],
    ),
    (
        "Restricciones",
        False,
        "Lista las restricciones técnicas, de tiempo, de recursos o normativas del proyecto.",
        [("¿Qué restricciones (técnicas, de tiempo, de recursos, normativas) tiene tu proyecto?", None)],
    ),
    (
        "Suposiciones y dependencias",
        False,
        "Lista las suposiciones y dependencias externas del proyecto.",
        [
            (
                "¿Qué suposiciones estás haciendo o de qué depende tu proyecto (servicios externos, "
                "disponibilidad, etc.)?",
                None,
            )
        ],
    ),
    (
        "Evolución previsible del sistema",
        False,
        "Describe posibles funcionalidades futuras fuera del alcance actual.",
        [("¿Qué funcionalidades futuras te gustaría agregar más adelante, fuera del alcance actual?", None)],
    ),
    (
        "Requisitos funcionales",
        True,
        "Redacta los requisitos funcionales del sistema (identificación, nombre, descripción, "
        "prioridad MoSCoW) a partir de la funcionalidad descrita por el usuario.",
        [
            (
                "Describe, en tus palabras, las funciones específicas que debe cumplir el sistema "
                "(una por una si es posible), para redactarlas como requisitos funcionales.",
                None,
            )
        ],
    ),
    (
        "Requisitos no funcionales",
        True,
        "Redacta los requisitos no funcionales del sistema: rendimiento, seguridad, fiabilidad, "
        "disponibilidad, mantenibilidad y portabilidad.",
        [
            (
                "¿Qué expectativas tienes sobre rendimiento, seguridad, disponibilidad y "
                "mantenibilidad de tu sistema?",
                None,
            ),
            ("¿Qué tecnologías o proveedores usará el sistema (para portabilidad y mantenibilidad)?", "technologies"),
        ],
    ),
    (
        "Apéndices",
        False,
        "Incluye información complementaria: tecnologías y versiones utilizadas, y datos del equipo "
        "de desarrollo.",
        [
            ("Confirma las tecnologías y versiones utilizadas en el proyecto.", "technologies"),
            ("Confirma los integrantes del equipo de desarrollo y su programa académico.", "team_members"),
        ],
    ),
]

FIELD_MAPPINGS: dict[str, list[str]] = {
    "project_name": ["Introducción", "Propósito", "Alcance", "Funcionalidad del producto", "Apéndices"],
    "team_members": ["Personal involucrado", "Apéndices"],
    "technologies": ["Funcionalidad del producto", "Requisitos no funcionales", "Apéndices"],
}


def seed() -> None:
    db = SessionLocal()
    try:
        existing = db.query(Template).filter(Template.name == "SRS IEEE 830").first()
        if existing:
            logger.info("La plantilla 'SRS IEEE 830' ya existe (id=%s); no se vuelve a sembrar.", existing.id)
            return

        template = Template(
            name="SRS IEEE 830",
            description=(
                "Especificación de Requisitos de Software basada en IEEE Std 830-1998, primera "
                "plantilla configurable de DocuMentor."
            ),
            version=1,
            type="academic_srs",
            configuration={"language": "es", "primary_color": "#1F4E79", "accent_color": "#2CA58D"},
            active=True,
        )
        db.add(template)
        db.flush()  # obtiene template.id sin cerrar la transacción

        title_to_section: dict[str, TemplateSection] = {}
        for index, (title, required, instructions, _questions) in enumerate(SECTIONS):
            section = TemplateSection(
                template_id=template.id,
                title=title,
                order_index=index,
                instructions=instructions,
                required=required,
                heading_level=1,
                style_configuration=DEFAULT_STYLE,
                placeholder_markers=COMMON_PLACEHOLDERS,
            )
            db.add(section)
            db.flush()
            title_to_section[title] = section

            for q_index, (question_text, field_key) in enumerate(_questions):
                db.add(
                    TemplateQuestion(
                        template_section_id=section.id,
                        question_text=question_text,
                        order_index=q_index,
                        field_key=field_key,
                    )
                )

        for field_key, section_titles in FIELD_MAPPINGS.items():
            target_ids = [str(title_to_section[t].id) for t in section_titles if t in title_to_section]
            db.add(
                TemplateFieldMapping(
                    template_id=template.id,
                    field_key=field_key,
                    description=f"Campo reutilizable '{field_key}' compartido entre secciones (RF08).",
                    target_section_ids=target_ids,
                )
            )

        db.commit()
        logger.info("Plantilla 'SRS IEEE 830' sembrada correctamente (id=%s) con %d secciones.", template.id, len(SECTIONS))
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    seed()
