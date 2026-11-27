"""Maquina de estados del flujo del 'Antes' (Bucle 1).

El estado vive en disco (`escenarios/<id>/estado.txt`) y es lo que decide el
siguiente paso. Este modulo solo define el orden y las transiciones; no ejecuta
nada (eso es del orquestador).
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


# Orden lineal del flujo. El indice marca el avance.
ORDEN: list[Estado] = [
    Estado.INICIAL,
    Estado.BORRADOR,
    Estado.MAPEADO,
    Estado.FICHADO,
    Estado.ENSAMBLADO,
    Estado.VALIDADO,
    Estado.PUBLICADO,
]

NOMBRE_FICHERO_ESTADO = "estado.txt"


class EstadoPeticion(str, Enum):
    """Maquina de estados de una peticion del formador (Bucle 2), paralela a la
    del escenario. No es lineal: desde `en_revision` se puede ir a aclaracion.
    """

    REDACTADA = "redactada"            # la IA la estructuro y clasifico
    EN_REVISION = "en_revision"        # esperando decision de Virtualware
    INFO_SOLICITADA = "info_solicitada"  # VW tiene dudas; pregunta al formador
    APROBADA = "aprobada"              # VW dio el OK
    RECHAZADA = "rechazada"            # VW la rechazo
    APLICADA = "aplicada"             # la IA aplico/creo el cambio


def siguiente(estado: Estado) -> Estado | None:
    """Devuelve el estado posterior, o None si ya es terminal."""
    i = ORDEN.index(estado)
    return ORDEN[i + 1] if i + 1 < len(ORDEN) else None


def es_terminal(estado: Estado) -> bool:
    return siguiente(estado) is None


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


def escribir_estado(raiz_escenario: Path, estado: Estado) -> None:
    """Persiste el estado del escenario en disco."""
    raiz = Path(raiz_escenario)
    raiz.mkdir(parents=True, exist_ok=True)
    (raiz / NOMBRE_FICHERO_ESTADO).write_text(estado.value + "\n", encoding="utf-8")
