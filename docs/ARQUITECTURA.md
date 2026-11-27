# DocuMentor — Arquitectura del sistema

## 1. Origen de los requisitos y adaptación tecnológica

La fuente funcional de este proyecto es el documento **"Especificación de requisitos de software — DocuMentor"**, basado en IEEE Std 830-1998, que define las historias de usuario HU-01 a HU-09, los requisitos funcionales RF01 a RF17 y los requisitos no funcionales RNF01 a RNF06.

Ese documento propone una pila tecnológica (React + Node.js/Express + Firebase Firestore/Storage + mammoth + docx-npm, con sesiones anónimas de 24 horas sin cuenta de usuario). Por decisión explícita del equipo de desarrollo, **esa pila se reemplaza** por la siguiente, conservando la intención y el comportamiento funcional de cada requisito:

| Aspecto | IEEE 830 original | Decisión adoptada | Justificación |
|---|---|---|---|
| Backend | Node.js + Express | **Python 3.12 + FastAPI** | Stack definido por el equipo; FastAPI da validación con Pydantic y OpenAPI automático. |
| Persistencia | Cloud Firestore + Firebase Storage | **PostgreSQL + PGVector** | Base de datos relacional real, con soporte nativo de vectores para búsqueda semántica. |
| Acceso de usuario | Sesión anónima UUID v4, cookie HTTP-only, expira a las 24h | **Cuentas reales con JWT** (registro/login), documentos persistentes con historial y borrado manual | El prompt del equipo exige registro, historial y eliminación de documentos; esto reemplaza el modelo de sesión efímera. |
| Lectura de .docx | mammoth | **python-docx** | Librería nativa de Python equivalente. |
| Generación de .docx | docx (npm) | **python-docx** | Ídem. |
| Estructura de plantilla | Fija y codificada (RF02, RF11, RF15: "no requiere reconstruir dinámicamente... plantilla fija y conocida") | **Sistema de plantillas configurable en base de datos**, con IEEE 830 como la primera plantilla cargada (sembrada por script), no como código fijo | El equipo exige explícitamente que el IEEE 830 no quede acoplado al motor: debe poder modificarse o sustituirse sin reconstruir la aplicación. |
| Reutilización de campos (RF08) | Mapeo predefinido fijo, "sin análisis semántico mediante IA" | Se mantiene el **mapeo estructurado** (`field_mappings`) tal como pide RF08, y se añade la **búsqueda semántica por PGVector** como capa adicional de recuperación de contexto (no reemplaza el mapeo, lo complementa) | RF08 pide explícitamente que la reutilización directa NO dependa de IA; la búsqueda semántica se usa para RF09 (coherencia) y RAG, no para decidir qué campo va en qué sección. |
| Hosting sugerido | Vercel + Render | **Docker Compose local** como entorno principal de ejecución y verificación | El equipo pide una aplicación ejecutable localmente; el despliegue en la nube queda documentado como opción futura. |
| IA | gpt-4o-mini vía OpenAI | El `AIService` y el `EmbeddingService` se implementan detrás de una interfaz intercambiable con tres proveedores: **"mock"** (activo por defecto, sin costo), **"openai"** (gpt-4o-mini, de pago desde el primer token) y **"gemini"** (Google, con nivel gratuito real en aistudio.google.com, usado a través del endpoint de Gemini compatible con la librería `openai`). Cambiar de proveedor es una variable de entorno (`AI_PROVIDER=mock\|openai\|gemini`), sin tocar código. | Decisión explícita del equipo: mantener el mock mientras no hay clave, y ofrecer Gemini como alternativa real gratuita a OpenAI (misma librería cliente, solo cambia `base_url`/modelo). |

Todo lo demás del documento original (flujo de preguntas guiadas, límite de 5 regeneraciones, estados `PENDING_REVIEW`, vista previa en texto plano, paleta de colores, idioma español, aviso de responsabilidad del estudiante sobre el contenido de IA, tamaño máximo de 10MB, códigos HTTP 422, reintentos ante fallas de IA, etc.) se conserva tal cual está especificado.

## 2. División en microservicios

DocuMentor está dividido en **2 microservicios independientes**, cada uno con su propio código, su propio proceso FastAPI/Uvicorn y su propio `Dockerfile` — no son "módulos" dentro de un mismo proceso, son 2 contenedores separados que se despliegan, reinician y escalan de forma independiente:

