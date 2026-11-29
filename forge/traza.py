"""Traza estructurada por escenario (`<raiz>/traza.jsonl`).

Cada línea es un evento JSON: un paso del orquestador o una llamada al modelo. De
los prompts se guarda el HASH, nunca el texto crudo, para no filtrar contenido ni
datos personales a la traza. Es la base de la auditabilidad (qué modelo, qué
versión de prompt, qué resultado), separada de la memoria (que es aprendizaje).
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

NOMBRE_FICHERO = "traza.jsonl"


def hash_texto(texto: str | None) -> str:
    """Huella corta y estable de un texto; identifica un prompt sin exponerlo."""
    return hashlib.sha256((texto or "").encode("utf-8")).hexdigest()[:16]


def registrar(raiz: Path, **campos) -> None:
    """Añade un evento a la traza del escenario. Antepone marca de tiempo UTC."""
    raiz = Path(raiz)
    raiz.mkdir(parents=True, exist_ok=True)
    evento = {"ts": datetime.now(timezone.utc).isoformat(), **campos}
    with (raiz / NOMBRE_FICHERO).open("a", encoding="utf-8") as fichero:
        fichero.write(json.dumps(evento, ensure_ascii=False) + "\n")


def leer(raiz: Path) -> list[dict]:
    """Lee la traza del escenario (lista de eventos); vacía si no existe."""
    ruta = Path(raiz) / NOMBRE_FICHERO
    if not ruta.exists():
        return []
    return [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines() if linea.strip()]
