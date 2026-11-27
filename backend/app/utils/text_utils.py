import re
import unicodedata


def normalize_heading(text: str) -> str:
    """Normaliza un título de sección para comparación por coincidencia exacta
    (RF02): quita tildes, pasa a minúsculas, colapsa espacios y quita puntuación
    final, pero NO reinterpreta ni infiere significado — sigue siendo una
    comparación de texto directa, no una heurística semántica."""
    text = text.strip().lower()
    text = "".join(
        c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn"
    )
    text = re.sub(r"[.:;]+$", "", text)
    text = re.sub(r"\s+", " ", text)
    return text


_PLACEHOLDER_PATTERN = re.compile(r"\[[^\[\]]{1,120}\]")


def contains_placeholder(content: str, extra_markers: list[str] | None = None) -> bool:
    """Detecta marcadores tipo placeholder mediante comparación directa de
    texto (RF03): corchetes tipo "[Inserte aquí el texto]" o marcadores
    adicionales configurados por la plantilla."""
    if _PLACEHOLDER_PATTERN.search(content):
        return True
    if extra_markers:
        lowered = content.lower()
        for marker in extra_markers:
            if marker.lower() in lowered:
                return True
    return False