| Microservicio | Carpeta | Responsabilidad | Tablas que posee |
|---|---|---|---|
| **auth-service** | `backend-auth/` | Registro, login, emisión de JWT (`POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`) | `users` |
| **core-service** | `backend/` | Documentos, plantillas, secciones, preguntas guiadas, generación con IA, exportación a `.docx` | `templates`, `documents`, `document_sections`, `questions`, `responses`, `field_values`, `document_embeddings`, etc. |

**Cómo se comunican:** core-service nunca llama por HTTP a auth-service en cada petición (eso añadiría latencia y un punto único de fallo). En vez de eso, los 2 servicios comparten el mismo `JWT_SECRET_KEY` (variable de entorno): auth-service **firma** el token al hacer login, y core-service solo lo **valida** localmente (`middleware/auth.py`, función `decode_access_token`) para saber qué usuario hace la petición. Es el patrón estándar de JWT descentralizado entre microservicios.

**Base de datos:** por simplicidad y tiempo de entrega, ambos microservicios comparten la misma instancia de PostgreSQL (cada uno solo mapea con SQLAlchemy sus propias tablas — auth-service ni siquiera conoce la tabla `documents`). Una evolución futura real sería darle a cada microservicio su propia base de datos ("database per service"), pero no era necesario para demostrar que son 2 servicios desplegables de forma independiente.

**Cómo se exponen al exterior:** un único gateway Nginx (`gateway/nginx.conf`) recibe todo el tráfico en el puerto 8000 y lo enruta por prefijo de ruta — exactamente el mismo patrón de reverse proxy que ya se usa en el despliegue en AWS (ver la entrega de Despliegue):

```
                         ┌─────────────────────┐
Frontend (React) ──────► │   gateway (Nginx)    │
  http://localhost:8000  │   puerto 8000        │
                         └──────────┬───────────┘
                     /api/auth/*    │    /api/*
                    ┌───────────────┴───────────────┐
                    ▼                                ▼
          ┌───────────────────┐          ┌───────────────────────┐
          │   auth-service     │          │     core-service       │
          │   (FastAPI, 8000)  │          │   (FastAPI, 8000)      │
          │   tabla: users      │          │   resto de las tablas  │
          └──────────┬─────────┘          └───────────┬───────────┘
                     │                                 │
                     └───────────────┬─────────────────┘
                                     ▼
                         PostgreSQL + PGVector (compartida)
```

Esto reemplaza al `docker-compose.yml` original (1 solo backend) por uno con 4 servicios de aplicación: `db`, `auth`, `backend` (core) y `gateway`, además de `frontend` — ver `docker-compose.yml` en la raíz del proyecto.

## 3. Arquitectura interna de cada microservicio

```
Frontend (React, MVVM)
      │  HTTPS / JSON (Axios)
      ▼
Gateway (Nginx) ── enruta por prefijo de ruta a cada microservicio
      │
      ▼
FastAPI (Controllers) ──► Middleware (auth JWT, manejo de errores)
      │
      ▼
ViewModels de backend (orquestación de casos de uso, no lógica de negocio pura)
      │
      ▼
Services (AIService, EmbeddingService, QuestionService, GenerationService,
          ContextService, DocumentService, TemplateService, FieldMappingService,
          DocxExportService)
      │
      ▼
Repositories (acceso a datos, SQLAlchemy)
      │
      ▼
PostgreSQL + PGVector
      │
      ▼
OpenAI API (o MockAIProvider) ── python-docx (generación del .docx final)
```

## 4. MVVM

### Backend (MVVM adaptado a una API REST)

- **Model** (`app/models/`): entidades SQLAlchemy — `User`, `Template`, `TemplateSection`, `Document`, `DocumentSection`, `Question`, `Response`, `FieldMapping`, `DocumentEmbedding`, `RegenerationLog`. Representan el estado persistente puro, sin lógica de negocio.
- **ViewModel** (`app/viewmodels/`): capa que traduce entre lo que pide una vista (petición HTTP) y los servicios de negocio. Aquí viven los estados de carga/generación, la transformación de modelos a esquemas de respuesta (DTOs), validaciones de interacción (por ejemplo, "¿puede regenerarse esta sección?") y el manejo de errores de servicio hacia respuestas HTTP. Los controladores son deliberadamente delgados: reciben la petición, llaman al ViewModel correspondiente y devuelven su resultado.
- **View** (`app/controllers/`, los routers de FastAPI): sólo definen rutas, dependencias (auth, sesión de BD) y documentación OpenAPI; no contienen lógica de negocio ni acceso directo a la base de datos.

