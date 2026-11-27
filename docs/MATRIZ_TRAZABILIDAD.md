# Matriz de trazabilidad de requisitos — DocuMentor

Estado: `OK` = implementado y verificado (pruebas automatizadas y/o verificación manual real,
descrita abajo). `PARCIAL` = implementado con una limitación documentada.

Verificado con: 29 pruebas pytest contra PostgreSQL 16 + PGVector real (no mocks de base de
datos), un recorrido manual completo vía HTTP (registro → carga → análisis → preguntas →
generación → regeneración → aprobación → descarga → validaciones de error → aislamiento entre
usuarios) y una prueba end-to-end en navegador real (Playwright/Chromium) sobre la UI de React
compilada, ejecutando el mismo recorrido haciendo clic en la interfaz.

## Requisitos funcionales

| Requisito | Implementación | Archivo/Endpoint | Prueba | Estado |
|---|---|---|---|---|
| RF01 — Carga de la plantilla | Validación de extensión/MIME/tamaño (10MB), almacenamiento asociado al documento | `POST /api/documents` — `app/services/document_service.py` | `test_documents.py` (5 casos) + E2E navegador | OK |
| RF02 — Lectura de la plantilla | Lectura con python-docx, comparación por coincidencia exacta de encabezado contra la plantilla activa | `app/utils/docx_utils.py`, `app/services/document_service.py::analyze_document` | `test_documents.py`, `test_templates.py` | OK (ver limitación RF01/.doc abajo) |
| RF03 — Identificación de secciones pendientes | Detección de vacío/placeholder (patrón `[texto]` + marcadores configurables) por sección | `app/utils/text_utils.py::contains_placeholder`, `document_service.py` | `test_documents.py::test_analyze_blank_template_detects_all_sections_as_pending` | OK |
| RF04 — Notificación de errores de carga/formato | HTTP 422 + mensaje en español, sin interrumpir la sesión | `app/exceptions/errors.py`, `app/middleware/error_handler.py` | `test_documents.py` (extensión inválida, .doc, tamaño, corrupto) | OK |
| RF05 — Generación de preguntas guiadas | Preguntas secuenciales en español, con contexto (mapeo + PGVector) | `app/services/question_service.py` — `POST .../sections/{id}/questions` | `test_ai.py::test_guided_question_flow_and_generation` + E2E navegador | OK |
| RF06 — Registro de respuestas del usuario | Guardado y edición de una respuesta anterior | `POST .../responses`, `PUT .../responses/{question_id}` | `test_ai.py`, flujo de edición probado manualmente vía UI (botón "Editar respuesta anterior") | OK |
| RF07 — Solicitud de información faltante | Pregunta de seguimiento ante respuesta insuficiente; bloqueo de generación si faltan respuestas obligatorias | `app/services/question_service.py::_is_insufficient`, `generation_service.py::_assert_can_generate` | `test_ai.py::test_insufficient_answer_triggers_followup_question`, `test_generate_blocked` (dentro de `test_guided_question_flow_and_generation`) | OK |
| RF08 — Reutilización mediante mapeo predefinido | `template_field_mappings` (regla) + `field_values` (valor por documento), autocompletado editable por sección | `app/services/field_mapping_service.py` | `test_templates.py::test_template_sections_carry_configurable_field_mappings`, verificado manualmente extremo a extremo (campo `project_name`/`technologies`/`team_members` reutilizado en "Apéndices" sin volver a preguntar) | OK |
| RF09 — Coherencia entre secciones | `ContextService` combina campos reutilizables + búsqueda semántica PGVector de secciones/respuestas previas | `app/services/context_service.py` | `test_embeddings.py::test_approving_section_indexes_content_for_future_context` | OK |
| RF10 — Generación de contenido mediante IA | `GenerationService` + `AIService` (mock/OpenAI/Gemini), estado `PENDING_REVIEW` | `POST .../sections/{id}/generate` | `test_ai.py` + E2E navegador (botón "Generar contenido con IA") | OK |
| RF11 — Estilo predefinido de la plantilla | `style_configuration` (fuente/tamaño/sangría) por `template_section`, aplicado al exportar | `app/services/docx_export_service.py` | `test_docx.py::test_full_flow_generates_valid_downloadable_docx` (verifica encabezados y contenido en el .docx real) | OK |
| RF12 — Vista previa en texto plano | Vista previa organizada por sección, estado y aprobación | `GET /api/documents/{id}/preview` | `test_documents.py`, `test_docx.py` + E2E navegador (pantalla "Vista previa") | OK |
| RF13 — Edición del contenido generado | Campo de texto simple (`<textarea>`), sin editor enriquecido | `PUT /api/documents/{id}/sections/{section_id}` | `test_ai.py::test_edit_and_approve_section` | OK |
| RF14 — Aceptar/Regenerar/Rechazar y editar | Endpoints `approve`/`regenerate`; edición manual cubre "rechazar y redactar"; límite de 5 regeneraciones controlado en backend (HTTP 429 al superarlo) | `POST .../approve`, `POST .../regenerate` | `test_ai.py::test_regeneration_limit_is_enforced` (verifica exactamente 5 éxitos + 429 en el sexto intento) + E2E navegador | OK |
| RF15 — Generación del documento final | python-docx genera un `.docx` nuevo respetando orden/títulos/estilo de la plantilla; exige secciones obligatorias aprobadas | `app/services/docx_export_service.py::generate_final_document` | `test_docx.py` (verifica encabezados, aviso de responsabilidad, y bloqueo si faltan aprobaciones) | OK |
| RF16 — Descarga del documento final | Descarga directa vía `FileResponse` con nombre descriptivo | `GET /api/documents/{id}/download` | `test_docx.py::test_document_status_becomes_completed_after_download` | OK |
| RF17 — Gestión de la sesión de trabajo | **Adaptado** (ver `ARQUITECTURA.md` §1): cuentas JWT persistentes en vez de sesión anónima de 24h; historial + borrado manual de documentos | `auth_controller.py`, `documents_controller.py` (`DELETE /api/documents/{id}`) | `test_auth.py`, `test_documents.py::test_list_and_delete_document` | OK (adaptado) |

