"""Lectura y busqueda del catalogo de piezas reutilizables.

Cada pieza es una ficha `.md` con frontmatter YAML en `catalogo/componentes/`
(N0-N2) o `catalogo/bloques/` (N3). Este modulo las carga en un unico espacio de
ids para que un agente pueda preguntar "existe esta pieza?" y resumir el catalogo
para un prompt. Es una herramienta de solo lectura.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Pieza:
    id: str
    nivel: str
    datos: dict = field(default_factory=dict)
    cuerpo: str = ""
    ruta: Path | None = None

    @property
    def titulo(self) -> str:
        for linea in self.cuerpo.splitlines():
            if linea.startswith("# "):
                return linea[2:].strip()
        return self.id


def piezas_de(fila: dict) -> list[dict]:
    """Piezas de un paso del mapa. Un paso puede mapear a VARIAS piezas (paso
    compuesto). Acepta la forma canonica `piezas: [{pieza, existe, parcial?}]` y
    la forma antigua de una sola pieza (`pieza`/`existe`), normalizando a lista.
    """
    if "piezas" in fila:
        return fila["piezas"]
    if fila.get("pieza"):
        entrada = {"pieza": fila["pieza"], "existe": fila.get("existe", False)}
        if fila.get("parcial"):
            entrada["parcial"] = True
        return [entrada]
    return []


def componer_frontmatter(datos: dict, cuerpo: str) -> str:
    """Compone un fichero `.md` con frontmatter YAML + cuerpo markdown."""
    yaml_txt = yaml.safe_dump(datos, allow_unicode=True, sort_keys=False).rstrip()
    return f"---\n{yaml_txt}\n---\n\n{cuerpo.lstrip(chr(10))}"


def separar_frontmatter(texto: str) -> tuple[dict, str]:
    """Separa el frontmatter YAML (entre '---') del cuerpo markdown."""
    if not texto.startswith("---"):
        return {}, texto
    partes = texto.split("---", 2)
    if len(partes) < 3:
        return {}, texto
    datos = yaml.safe_load(partes[1]) or {}
    if not isinstance(datos, dict):
        datos = {}
    return datos, partes[2].lstrip("\n")


class Catalogo:
    """Catalogo cargado en memoria. Llama a `cargar()` tras construir."""

    SUBDIRS = ("componentes", "bloques", "plantillas")

    def __init__(self, raiz: Path):
        self.raiz = Path(raiz)
        self._piezas: dict[str, Pieza] = {}

    def cargar(self) -> "Catalogo":
        self._piezas.clear()
        for sub in self.SUBDIRS:
            carpeta = self.raiz / sub
            if not carpeta.exists():
                continue
            for ruta in sorted(carpeta.glob("*.md")):
                datos, cuerpo = separar_frontmatter(ruta.read_text(encoding="utf-8"))
                pieza_id = datos.get("id")
                if not pieza_id:
                    continue
                self._piezas[pieza_id] = Pieza(
                    id=pieza_id,
                    nivel=str(datos.get("nivel", "")),
                    datos=datos,
                    cuerpo=cuerpo,
                    ruta=ruta,
                )
        return self

    def existe(self, pieza_id: str) -> bool:
        return pieza_id in self._piezas

    def obtener(self, pieza_id: str) -> Pieza | None:
        return self._piezas.get(pieza_id)

    def ids(self) -> set[str]:
        return set(self._piezas)

    def listar(self, nivel: str | None = None) -> list[Pieza]:
        piezas = sorted(self._piezas.values(), key=lambda p: p.id)
        if nivel is None:
            return piezas
        return [p for p in piezas if p.nivel == nivel]

    def resumen_para_prompt(self) -> str:
        """Lista compacta 'id (nivel): titulo' para inyectar en un prompt."""
        lineas = [f"- {p.id} ({p.nivel}): {p.titulo}" for p in self.listar()]
        return "\n".join(lineas)
