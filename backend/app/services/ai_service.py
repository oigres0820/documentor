"""AIService — agente de IA separado de los controladores (sección 12 del prompt).

Expone una interfaz única (`AIService`) con implementaciones intercambiables
seleccionadas por configuración (`AI_PROVIDER`):

- `MockAIProvider`: no requiere API key. Genera preguntas y contenido
  determinístico en español, útil para desarrollar y probar todo el flujo
  sin gastar cuota (decisión explícita del equipo mientras no hay API key).
- `OpenAIProvider`: usa la API real de OpenAI (gpt-4o-mini por defecto).
- `GeminiProvider`: usa la API real de Google Gemini (nivel gratuito
  disponible en aistudio.google.com), a través del endpoint de Gemini
  compatible con la librería `openai` — mismo cliente, solo cambian
  `base_url`, `api_key` y el nombre del modelo (`gemini-3.6-flash` por
  defecto). `OpenAIProvider` y `GeminiProvider` comparten toda la lógica de
  prompts en `_ChatCompletionsProvider`.

RNF03 (fiabilidad): todas las implementaciones se invocan a través de
`generate_with_retries`, que reintenta hasta `AI_MAX_RETRIES` veces ante
fallos transitorios antes de propagar un `AIServiceError` (nunca se pierde
información ya capturada del usuario, porque los reintentos sólo afectan a
la llamada de generación, no a las respuestas ya guardadas en BD).
"""
from __future__ import annotations

import hashlib
import logging
import random
from abc import ABC, abstractmethod

from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type

from app.core.config import get_settings
from app.exceptions.errors import AIServiceError

logger = logging.getLogger("documentor.ai")
settings = get_settings()


class AIProvider(ABC):
    @abstractmethod
    def generate_question(self, section_title: str, instructions: str, context: str) -> str:
        ...

    @abstractmethod
    def generate_followup_question(self, section_title: str, previous_answer: str, context: str) -> str:
        ...

    @abstractmethod
    def generate_section_content(
        self, section_title: str, instructions: str, answers: list[str], context: str, variation: int = 0
    ) -> str:
        """`variation` identifica qué intento de generación es este (0 = primera
        generación, 1, 2, ... = regeneraciones sucesivas, RF14/HU-06). Permite a
        cada proveedor producir una redacción distinta en cada regeneración en
        lugar de repetir literalmente la misma propuesta."""
        ...


class TransientAIError(Exception):
    """Error transitorio (timeout, rate limit) — candidato a reintento."""


class MockAIProvider(AIProvider):
    """Proveedor simulado: contenido determinístico y realista en español,
    sin llamadas externas. Pensado para desarrollo/pruebas sin API key."""

    def generate_question(self, section_title: str, instructions: str, context: str) -> str:
        return (
            f"Para la sección \"{section_title}\", cuéntame la información principal que "
            f"debería incluir esta parte del documento (por ejemplo, lo esencial que un lector "
            f"necesitaría saber al respecto)."
        )

    def generate_followup_question(self, section_title: str, previous_answer: str, context: str) -> str:
        return (
            f"Tu respuesta para \"{section_title}\" quedó un poco breve. "
            f"¿Puedes ampliar con más detalle o algún ejemplo concreto?"
        )

    def generate_section_content(
        self, section_title: str, instructions: str, answers: list[str], context: str, variation: int = 0
    ) -> str:
        cuerpo = " ".join(a.strip() for a in answers if a.strip()) or "Información pendiente de precisar."
        # RF14/HU-06: `variation` (0 = generación inicial, 1..5 = cada regeneración)
        # entra en la semilla para que cada intento elija una apertura distinta,
        # y además se marca explícitamente la versión en el texto — así una
        # regeneración SIEMPRE produce una redacción distinta a la anterior,
        # nunca la respuesta idéntica (antes el mock era 100% determinístico y
        # "Regenerar" no cambiaba el texto, solo el contador).
        seed = int(hashlib.sha256(f"{section_title}|{cuerpo}|{variation}".encode("utf-8")).hexdigest(), 16)
        rnd = random.Random(seed)
        aperturas = [
            "En el marco del presente proyecto, ",
            "Como parte del desarrollo del sistema, ",
            "De acuerdo con la información recopilada, ",
            "En el contexto de esta iniciativa académica, ",
            "Con base en los datos proporcionados, ",
            "Dentro del alcance definido para este trabajo, ",
        ]
        marca_version = f" (versión {variation + 1} de la propuesta)" if variation > 0 else ""
        return (
            f"{rnd.choice(aperturas)}la sección \"{section_title}\" se describe a continuación. "
            f"{cuerpo} "
            f"[Contenido de ejemplo generado por el proveedor de IA simulado (mock){marca_version}; "
            f"actívalo con AI_PROVIDER=openai (+ OPENAI_API_KEY) o AI_PROVIDER=gemini (+ GEMINI_API_KEY, "
            f"nivel gratuito) para obtener redacción real de un modelo.]"
        )