**Limitación documentada de RF01/RF02**: la especificación original permite `.doc` o `.docx`;
`python-docx` (reemplazo de `mammoth`) sólo puede leer `.docx` (formato OOXML). Un archivo `.doc`
legado se rechaza con un mensaje claro en español pidiendo guardarlo como `.docx` (verificado en
`test_documents.py::test_upload_rejects_legacy_doc_format_with_clear_message`), en vez de
procesarlo. Es una limitación técnica de la librería, no una funcionalidad simulada.

## Historias de usuario (HU-01 a HU-09)

| HU | Enunciado (resumen) | Requisito(s) relacionado(s) | Estado |
|---|---|---|---|
| HU-01 | Como estudiante, quiero cargar la plantilla del documento IEEE 830 | RF01, RF02 | OK |
| HU-02 | Quiero que el asistente me explique brevemente qué debe contener cada sección | RF05 (instrucciones de sección) | OK — corregido: antes el campo `TemplateSection.instructions` existía en el backend pero no se mostraba en ninguna pantalla. Se agregó el botón "¿Qué debe contener esta sección?" en `ChatView.tsx` (`frontend/src/views/ChatView.tsx`), alimentado por `GET /api/templates/active` (ya existente, `templates_controller.py`) |
| HU-03 | Quiero que la información ya proporcionada se reutilice automáticamente en otras secciones | RF08 | OK |
| HU-04 | Quiero que el asistente genere una propuesta de redacción a partir de mis respuestas | RF09, RF10 | OK |
| HU-05 | Quiero poder revisar y editar el contenido generado antes de aceptarlo | RF12, RF13 | OK |
| HU-06 | Quiero poder solicitar que se regenere el contenido de una sección | RF14 | OK |
| HU-07 | Quiero descargar el documento final en Word una vez completado | RF15, RF16 | OK |
| HU-08 | Quiero un mensaje claro si el documento no corresponde al formato esperado | RF04 | OK |
| HU-09 | Quiero que la interfaz y las preguntas estén en español | Requisito "Otros" (idioma), toda la UI | OK — toda la interfaz, mensajes de error y preguntas generadas están en español |

