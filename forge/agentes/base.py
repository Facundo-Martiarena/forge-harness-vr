"""Contrato base de los agentes.

Un agente hace UNA tarea con herramientas limitadas: lee el catalogo, llama al
modelo y produce uno o varios artefactos (ficheros). No habla con otros agentes.
El orquestador le pasa el contexto y recibe un resultado; quien decide el flujo y
quien escribe en disco (tras validar) es el orquestador, no el agente.
"""

from __future__ import annotations

from collections.abc import Callable
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from forge.catalogo import Catalogo
from forge.modelo import Modelo
from forge.validador import Validador


@dataclass
class Contexto:
    """Todo lo que un agente puede tocar. Herramientas limitadas por diseno."""

    raiz: Path          # carpeta del escenario sobre el que se trabaja
    modelo: Modelo      # proveedor de IA intercambiable
    catalogo: Catalogo  # solo lectura
    validador: Validador | None = None  # herramienta de verificacion (solo lo usa 'verificar')

    consultar_antecedentes: Callable[[str], list[str]] | None = None


@dataclass
class Artefacto:
    """Un fichero que el agente propone escribir. El validador lo revisa antes."""

    tipo: str                 # tipo de salida, elige el esquema (p.ej. 'mapa')
    nombre_fichero: str       # ruta relativa a su destino (p.ej. 'mapa.md')
    contenido: str            # texto a escribir
    datos: dict = field(default_factory=dict)  # objeto validable por esquema
    destino: str = "escenario"  # 'escenario' (ctx.raiz) o 'catalogo' (catalogo.raiz)


@dataclass
class Resultado:
    ok: bool
    artefactos: list[Artefacto] = field(default_factory=list)
    mensaje: str = ""
    avanza: bool = True  # si False, se escriben los artefactos pero NO se avanza de estado
    salida: str | None = None  # etiqueta de rama elegida por el agente (si el paso bifurca)
    resumen_memoria: str | None = None  # nota de dominio que el agente aporta a la memoria

    @property
    def datos(self) -> dict:
        """Atajo: datos del primer artefacto (para registro y tests)."""
        return self.artefactos[0].datos if self.artefactos else {}


class Agente(ABC):
    nombre: str = ""
    tarea: str = ""

    @abstractmethod
    def ejecutar(self, ctx: Contexto) -> Resultado:
        """Produce sus artefactos a partir del contexto."""
