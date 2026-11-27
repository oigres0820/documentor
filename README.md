# DocuMentor — Asistente IA para documentación universitaria

DocuMentor es una aplicación web que ayuda a estudiantes universitarios a redactar, estructurar,
revisar y generar documentación académica (comenzando por una Especificación de Requisitos de
Software basada en IEEE 830), mediante un agente de inteligencia artificial que hace preguntas
guiadas, reutiliza información entre secciones y genera contenido revisable por el estudiante.

> El contenido generado por IA siempre queda en estado "pendiente de revisión": el estudiante debe
> revisarlo, editarlo si es necesario y aprobarlo. La responsabilidad sobre el documento final y su
> uso académico es siempre del estudiante.

## 1. Descripción del proyecto

El proyecto nace de un documento de especificación de requisitos (IEEE 830) construido para un
curso de la Tecnología en Desarrollo de Sistemas Informáticos (UTS). Ese documento define **qué**
debe hacer el sistema (RF01-RF17, RNF01-RNF06); este repositorio lo implementa **de verdad**, con
una arquitectura tecnológica distinta a la sugerida originalmente (ver `docs/ARQUITECTURA.md`,
sección 1, para el detalle completo de cada decisión y su justificación).

Puntos clave de diseño:

- El **IEEE 830 es la primera plantilla configurable**, no una estructura fija grabada en el
  código. El sistema está preparado para modificarlo o para agregar plantillas nuevas sin
  reconstruir la aplicación (ver sección 15 y 16 de este README).
- La aplicación usa **cuentas de usuario reales con JWT** (registro/login), historial de documentos
  y borrado manual — en lugar del modelo de sesión anónima de 24 horas del documento original.
- **PGVector se usa de verdad**: cada respuesta y cada sección aprobada se indexa como embedding y
  se recupera por similitud de coseno para dar contexto y coherencia a la generación de las
  siguientes secciones (RAG real, no decorativo).

## 2. Arquitectura

