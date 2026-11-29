"""Agente `entender` (inicial -> borrador): el paso 1 del Bucle 1 (CONTEXTO §4.1).

Toma el procedimiento real crudo (`procedimiento.md`) y produce dos artefactos:
`brief.md` (resumen) y `pasos.md` (la descomposicion en pasos que luego consume
`mapear`). El modelo resume y descompone; el codigo numera y da forma a los
ficheros. No decide nada mas: la descomposicion es una propuesta.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from forge.agentes.base import Agente, Artefacto, Contexto, Resultado
from forge.catalogo import separar_frontmatter
from forge.seguridad import CONTRATO_DATOS, envolver_datos_no_confiables

_RUTA_PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "entender.md"

_SISTEMA = (
    "Resumes un procedimiento y lo descompones en pasos. No inventas pasos ni "
    "datos personales ni diagnosticos. Respondes solo con el bloque JSON pedido. "
    + CONTRATO_DATOS
)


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
        raise ValueError("el JSON de entender no es un objeto")
    return datos


class AgenteEntender(Agente):
    nombre = "entender"
    tarea = "Resumir el procedimiento crudo y descomponerlo en pasos.md + brief.md."

    def __init__(self, ruta_prompt: Path | None = None):
        texto = Path(ruta_prompt or _RUTA_PROMPT).read_text(encoding="utf-8")
        _, self._plantilla = separar_frontmatter(texto)

    def ejecutar(self, ctx: Contexto) -> Resultado:
        ruta_proc = ctx.raiz / "procedimiento.md"
        if not ruta_proc.exists():
            return Resultado(ok=False, mensaje="falta procedimiento.md; no hay nada que entender")
        procedimiento = ruta_proc.read_text(encoding="utf-8")

        # El procedimiento es contenido de terceros: va envuelto como datos no confiables.
        prompt = self._plantilla.format(
            procedimiento=envolver_datos_no_confiables(procedimiento, "procedimiento")
        )
        try:
            propuesta = _extraer_objeto(ctx.modelo.generar(prompt, sistema=_SISTEMA))
        except ValueError as exc:
            return Resultado(ok=False, mensaje=str(exc))

        pasos = [str(p).strip() for p in propuesta.get("pasos", []) if str(p).strip()]
        if not pasos:
            return Resultado(ok=False, mensaje="el procedimiento no produjo ningun paso")
        brief = str(propuesta.get("brief", "")).strip()

        return Resultado(
            ok=True,
            artefactos=[
                Artefacto(tipo="brief", nombre_fichero="brief.md",
                          contenido=f"# Brief · {ctx.raiz.name}\n\n{brief}\n"),
                Artefacto(tipo="pasos", nombre_fichero="pasos.md",
                          contenido=_render_pasos(ctx.raiz.name, pasos)),
            ],
        )


def _render_pasos(escenario: str, pasos: list[str]) -> str:
    lineas = [f"# Pasos · {escenario}", ""]
    for i, paso in enumerate(pasos, 1):
        lineas.append(f"{i}. {paso}")
    return "\n".join(lineas) + "\n"