class _ChatCompletionsProvider(AIProvider):
    """Base compartida por los proveedores reales que hablan el protocolo de
    OpenAI Chat Completions (OpenAI y Gemini, vía su endpoint compatible).
    Las subclases solo configuran `self.client`/`self.model` en `__init__`;
    toda la construcción de prompts vive aquí, una sola vez."""

    client: "object"
    model: str

    def _chat(self, system_prompt: str, user_prompt: str) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.4,
            )
            return response.choices[0].message.content.strip()
        except Exception as exc:  # noqa: BLE001 — cualquier fallo de red/API es transitorio
            raise TransientAIError(str(exc)) from exc

    def generate_question(self, section_title: str, instructions: str, context: str) -> str:
        system = (
            "Eres el asistente DocuMentor. Formulas UNA sola pregunta clara, breve y en español "
            "para recopilar información de un estudiante universitario que está diligenciando un "
            "documento académico. No saludes, no expliques, responde solo con la pregunta."
        )
        user = (
            f"Sección del documento: {section_title}\n"
            f"Instrucciones de esta sección: {instructions}\n"
            f"Contexto previo del documento: {context}\n"
            f"Formula la siguiente pregunta guiada."
        )
        return self._chat(system, user)

    def generate_followup_question(self, section_title: str, previous_answer: str, context: str) -> str:
        system = (
            "Eres el asistente DocuMentor. La respuesta anterior del estudiante fue insuficiente. "
            "Formula UNA pregunta de seguimiento breve, clara y en español para obtener el detalle "
            "que falta. Responde solo con la pregunta."
        )
        user = (
            f"Sección: {section_title}\nRespuesta previa insuficiente: {previous_answer}\n"
            f"Contexto: {context}"
        )
        return self._chat(system, user)

    def generate_section_content(
        self, section_title: str, instructions: str, answers: list[str], context: str, variation: int = 0
    ) -> str:
        system = (
            "Eres un redactor técnico académico. Redactas en español, en tono técnico y profesional, "
            "el contenido de una sección de un documento universitario (por ejemplo una Especificación "
            "de Requisitos de Software basada en IEEE 830). Usa la información proporcionada por el "
            "estudiante y el contexto de otras secciones para mantener coherencia; no inventes datos "
            "que el estudiante no haya dado."
        )
        user = (
            f"Sección: {section_title}\n"
            f"Instrucciones específicas de la sección: {instructions}\n"
            f"Respuestas del estudiante: {' | '.join(answers)}\n"
            f"Contexto de coherencia con otras secciones: {context}\n"
            f"Redacta el contenido final de esta sección."
        )
        if variation > 0:
            # RF14/HU-06: el estudiante pidió una alternativa; se le pide
            # explícitamente al modelo que no repita la redacción anterior
            # (la temperatura del modelo real ya ayuda, pero esto lo refuerza).
            user += (
                f"\nEsta es una REGENERACIÓN (intento {variation + 1}): el estudiante ya vio una propuesta "
                f"anterior y pidió una alternativa. Redacta una versión distinta en estructura y frases, "
                f"manteniendo la misma información."
            )
        return self._chat(system, user)