## Verificación del diagrama UML de casos de uso

El diagrama entregado (actores **Estudiante** e **IA**) define estos casos de uso, verificados uno a uno contra la implementación:

| Caso de uso (UML) | Requisito(s) | Estado |
|---|---|---|
| Cargar plantilla | RF01 | OK |
| Explicar secciones | HU-02 | OK — corregido en esta revisión (ver tabla de HU arriba) |
| Reutilizar información (`<<include>>` Generar propuesta) | RF08, RF09, RF10 | OK |
| Revisar contenido general (`<<extend>>` Editar contenido generado) | RF12, RF13 | OK |
| Editar contenido generado | RF13 | OK |
| Descargar documento final | RF15, RF16 | OK |
| Solicitar regeneración del contenido (`<<include>>` Regenerar el contenido de la propuesta; `<<extend>>` Enviar mensaje de formato incorrecto) | RF14 (regeneración, límite de 5), RF04 (mensaje de formato incorrecto, validado al cargar) | OK |
| Usar sistema en español | HU-09 | OK |

Antes de esta revisión, el único caso de uso sin una superficie visible para el estudiante era **"Explicar secciones"**: el dato ya existía en la base de datos y en la API (`instructions` de `TemplateSection`), pero ninguna pantalla lo mostraba. Se corrigió agregando un botón desplegable en la pantalla de chat guiado, sin requerir cambios en el backend ni en la base de datos (el endpoint `GET /api/templates/active` ya lo exponía).

## Requisitos no funcionales

| Requisito | Implementación | Verificación | Estado |
|---|---|---|---|
| RNF01 — Rendimiento | FastAPI asíncrono; en el entorno de prueba, análisis y generación (proveedor mock) responden en cientos de milisegundos, muy por debajo de los topes de 5s/15s definidos | Medido de forma manual durante el recorrido HTTP y el E2E de navegador; con el proveedor `openai` real, el tope de 15s depende de la latencia de OpenAI (fuera del control del backend) | OK (bajo mock); dependiente de OpenAI en producción |
| RNF02 — Seguridad | JWT + bcrypt, aislamiento estricto por `user_id` en todos los repositorios, secretos sólo por `.env`, validación de extensión/MIME/tamaño | `test_auth.py` (token inválido/ausente, aislamiento entre usuarios 404), `test_documents.py` (validaciones de archivo) | OK. **Pendiente para producción**: habilitar HTTPS/TLS en el servidor donde se despliegue (no aplica en `localhost`) |
| RNF03 — Fiabilidad | Reintentos automáticos (hasta `AI_MAX_RETRIES=2`) ante fallos transitorios de IA vía `tenacity`; excepciones de negocio con mensaje en español, sin perder respuestas ya guardadas | `app/services/ai_service.py` (decorador `_call_with_retry`) | OK (mecanismo verificado con el proveedor mock; el camino de reintento real se ejercita en la implementación de OpenAI mediante `TransientAIError`) |
| RNF04 — Disponibilidad | Indicadores de carga (`Spinner`) durante generación/análisis en el frontend; objetivo de 95% documentado para el entorno de despliegue | Revisión manual de la UI (todas las vistas muestran estado de carga) | OK como comportamiento local; el objetivo del 95% mensual aplica al entorno de despliegue, no medible en desarrollo |
| RNF05 — Mantenibilidad | Capas independientes (`controllers`/`viewmodels`/`services`/`repositories`/`models`); plantillas configurables por base de datos en vez de código | Estructura del repositorio, `docs/ARQUITECTURA.md` §3 y §7 | OK |
| RNF06 — Portabilidad | Docker multiplataforma; servicios desacoplados (`AIService`, `EmbeddingService` intercambiables por variable de entorno) | `docker-compose.yml` validado con `docker compose config`; cada servicio equivalente probado nativamente (ver README §5) | OK (`docker compose up` no se ejecutó literalmente en el entorno de construcción por no tener demonio Docker disponible; ver nota en README) |