Este mismo patrón se refleja también dentro de los `services/`, que son el motor de negocio real (dónde vive RF01-RF17), mientras que los `viewmodels/` son el pegamento de presentación entre HTTP y esos servicios — igual que, en el frontend, los ViewModels son el pegamento entre los componentes visuales y los servicios HTTP.

### Frontend (React)

- **View** (`src/views/`): componentes de pantalla puros (Login, Registro, Dashboard, Carga, Chat, Revisión, VistaPrevia, Descarga, Historial). Sólo renderizan UI y delegan toda acción a su ViewModel.
- **ViewModel** (`src/viewmodels/`): hooks de React (`useAuthViewModel`, `useDocumentViewModel`, `useChatViewModel`, `useReviewViewModel`, `useTemplateUploadViewModel`, `useHistoryViewModel`) que manejan estado de carga/error, llaman a los `services/` y exponen a la vista sólo datos y funciones ya listas para usar.
- **Model**: los tipos/DTOs TypeScript que reflejan los esquemas Pydantic del backend, y los `services/` que encapsulan las llamadas Axios a la API.

## 5. Modelo de datos (PostgreSQL)

Ver `backend/alembic/versions/0001_initial.py` para el DDL exacto. Resumen de entidades:

- **users**: id, name, email (único), password_hash, created_at, updated_at.
- **templates**: id, name, description, version, type, configuration (JSONB: estilos globales, idioma, etc.), active, created_at. Es la entidad que hace el sistema de plantillas **configurable**: agregar una plantilla nueva es una fila nueva, no código nuevo.
- **template_sections**: id, template_id, parent_id (subsecciones), title, order_index, instructions (instrucciones para la IA), required, style_configuration (JSONB: fuente, tamaño, sangría, nivel de encabezado), placeholder_markers (JSONB: patrones para detectar contenido pendiente).
- **template_questions**: id, template_section_id, question_text, order_index, field_key (opcional: si esta pregunta alimenta un campo reutilizable).
- **template_field_mappings**: id, template_id, field_key, target_section_ids (JSONB), description — el mapeo predefinido de RF08.
- **documents**: id, user_id (FK), template_id (FK), original_filename, status (`CREATED, UPLOADED, ANALYZING, IN_PROGRESS, PENDING_REVIEW, APPROVED, COMPLETED, ERROR`), storage_path, created_at, updated_at.
- **document_sections**: id, document_id, template_section_id, content, status (`PENDING, ANSWERING, GENERATED, PENDING_REVIEW, APPROVED, REJECTED`), regeneration_count (máx. 5), approved (bool), updated_at.
- **questions**: id, document_section_id, question, order_index, answered (bool) — preguntas guiadas efectivamente formuladas en la sesión de un documento (instancias de `template_questions`, o preguntas de seguimiento generadas dinámicamente por RF07).
- **responses**: id, question_id, document_id, answer, created_at, updated_at — editable (RF06).
- **field_values**: id, document_id, field_key, field_value, updated_at — valores reutilizables por documento (implementa RF08 a nivel de instancia; `template_field_mappings` define la regla, `field_values` guarda el valor concreto).
- **document_embeddings**: id, document_id, section_id (nullable), content, embedding (`vector(1536)`, PGVector), metadata (JSONB) — implementa la sección 7 del prompt: memoria semántica real.
- **regeneration_logs**: id, document_section_id, created_at — para auditar el límite de 5 regeneraciones por sección.

Todas las tablas que dependen de `document_id` se filtran siempre por `document.user_id == current_user.id` a nivel de repositorio, para garantizar el aislamiento entre usuarios (RNF02).

## 6. PGVector — uso real, no decorativo

Cuando el estudiante responde una pregunta o aprueba el contenido de una sección, `EmbeddingService` genera un embedding de ese texto y lo guarda en `document_embeddings`. Cuando `GenerationService` va a generar (o regenerar) el contenido de una sección nueva, `ContextService`:

1. Recupera el mapeo estructurado de `field_values` (reutilización directa, RF08).
2. Ejecuta una búsqueda por similitud de coseno en `document_embeddings` (operador `<=>` de PGVector) contra el texto de la sección actual, para traer las respuestas/secciones previas semánticamente más relevantes del mismo documento (RF09, sección 16 del prompt).
3. Combina ambas fuentes como contexto del prompt enviado a `AIService`.

Esto es lo que permite RAG real: sin PGVector, el sistema sólo podría reutilizar los campos explícitamente mapeados; con PGVector puede recuperar información relevante aunque no esté en el mapeo fijo (por ejemplo, tecnologías mencionadas al pasar en una respuesta de otra sección).

## 7. JWT y seguridad

- `POST /api/auth/register` (en **auth-service**): crea usuario, hash de contraseña con `bcrypt` (passlib).
- `POST /api/auth/login` (en **auth-service**): verifica credenciales, emite JWT (HS256) firmado con `JWT_SECRET_KEY`, expiración `ACCESS_TOKEN_EXPIRE_MINUTES`.
- `GET /api/auth/me` (en **auth-service**): requiere JWT válido (dependencia `get_current_user`), devuelve el usuario autenticado.
- Todos los endpoints de documentos (en **core-service**) dependen de `get_current_user`, que allí solo decodifica el JWT con el mismo `JWT_SECRET_KEY` — no vuelve a pedir credenciales ni llama a auth-service; los repositorios siempre agregan `WHERE user_id = :current_user_id`, de modo que un usuario nunca puede leer/editar/borrar documentos de otro (verificado en pruebas de aislamiento).
- Contraseñas nunca se registran en logs ni se devuelven en respuestas.
- Secretos (JWT, OpenAI) sólo por variables de entorno (`.env`, nunca en el repositorio), compartidos entre ambos microservicios vía `env_file` en `docker-compose.yml`.

## 8. Sistema de plantillas configurable (y por qué el IEEE 830 no queda "quemado")

`TemplateService` no contiene ninguna sección del IEEE 830 escrita en código Python. En su lugar, un script de *seed* (`backend/app/utils/seed_ieee830.py`) inserta en la base de datos una fila en `templates` (name="SRS IEEE 830", version=1, active=true) y sus filas correspondientes en `template_sections`, `template_questions` y `template_field_mappings`, usando exactamente las secciones, instrucciones y mapeo de campos descritos en el documento fuente.

Consecuencia directa: para que el profesor o el equipo modifiquen el IEEE 830 (agregar una sección, cambiar una pregunta, ajustar el estilo), basta con editar esas filas (vía un futuro panel de administración o directamente en BD/seed) — **no se toca el motor de análisis, preguntas, generación ni exportación**, que son 100% genéricos sobre `template_id`. Agregar una plantilla totalmente nueva (por ejemplo FDC-124) es, de la misma forma, un nuevo `template` con sus propias secciones — sin nuevas ramas de código.

## 9. Flujo funcional (resumen end-to-end)

```
Registro/Login (JWT)
   → Crear documento + subir plantilla .docx (RF01, RF04)
   → DocumentService.analyze(): leer con python-docx, comparar contra TemplateSections activas,
     detectar secciones existentes/faltantes/vacías/placeholders (RF02, RF03)
   → Por cada sección pendiente: QuestionService formula preguntas guiadas en español (RF05),
     usando ContextService (mapeo + PGVector) para no repetir lo ya sabido
   → Usuario responde (RF06); si la respuesta es insuficiente, se pide más información (RF07)
   → Al completar los campos requeridos: GenerationService genera contenido con AIService,
     usando ContextService para coherencia entre secciones (RF09, RF10) → estado PENDING_REVIEW
   → Usuario Acepta / Regenera (máx. 5, RF14) / Edita manualmente (RF13, RF17 del prompt)
   → Vista previa en texto plano por sección (RF12)
   → Al aprobar todas las secciones obligatorias: DocxExportService genera el .docx final
     conservando estilos/orden de la plantilla (RF11, RF15) → descarga (RF16)
   → Historial de documentos del usuario; eliminación manual cuando corresponda
```

Ver `docs/MATRIZ_TRAZABILIDAD.md` para el mapeo exacto de cada requisito a su archivo/endpoint/prueba.
