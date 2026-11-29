"""Agente `mapear`: asocia cada paso del procedimiento a una pieza del catalogo
y calcula la cobertura.

El modelo solo propone que pieza encaja en cada paso. El agente (codigo) decide
si la pieza EXISTE comparando con el catalogo real, y calcula la cobertura. Asi
el numero no depende de que el modelo diga la verdad.
"""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

from forge.agentes.base import Agente, Artefacto, Contexto, Resultado
from forge.catalogo import componer_frontmatter, piezas_de, separar_frontmatter

_RUTA_PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "mapear.md"

_SISTEMA = (
    "Mapeas pasos a piezas reutilizables. No inventas datos personales ni "
    "diagnosticos. Respondes solo con el bloque JSON pedido."
)


def _extraer_json(texto: str) -> list:
    """Saca la lista JSON de la respuesta del modelo (tolerante a ```json ... ```)."""
    cercado = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", texto, re.DOTALL)
    bruto = cercado.group(1) if cercado else None
    if bruto is None:
        inicio, fin = texto.find("["), texto.rfind("]")
        if inicio == -1 or fin == -1 or fin < inicio:
            raise ValueError("la respuesta del modelo no contiene una lista JSON")
        bruto = texto[inicio : fin + 1]
    datos = json.loads(bruto)
    if not isinstance(datos, list):
        raise ValueError("el JSON de mapear no es una lista")
    return datos


class AgenteMapear(Agente):
    nombre = "mapear"
    tarea = "Asociar cada paso del procedimiento a una pieza del catalogo y calcular la cobertura."

    def __init__(self, ruta_prompt: Path | None = None):
        texto = Path(ruta_prompt or _RUTA_PROMPT).read_text(encoding="utf-8")
        _, self._plantilla = separar_frontmatter(texto)

    def ejecutar(self, ctx: Contexto) -> Resultado:
        ruta_pasos = ctx.raiz / "pasos.md"
        if not ruta_pasos.exists():
            return Resultado(ok=False, mensaje="falta pasos.md en el escenario")
        pasos = ruta_pasos.read_text(encoding="utf-8")

        try:
            notas = ctx.consultar_antecedentes(pasos) if ctx.consultar_antecedentes else []
        except (sqlite3.Error, OSError, UnicodeError):
            return Resultado(ok=False, mensaje="No se pudo consultar la memoria. Revisa las notas, el índice SQLite y sus permisos.")
        prompt = self._plantilla.format(
            antecedentes=json.dumps(notas, ensure_ascii=False),
            catalogo=ctx.catalogo.resumen_para_prompt(),
            pasos=pasos,
        )
        if ctx.validador and ctx.validador.validar_privacidad(pasos + "\n" + "\n".join(notas) + "\n" + ctx.catalogo.resumen_para_prompt()):
            return Resultado(ok=False, mensaje="El contexto de mapeo no supera la validación de privacidad.")
        respuesta = ctx.modelo.generar(prompt, sistema=_SISTEMA)

        try:
            propuestas = _extraer_json(respuesta)
        except ValueError as exc:
            return Resultado(ok=False, mensaje=str(exc))

        filas = []
        for prop in propuestas:
            # Un paso puede mapear a VARIAS piezas (compuesto). Aceptamos la lista
            # `piezas` o la forma antigua de una sola `pieza`.
            crudas = prop.get("piezas")
            if crudas is None and prop.get("pieza"):
                crudas = [{"pieza": prop.get("pieza"), "parcial": prop.get("parcial")}]
            piezas = []
            for pz in crudas or []:
                pid = str(pz.get("pieza", "")).strip()
                existe = ctx.catalogo.existe(pid)  # la verdad la pone el codigo
                entrada = {"pieza": pid, "existe": existe}
                # 'parcial' solo aplica si la pieza existe: sirve pero le falta un
                # parametro o variante nueva. Cuenta como media.
                if existe and pz.get("parcial"):
                    entrada["parcial"] = True
                piezas.append(entrada)
            fila = {"paso": str(prop.get("paso", "")).strip(), "piezas": piezas}
            if prop.get("nota"):
                fila["nota"] = str(prop["nota"]).strip()
            filas.append(fila)

        total = len(filas)
        cobertura = round(sum(_cobertura_paso(f) for f in filas) / total, 4) if total else 0.0

        datos = {
            "escenario": ctx.raiz.name,
            "total": total,
            "cobertura": cobertura,
            "filas": filas,
        }
        return Resultado(
            ok=True,
            artefactos=[
                Artefacto(
                    tipo="mapa",
                    nombre_fichero="mapa.md",
                    contenido=componer_frontmatter(datos, _render_tabla(datos)),
                    datos=datos,
                )
            ],
            resumen_memoria=_resumen_memoria(cobertura, filas),
        )


def _resumen_memoria(cobertura: float, filas: list[dict]) -> str:
    """Nota de dominio para la memoria: cobertura y los mapeos al catalogo existente.
    La arma el propio agente (antes la cableaba el orquestador por nombre)."""
    resumen = f"cobertura del catalogo: {cobertura}"
    pares = [f"{f['paso']}: {pz['pieza']}"
             for f in filas for pz in piezas_de(f) if pz.get("existe")]
    if pares:
        resumen += "; mapeos del catálogo: " + "; ".join(pares)
    return resumen


def _score_pieza(pz: dict) -> float:
    if not pz.get("existe"):
        return 0.0
    return 0.5 if pz.get("parcial") else 1.0


def _cobertura_paso(fila: dict) -> float:
    """Cobertura de un paso = promedio de la cobertura de sus piezas."""
    piezas = piezas_de(fila)
    return sum(_score_pieza(p) for p in piezas) / len(piezas) if piezas else 0.0


def _marca(pz: dict) -> str:
    return "PARCIAL" if pz.get("parcial") else ("si" if pz.get("existe") else "NUEVA")


def _render_tabla(datos: dict) -> str:
    filas = datos["filas"]
    completos = sum(1 for f in filas if _cobertura_paso(f) == 1.0)
    parciales = sum(1 for f in filas if 0 < _cobertura_paso(f) < 1.0)
    pct = round(datos["cobertura"] * 100)
    linea_cob = f"Cobertura del catalogo: **{completos}/{datos['total']} ({pct} %)**"
    if parciales:
        linea_cob += f" — {parciales} paso(s) parcial(es)"
    lineas = [
        f"# Mapa de piezas · {datos['escenario']}",
        "",
        linea_cob,
        "",
        "| # | Paso | Piezas | Cobertura | Nota |",
        "|---|---|---|---|---|",
    ]
    for i, f in enumerate(filas, 1):
        celdas = ", ".join(f"`{p['pieza']}` ({_marca(p)})" for p in piezas_de(f)) or "—"
        cob = _cobertura_paso(f)
        estado = "completo" if cob == 1.0 else ("NUEVA" if cob == 0 else "parcial")
        lineas.append(f"| {i} | {f['paso']} | {celdas} | {estado} | {f.get('nota', '')} |")
    return "\n".join(lineas) + "\n"
