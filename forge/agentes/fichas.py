"""Agente `fichas`: redacta el borrador de la ficha de cada pieza NUEVA detectada
en el mapa, y la escribe en `catalogo/componentes/<id>.md`.

Es el paso 4 del Bucle 1 (CONTEXTO §4.1): "construir lo que falta". El modelo 3D
y la aprobacion son trabajo humano de Virtualware; la IA solo redacta el texto.
Por eso cada ficha nace con `estado: borrador`.

Reparto habitual: el modelo propone los campos descriptivos (titulo, que hace,
parametros, accesibilidad); el CODIGO fija lo estructural e innegociable: id
(el que venia del mapa), version y estado.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from forge.agentes.base import Agente, Artefacto, Contexto, Resultado
from forge.catalogo import componer_frontmatter, piezas_de, separar_frontmatter

_RUTA_PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "fichas.md"

_SISTEMA = (
    "Redactas el borrador de la ficha de una pieza reutilizable. No inventas "
    "datos personales ni diagnosticos. Respondes solo con el bloque JSON pedido."
)

_NIVELES_VALIDOS = ("N1", "N2")


def _extraer_objeto(texto: str) -> dict:
    cercado = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", texto, re.DOTALL)
    bruto = cercado.group(1) if cercado else None
    if bruto is None:
        inicio, fin = texto.find("{"), texto.rfind("}")
        if inicio == -1 or fin == -1 or fin < inicio:
            raise ValueError("la respuesta del modelo no contiene un objeto JSON")
        bruto = texto[inicio : fin + 1]
    datos = json.loads(bruto)
    if not isinstance(datos, dict):
        raise ValueError("el JSON de fichas no es un objeto")
    return datos


class AgenteFichas(Agente):
    nombre = "fichas"
    tarea = "Redactar el borrador de la ficha de cada pieza nueva en catalogo/componentes/."

    def __init__(self, ruta_prompt: Path | None = None):
        texto = Path(ruta_prompt or _RUTA_PROMPT).read_text(encoding="utf-8")
        _, self._plantilla = separar_frontmatter(texto)

    def ejecutar(self, ctx: Contexto) -> Resultado:
        ruta_mapa = ctx.raiz / "mapa.md"
        if not ruta_mapa.exists():
            return Resultado(ok=False, mensaje="falta mapa.md; ejecuta antes 'mapear'")
        mapa, _ = separar_frontmatter(ruta_mapa.read_text(encoding="utf-8"))

        nuevas = _piezas_nuevas(mapa.get("filas", []))
        artefactos: list[Artefacto] = []
        for pieza_id, paso in nuevas.items():
            # No pisamos una ficha ya existente en el catalogo.
            if ctx.catalogo.existe(pieza_id):
                continue
            prompt = self._plantilla.format(pieza_id=pieza_id, paso=paso)
            try:
                propuesta = _extraer_objeto(ctx.modelo.generar(prompt, sistema=_SISTEMA))
            except ValueError as exc:
                return Resultado(ok=False, mensaje=f"{pieza_id}: {exc}")
            artefactos.append(preparar_ficha(pieza_id, propuesta))

        return Resultado(ok=True, artefactos=artefactos)


def _piezas_nuevas(filas: list) -> dict[str, str]:
    """id de pieza nueva -> primer paso donde aparece (sin duplicados).
    Recorre todas las piezas de cada paso (los pasos pueden ser compuestos)."""
    nuevas: dict[str, str] = {}
    for fila in filas:
        for pz in piezas_de(fila):
            if not pz.get("existe"):
                pieza = str(pz.get("pieza", "")).strip()
                if pieza and pieza not in nuevas:
                    nuevas[pieza] = str(fila.get("paso", "")).strip()
    return nuevas


def preparar_ficha(pieza_id: str, propuesta: dict) -> Artefacto:
    nivel = propuesta.get("nivel") if propuesta.get("nivel") in _NIVELES_VALIDOS else "N1"
    parametros = [
        {"nombre": str(p.get("nombre", "")).strip(),
         "editable_por": p.get("editable_por") if p.get("editable_por") in ("formador", "virtualware") else "formador"}
        for p in propuesta.get("parametros", [])
        if str(p.get("nombre", "")).strip()
    ]
    frontmatter = {
        "id": pieza_id,
        "nivel": nivel,
        "version": "1.0.0",
        "estado": "borrador",  # pendiente de modelo 3D y revision humana
        "parametros": parametros,
        "accesibilidad": list(propuesta.get("accesibilidad", [])),
        "datos_que_registra": list(propuesta.get("datos_que_registra", [])),
    }
    titulo = str(propuesta.get("titulo") or pieza_id).strip()
    cuerpo = f"# {titulo}\n\n{str(propuesta.get('que_hace', '')).strip()}\n"
    if propuesta.get("cuando_usar"):
        cuerpo += f"\nCuando usarla: {str(propuesta['cuando_usar']).strip()}\n"
    return Artefacto(
        tipo="componente",
        nombre_fichero=f"componentes/{pieza_id}.md",
        contenido=componer_frontmatter(frontmatter, cuerpo),
        datos=frontmatter,
        destino="catalogo",
    )