## Verificaciones específicas de la sección 36 del prompt

| Pregunta | Respuesta |
|---|---|
| ¿JWT funciona? | Sí — verificado con token válido, ausente e inválido (`test_auth.py`) |
| ¿Un usuario accede solo a sus documentos? | Sí — otro usuario recibe 404 al intentar acceder (`test_auth.py::test_user_cannot_access_documents_of_another_user`) |
| ¿PostgreSQL funciona realmente? | Sí — todas las pruebas corren contra una instancia real de PostgreSQL 16, no un mock |
| ¿PGVector almacena embeddings? | Sí — columna `vector(1536)` poblada y verificada por SQL directo y por `test_embeddings.py` |
| ¿PGVector realiza búsquedas semánticas? | Sí — `search_similar` usa el operador `<=>` (distancia coseno); verificado devolviendo el resultado más cercano esperado |
| ¿El agente usa el contexto recuperado? | Sí — `ContextService` inyecta el contexto (mapeo + PGVector) en cada llamada de generación |
| ¿Procesa .docx? | Sí, con python-docx (no procesa `.doc` legado, ver limitación documentada arriba) |
| ¿Detecta secciones de la plantilla? | Sí — por coincidencia exacta de encabezado, incluyendo secciones faltantes y placeholders |
| ¿IEEE 830 funciona como plantilla inicial? | Sí — sembrado por `seed_ieee830.py`, 15 secciones, activo por defecto |
| ¿La estructura del IEEE 830 puede modificarse después? | Sí — es 100% datos en `templates`/`template_sections`/etc.; el motor no tiene ninguna sección "quemada" en código |
| ¿Se pueden agregar nuevas plantillas? | Sí — basta un nuevo script de siembra análogo con `active=True`; no requiere tocar el motor |
| ¿Se almacenan las respuestas? | Sí — tabla `responses`, editable vía `PUT .../responses/{question_id}` |
| ¿Se reutiliza información? | Sí — verificado extremo a extremo: `project_name`/`technologies`/`team_members` capturados una vez se reutilizan automáticamente en "Apéndices" |
| ¿La IA formula preguntas? | Sí (proveedor mock por defecto; proveedores reales disponibles con `AI_PROVIDER=openai` o `AI_PROVIDER=gemini`) |
| ¿La IA genera contenido? | Sí, con estado `PENDING_REVIEW` hasta su aprobación |
| ¿Se puede editar? | Sí — antes y después de generar/aprobar |
| ¿Se puede regenerar? | Sí |
| ¿Se respeta el límite de 5 regeneraciones? | Sí — verificado exactamente: 5 regeneraciones exitosas, la 6ª devuelve HTTP 429 |
| ¿Se genera un .docx válido? | Sí — el archivo descargado se reabre con python-docx en la prueba y contiene los encabezados y el aviso de responsabilidad esperados |
| ¿Se puede descargar? | Sí — `GET /api/documents/{id}/download`, probado por API y por clic real en la UI |
| ¿Se manejan correctamente los errores? | Sí — códigos HTTP apropiados (401/404/409/422/429), mensajes en español, sin stack traces al usuario |
| ¿Las claves permanecen protegidas? | Sí — sólo por variables de entorno (`.env`, excluido de git vía `.gitignore`); nunca en el código fuente |

> Modo de IA activo por defecto: **mock** (decisión explícita mientras no se cuenta con una API key
> real). Todo lo anterior se verificó funcionalmente con ese proveedor; al configurar
> `OPENAI_API_KEY` y `AI_PROVIDER=openai`, o `GEMINI_API_KEY` y `AI_PROVIDER=gemini` (nivel gratuito
> en aistudio.google.com), el mismo flujo usa el modelo real sin ningún cambio de código.