Arquitectura MVVM de extremo a extremo (backend y frontend). El detalle completo — incluyendo el
modelo de datos, el flujo funcional, el uso de PGVector y las 10 decisiones de adaptación
tecnológica respecto al documento IEEE 830 original — está en **[`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md)**.
La matriz de trazabilidad de requisitos (qué archivo/endpoint/prueba implementa cada RF/RNF) está en
**[`docs/MATRIZ_TRAZABILIDAD.md`](docs/MATRIZ_TRAZABILIDAD.md)**.

## 3. Tecnologías

| Componente | Tecnología |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2 |
| ORM / migraciones | SQLAlchemy 2.0, Alembic |
| Base de datos | PostgreSQL 16 + PGVector |
| Autenticación | JWT (python-jose) + bcrypt (passlib) |
| IA | OpenAI API (gpt-4o-mini) o proveedor "mock" intercambiable |
| Generación de documentos | python-docx |
| Frontend | React 18 + TypeScript + Vite, React Router, Axios |
| Infraestructura | Docker + docker-compose |
| Pruebas | pytest (backend, contra PostgreSQL+PGVector real) |

## 4. Requisitos previos

- Docker y Docker Compose (recomendado para levantar todo con un solo comando), **o**
- Python 3.12+, Node.js 20+ y una instancia de PostgreSQL 16 con la extensión `pgvector`
  disponible, si prefieres ejecutar cada servicio manualmente.

## 5. Instalación (con Docker — recomendado)

```bash
git clone <url-del-repositorio> documentor
cd documentor
cp .env.example .env
# Edita .env si quieres cambiar secretos o activar OpenAI real (ver sección 6 y 13)
docker compose up --build
```

Esto levanta tres contenedores:

- `db`: PostgreSQL 16 + PGVector (puerto 5432).
- `backend`: aplica las migraciones de Alembic, siembra la plantilla IEEE 830 y sirve la API en
  `http://localhost:8000` (documentación interactiva en `http://localhost:8000/docs`).
- `frontend`: build de producción de React servido con nginx en `http://localhost:5173`.

> Nota de verificación: este proyecto fue construido y probado en un entorno sin acceso a un
> demonio Docker, así que cada pieza (migraciones, semilla, API, build de frontend) se verificó
> ejecutando directamente los mismos comandos que usa `docker-compose.yml` contra una instancia
> nativa de PostgreSQL 16 + pgvector, y el `docker-compose.yml` se validó con `docker compose
> config`. Si al ejecutar `docker compose up --build` encuentras alguna diferencia de entorno,
> revisa primero los logs del contenedor `backend` (son las mismas migraciones y el mismo comando
> `seed_ieee830` ya verificados manualmente).

## 6. Variables de entorno

Ver `.env.example` (raíz del proyecto, usado por docker-compose) y `frontend/.env.example`
(usado sólo si ejecutas el frontend fuera de Docker). Nunca subas un `.env` con secretos reales a
un repositorio.

Variables clave:

- `AI_PROVIDER` / `EMBEDDING_PROVIDER`: `mock` (por defecto, sin costo ni API key) u `openai` (real).
- `OPENAI_API_KEY`: sólo necesaria si usas `AI_PROVIDER=openai` o `EMBEDDING_PROVIDER=openai`.
- `JWT_SECRET_KEY`: cámbiala por un secreto largo y aleatorio en cualquier entorno real.
- `DATABASE_URL`: cadena de conexión a PostgreSQL.

## 7. Configuración de PostgreSQL + PGVector

Con Docker, la imagen `pgvector/pgvector:pg16` ya incluye la extensión disponible; la migración
inicial (`backend/alembic/versions/..._initial_schema.py`) ejecuta
`CREATE EXTENSION IF NOT EXISTS vector` automáticamente. Si ejecutas PostgreSQL manualmente,
instala el paquete de tu distribución (por ejemplo `postgresql-16-pgvector` en Ubuntu/Debian) y
asegúrate de que el rol configurado en `DATABASE_URL` pueda crear extensiones.

## 8. Migraciones (Alembic)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head          # aplica el esquema
python -m app.utils.seed_ieee830   # siembra la plantilla IEEE 830 (idempotente)
```

Para crear una nueva migración tras modificar un modelo:

```bash
alembic revision --autogenerate -m "descripcion del cambio"
alembic upgrade head
```

## 9. Ejecución del backend (sin Docker)

```bash
cd backend
source .venv/bin/activate
cp ../.env.example .env   # ajusta DATABASE_URL a tu Postgres local
uvicorn app.main:app --reload --port 8000
```

API interactiva (Swagger) en `http://localhost:8000/docs`.

## 10. Ejecución del frontend (sin Docker)

```bash
cd frontend
cp .env.example .env   # ajusta VITE_API_BASE_URL si el backend no está en localhost:8000
npm install
npm run dev
```

Disponible en `http://localhost:5173`. Importante: si accedes a la app en un host distinto de
`localhost` (por ejemplo `127.0.0.1`), agrega ese origen exacto a `CORS_ORIGINS` en el `.env` del
backend, o el navegador bloqueará las peticiones por política CORS.

## 11. Docker

Ver `docker-compose.yml` (orquesta `db`, `backend`, `frontend`) y los `Dockerfile` de
`backend/` y `frontend/`. El backend aplica migraciones y siembra la plantilla automáticamente al
arrancar el contenedor.

## 12. Autenticación JWT

- `POST /api/auth/register` — crea una cuenta (contraseña con hash bcrypt, nunca en texto plano).
- `POST /api/auth/login` — devuelve un JWT (`access_token`) y los datos del usuario.
- `GET /api/auth/me` — valida el token y devuelve el usuario autenticado.
- Todos los endpoints de documentos requieren `Authorization: Bearer <token>` y filtran siempre por
  el usuario autenticado (un usuario nunca puede ver ni modificar documentos de otro usuario, ver
  `tests/test_auth.py::test_user_cannot_access_documents_of_another_user`).

## 13. Funcionamiento del agente de IA

`AIService` (`backend/app/services/ai_service.py`) define una interfaz única con dos
implementaciones intercambiables por configuración:

- **`mock`** (por defecto): no requiere API key. Genera preguntas y contenido determinístico en
  español para poder probar todo el flujo (carga → preguntas → generación → revisión → descarga)
  sin gastar cuota. El contenido generado en modo mock incluye una nota explícita indicando que es
  de ejemplo.
- **`openai`**: usa la API real de OpenAI (`gpt-4o-mini` por defecto). Actívalo con
  `AI_PROVIDER=openai` y `OPENAI_API_KEY=<tu-clave>` en el `.env` — no se requiere ningún cambio de
  código.

Ante fallos transitorios de la API de IA, el sistema reintenta automáticamente hasta
`AI_MAX_RETRIES` veces (por defecto 2) antes de informar un error claro al usuario, sin perder las
respuestas ya capturadas (RNF03).

## 14. Uso de PGVector

`EmbeddingService` + `EmbeddingRepository` + `ContextService`
(`backend/app/services/embedding_service.py`, `embedding_repository.py`, `context_service.py`)
implementan memoria semántica real:

1. Cada respuesta del usuario y cada sección aprobada se convierte en un embedding y se guarda en
   `document_embeddings` (columna `vector`, PGVector).
2. Antes de generar o regenerar una sección, `ContextService` combina el mapeo estructurado de
   campos reutilizables (RF08) con una búsqueda por similitud de coseno (`<=>` de PGVector) sobre
   las respuestas/secciones ya aprobadas del mismo documento, para dar contexto relevante al modelo
   y mantener coherencia entre secciones (RF09).
3. `EMBEDDING_PROVIDER=mock` (por defecto) usa un embedding determinístico basado en hashing de
   tokens — funcional para ejercitar toda la arquitectura de PGVector sin API key, aunque no es
   semánticamente "inteligente". `EMBEDDING_PROVIDER=openai` (`text-embedding-3-small`) da
   similitud semántica real sin cambiar código.

## 15. Sistema de plantillas configurable

Las tablas `templates`, `template_sections`, `template_questions` y `template_field_mappings`
(`backend/app/models/template.py`) definen toda la estructura de una plantilla: secciones, orden,
si son obligatorias, instrucciones para la IA, estilo de párrafo, marcadores de placeholder y
mapeo de campos reutilizables. **Ningún servicio del motor** (`TemplateService`,
`DocumentService`, `QuestionService`, `GenerationService`, `DocxExportService`) contiene una sola
sección del IEEE 830 escrita en código: todos trabajan de forma genérica sobre estas tablas.

## 16. Cómo modificar el IEEE 830 o agregar una plantilla nueva

El IEEE 830 se carga mediante `backend/app/utils/seed_ieee830.py` (ejecutar con
`python -m app.utils.seed_ieee830`; es idempotente, no duplica si ya existe). Para:

- **Modificar el IEEE 830 actual** (agregar/quitar una sección, cambiar una pregunta, ajustar el
  estilo): edita las estructuras `SECTIONS` / `FIELD_MAPPINGS` en ese archivo (o, en una futura
  iteración, un panel de administración que escriba directamente en esas tablas) y vuelve a
  ejecutar el script, o actualiza las filas correspondientes en la base de datos.
- **Agregar una plantilla nueva** (por ejemplo, FDC-124 u otro formato universitario): escribe un
  script de siembra análogo (mismo patrón: crear un `Template`, sus `TemplateSection`,
  `TemplateQuestion` y `TemplateFieldMapping`) y márcalo como `active=True`. El resto de la
  aplicación (análisis de `.docx`, preguntas guiadas, generación, exportación) funciona con la
  plantilla nueva sin ningún cambio de código.

## 17. Pruebas

```bash
cd backend
source .venv/bin/activate
# Requiere una base de datos de pruebas PostgreSQL+pgvector (ver tests/conftest.py):
# createdb documentor_test && psql documentor_test -c "CREATE EXTENSION vector;"
pytest -v
```

29 pruebas automatizadas cubren: registro/login/aislamiento por usuario (`test_auth.py`), carga y
validación de documentos (`test_documents.py`), sistema de plantillas (`test_templates.py`),
preguntas guiadas/generación/regeneración/edición/aprobación (`test_ai.py`), PGVector
(`test_embeddings.py`) y generación/descarga del `.docx` final (`test_docx.py`). Todas corren
contra una instancia real de PostgreSQL con la extensión `vector` habilitada, no contra mocks de
base de datos.

## 18. Estructura del proyecto

```text
documentor/
├── docker-compose.yml
├── .env.example
├── docs/
│   ├── ARQUITECTURA.md
│   └── MATRIZ_TRAZABILIDAD.md
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/            # config, database, security (JWT/bcrypt)
│   │   ├── models/          # SQLAlchemy (Model de MVVM)
│   │   ├── schemas/         # Pydantic (DTOs de entrada/salida)
│   │   ├── repositories/    # acceso a datos, aislamiento por usuario
│   │   ├── services/        # lógica de negocio (IA, plantillas, documentos, embeddings, docx)
│   │   ├── viewmodels/      # orquestación HTTP <-> servicios (ViewModel de MVVM)
│   │   ├── controllers/     # routers de FastAPI (View de MVVM en el backend)
│   │   ├── middleware/      # autenticación JWT, manejo centralizado de errores
│   │   ├── exceptions/      # excepciones de negocio con mensajes en español
│   │   └── utils/           # lectura de .docx, normalización de texto, seed IEEE 830
│   ├── alembic/             # migraciones
│   ├── tests/                # pytest (29 pruebas)
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── views/            # Login, Registro, Dashboard, Carga, Documento, Chat, Revisión, Vista previa, Descarga
    │   ├── viewmodels/       # hooks/contexto (estado de UI, llamadas a services/)
    │   ├── services/         # cliente Axios por dominio (auth, document, section, template)
    │   ├── components/       # componentes visuales reutilizables
    │   ├── layouts/          # layout autenticado / layout de autenticación
    │   └── router/           # rutas protegidas
    └── package.json
```

## Autores

Proyecto del curso *Nuevas Tecnologías*, Tecnología en Desarrollo de Sistemas Informáticos, Unidades Tecnológicas de Santander (UTS), 2026.

- Sergio Andrés Meneses Flórez
- Joan Franssuat Millán Vargas