class OpenAIProvider(_ChatCompletionsProvider):
    """Proveedor real usando la API de OpenAI (gpt-4o-mini por defecto)."""

    def __init__(self):
        from openai import OpenAI  # import perezoso: no requerido en modo mock

        if not settings.openai_api_key:
            raise AIServiceError(
                "AI_PROVIDER=openai pero no se configuró OPENAI_API_KEY. "
                "Define la variable de entorno o usa AI_PROVIDER=mock."
            )
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_chat_model


class GeminiProvider(_ChatCompletionsProvider):
    """Proveedor real usando la API de Google Gemini (nivel gratuito en
    aistudio.google.com), a través de su endpoint compatible con la librería
    `openai` — por eso reutiliza la misma clase `OpenAI` del SDK, solo
    apuntando `base_url` al servicio de Google en lugar de OpenAI."""

    GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

    def __init__(self):
        from openai import OpenAI  # import perezoso: no requerido en modo mock

        if not settings.gemini_api_key:
            raise AIServiceError(
                "AI_PROVIDER=gemini pero no se configuró GEMINI_API_KEY. "
                "Consigue una clave gratuita en https://aistudio.google.com/apikey, "
                "defínela en el .env, o usa AI_PROVIDER=mock."
            )
        self.client = OpenAI(api_key=settings.gemini_api_key, base_url=self.GEMINI_BASE_URL)
        self.model = settings.gemini_chat_model


def get_ai_provider() -> AIProvider:
    if settings.ai_provider == "openai":
        return OpenAIProvider()
    if settings.ai_provider == "gemini":
        return GeminiProvider()
    return MockAIProvider()


@retry(
    stop=stop_after_attempt(settings.ai_max_retries + 1),
    wait=wait_fixed(1),
    retry=retry_if_exception_type(TransientAIError),
    reraise=True,
)
def _call_with_retry(func, *args, **kwargs):
    return func(*args, **kwargs)


class AIService:
    """Fachada usada por el resto de servicios; aplica reintentos (RNF03)."""

    def __init__(self, provider: AIProvider | None = None):
        self.provider = provider or get_ai_provider()

    def generate_question(self, section_title: str, instructions: str, context: str) -> str:
        try:
            return _call_with_retry(self.provider.generate_question, section_title, instructions, context)
        except TransientAIError as exc:
            logger.error("Fallo de IA al generar pregunta tras reintentos: %s", exc)
            raise AIServiceError(
                "No fue posible comunicarse con el servicio de IA para generar la pregunta. "
                "Tu progreso no se perdió; intenta nuevamente en unos minutos."
            ) from exc

    def generate_followup_question(self, section_title: str, previous_answer: str, context: str) -> str:
        try:
            return _call_with_retry(
                self.provider.generate_followup_question, section_title, previous_answer, context
            )
        except TransientAIError as exc:
            logger.error("Fallo de IA al generar pregunta de seguimiento: %s", exc)
            raise AIServiceError(
                "No fue posible comunicarse con el servicio de IA. Intenta nuevamente en unos minutos."
            ) from exc

    def generate_section_content(
        self, section_title: str, instructions: str, answers: list[str], context: str, variation: int = 0
    ) -> str:
        try:
            return _call_with_retry(
                self.provider.generate_section_content, section_title, instructions, answers, context, variation
            )
        except TransientAIError as exc:
            logger.error("Fallo de IA al generar contenido tras reintentos: %s", exc)
            raise AIServiceError(
                "No fue posible generar el contenido con IA en este momento. "
                "Tus respuestas quedaron guardadas; puedes intentar nuevamente."
            ) from exc
