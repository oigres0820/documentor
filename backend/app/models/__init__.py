"""Modelos SQLAlchemy (capa Model de MVVM).

Importar todos los modelos aquí garantiza que Alembic (autogenerate) y
`Base.metadata.create_all` los vean todos a través de una única base
declarativa (`app.core.database.Base`).
"""
from app.models.user import User  # noqa: F401
from app.models.template import (  # noqa: F401
    Template,
    TemplateSection,
    TemplateQuestion,
    TemplateFieldMapping,
)
from app.models.document import (  # noqa: F401
    Document,
    DocumentSection,
    Question,
    Response,
    FieldValue,
    RegenerationLog,
)
from app.models.embedding import DocumentEmbedding  # noqa: F401
