"""Agente `ensamblar`: a partir del mapa (pasos -> piezas), decide los parametros
del escenario y produce `escenario.md` + `rules.json`.

Reparto de responsabilidad (igual que en `mapear`): el modelo propone las
decisiones de diseno (niveles, accesibilidad, duracion, sorpresas, umbrales); el
CODIGO fija lo deterministico y lo innegociable: id, cobertura (leida del mapa),
componentes nuevos, bloques presentes y el minimo de accesibilidad obligatorio.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from forge.agentes.base import Agente, Artefacto, Contexto, Resultado
from forge.catalogo import componer_frontmatter, piezas_de, separar_frontmatter

_RUTA_PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "ensamblar.md"

_SISTEMA = (
    "Disenas parametros pedagogicos de formacion en VR. No inventas datos "
    "personales ni diagnosticos. Respondes solo con el bloque JSON pedido."
)

_NIVELES_VALIDOS = ("guiado", "autonomo", "examen")
_ACCESIBILIDAD_MINIMA = ("subtitulos", "mas_tiempo", "sin_destellos")
_UMBRALES_POR_DEFECTO = {
    "errores_hasta_pista_1": 1,
    "errores_hasta_pista_2": 2,
    "factor_tiempo_experto": 1.5,
    "reintentos_maximos": 3,
}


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
        raise ValueError("el JSON de ensamblar no es un objeto")
    return datos


class AgenteEnsamblar(Agente):
    nombre = "ensamblar"
    tarea = "Decidir niveles, accesibilidad, duracion, sorpresas y umbrales, y generar escenario.md + rules.json."

    def __init__(self, ruta_prompt: Path | None = None):
        texto = Path(ruta_prompt or _RUTA_PROMPT).read_text(encoding="utf-8")
        _, self._plantilla = separar_frontmatter(texto)

    def ejecutar(self, ctx: Contexto) -> Resultado:
        ruta_mapa = ctx.raiz / "mapa.md"
        if not ruta_mapa.exists():
            return Resultado(ok=False, mensaje="falta mapa.md; ejecuta antes 'mapear'")
        mapa, _ = separar_frontmatter(ruta_mapa.read_text(encoding="utf-8"))
        filas = mapa.get("filas", [])

        prompt = self._plantilla.format(escenario=ctx.raiz.name, mapa=json.dumps(mapa, ensure_ascii=False))
        try:
            propuesta = _extraer_objeto(ctx.modelo.generar(prompt, sistema=_SISTEMA))
        except ValueError as exc:
            return Resultado(ok=False, mensaje=str(exc))

        # --- lo que decide el codigo (deterministico / innegociable) ---
        # Los pasos pueden ser compuestos: recorremos todas las piezas de cada uno.
        componentes_nuevos = _unicos(
            pz["pieza"] for f in filas for pz in piezas_de(f) if not pz.get("existe")
        )
        bloques = _unicos(
            pz["pieza"]
            for f in filas for pz in piezas_de(f)
            if pz.get("existe") and _nivel(ctx, pz["pieza"]) == "N3"
        )

        # --- lo que propone el modelo, saneado por el codigo ---
        niveles = [n for n in propuesta.get("niveles", []) if n in _NIVELES_VALIDOS] or list(_NIVELES_VALIDOS)
        accesibilidad = _unicos(
            list(propuesta.get("accesibilidad", [])) + list(_ACCESIBILIDAD_MINIMA)
        )
        duracion = propuesta.get("duracion_objetivo_min")
        duracion = int(duracion) if isinstance(duracion, (int, float)) and duracion >= 1 else 10
        umbrales = {**_UMBRALES_POR_DEFECTO, **_sanear_umbrales(propuesta.get("umbrales", {}))}

        escenario = {
            "id": ctx.raiz.name,
            "version": "1.0.0",
            "creado_por": "virtualware",
            "bloques": bloques,
            "duracion_objetivo_min": duracion,
            "niveles": niveles,
            "accesibilidad": accesibilidad,
            "cobertura_catalogo": mapa.get("cobertura"),
            "componentes_nuevos": componentes_nuevos,
            "horas_creacion": None,
        }
        rules = {"version": "1.0.0", "umbrales": umbrales, "accesibilidad": accesibilidad}
        textos = {"escenario": ctx.raiz.name, "textos": _textos(filas, propuesta)}
        errores_textos = ctx.validador.validar_esquema("textos", textos) if ctx.validador else []
        errores_textos += ctx.validador.validar_privacidad(
            json.dumps(textos, ensure_ascii=False)
        ) if ctx.validador else []
        if errores_textos:
            return Resultado(ok=False, mensaje="textos generados no validos: " + "; ".join(errores_textos))

        return Resultado(
            ok=True,
            artefactos=[
                Artefacto(
                    tipo="escenario",
                    nombre_fichero="escenario.md",
                    contenido=componer_frontmatter(escenario, _cuerpo(escenario)),
                    datos=escenario,
                ),
                Artefacto(
                    tipo="rules",
                    nombre_fichero="rules.json",
                    contenido=json.dumps(rules, ensure_ascii=False, indent=2) + "\n",
                    datos=rules,
                ),
                Artefacto(
                    tipo="textos",
                    nombre_fichero="textos.md",
                    contenido=componer_frontmatter(textos, _cuerpo_textos(textos)),
                    datos=textos,
                ),
            ],
        )


def _textos(filas: list, propuesta: dict) -> list[dict]:
    """Preserva cobertura: textos ausentes quedan vacíos para que verificar bloquee."""
    crudos = propuesta.get("textos", [])
    textos = []
    for i, fila in enumerate(filas):
        paso = str(fila.get("paso", "")).strip()
        t = crudos[i] if i < len(crudos) and isinstance(crudos[i], dict) else {}
        instruccion = str(t.get("instruccion", "")).strip()
        crudas_pistas = t.get("pistas", [])
        pistas = [str(p).strip() for p in crudas_pistas if isinstance(p, str) and p.strip()] if isinstance(crudas_pistas, list) else []
        textos.append({"orden": i + 1, "paso": paso, "instruccion": instruccion, "pistas": pistas})
    return textos


def _cuerpo_textos(textos: dict) -> str:
    lineas = [f"# Textos · {textos['escenario']}", ""]
    for t in textos["textos"]:
        lineas.append(f"## {t['orden']}. {t['paso']}")
        lineas.append(t["instruccion"])
        for j, p in enumerate(t.get("pistas", []), 1):
            lineas.append(f"- Pista {j}: {p}")
        lineas.append("")
    return "\n".join(lineas).rstrip() + "\n"


def _unicos(it) -> list[str]:
    vistos: dict[str, None] = {}
    for x in it:
        x = str(x).strip()
        if x:
            vistos.setdefault(x, None)
    return list(vistos)


def _nivel(ctx: Contexto, pieza_id: str) -> str:
    pieza = ctx.catalogo.obtener(pieza_id)
    return pieza.nivel if pieza else ""


def _sanear_umbrales(propuestos: dict) -> dict:
    limpio: dict = {}
    for clave, valor in propuestos.items():
        if clave in _UMBRALES_POR_DEFECTO and isinstance(valor, (int, float)) and valor >= 1:
            limpio[clave] = int(valor) if clave != "factor_tiempo_experto" else float(valor)
    return limpio


def _cuerpo(escenario: dict) -> str:
    pct = round((escenario["cobertura_catalogo"] or 0) * 100)
    nuevos = ", ".join(escenario["componentes_nuevos"]) or "ninguno"
    return (
        f"# Escenario · {escenario['id']}\n\n"
        f"- Bloques: {', '.join(escenario['bloques']) or 'ninguno'}\n"
        f"- Niveles: {', '.join(escenario['niveles'])}\n"
        f"- Duracion objetivo: {escenario['duracion_objetivo_min']} min\n"
        f"- Cobertura del catalogo: {pct} %\n"
        f"- Componentes nuevos por crear: {nuevos}\n"
    )
