"""Vocabulario de estados del flujo del 'Antes' (Bucle 1) y su persistencia.

El estado vive en disco (`escenarios/<id>/estado.txt`). Este modulo solo nombra
los estados del dominio VR y los lee/escribe; el ORDEN y las transiciones ya no
viven aqui: son dato y los resuelve `forge/flujo.py` (el orquestador es agnostico).
"""

from __future__ import annotations

from enum import Enum
from pathlib import Path


class Estado(str, Enum):
    """Etapas por las que pasa un escenario antes de publicarse."""

    INICIAL = "inicial"        # existe procedimiento.md crudo; falta entender
    BORRADOR = "borrador"      # existe pasos.md; falta mapear
    MAPEADO = "mapeado"        # existe mapa.md; falta redactar las piezas nuevas
    FICHADO = "fichado"        # fichas de las piezas nuevas redactadas; falta ensamblar
    ENSAMBLADO = "ensamblado"  # existe escenario.md + rules.json; falta validar
    VALIDADO = "validado"      # paso el validador; listo para publicar
    PUBLICADO = "publicado"    # terminal


NOMBRE_FICHERO_ESTADO = "estado.txt"

# La maquina de estados de la peticion del formador (Bucle 2) vive como dato en
# `flujos/peticiones.json` y la conduce `forge/peticiones.py` (event-driven).


def leer_estado(raiz_escenario: Path) -> Estado:
    """Lee el estado del escenario desde disco.

    Si no hay fichero de estado, se asume BORRADOR (recien creado).
    """
    raiz = Path(raiz_escenario)
    ruta = raiz / NOMBRE_FICHERO_ESTADO
    if ruta.exists():
        return Estado(ruta.read_text(encoding="utf-8").strip())
    # Sin estado explicito: si hay un procedimiento crudo, arranca en 'inicial'
    # (hay que entenderlo); si ya hay pasos.md, arranca en 'borrador'.
    if (raiz / "procedimiento.md").exists():
        return Estado.INICIAL
    return Estado.BORRADOR


def escribir_estado(raiz_escenario: Path, estado: Estado | str) -> None:
    """Persiste el estado del escenario en disco. Acepta un `Estado` (vocabulario
    VR) o un `str` cualquiera (el orquestador trabaja con estados como texto)."""
    raiz = Path(raiz_escenario)
    raiz.mkdir(parents=True, exist_ok=True)
    valor = estado.value if isinstance(estado, Estado) else str(estado)
    (raiz / NOMBRE_FICHERO_ESTADO).write_text(valor + "\n", encoding="utf-8")
