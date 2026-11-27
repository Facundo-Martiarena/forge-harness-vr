"""Agente `verificar`: la parte automatica del paso 6 del Bucle 1 (CONTEXTO §4.1).

NO llama al modelo: la verificacion es determinista. Corre el validador sobre el
escenario ensamblado (`escenario.md` + `rules.json`), comprueba los bloques
referenciados y sus pasos criticos, y emite `revision.md`. Solo avanza a `validado`
si no hay incidencias; si las hay, escribe igual el informe pero bloquea el avance
(la aprobacion y publicacion siguen siendo decision humana de Virtualware).
"""

from __future__ import annotations

import json

from forge.agentes.base import Agente, Artefacto, Contexto, Resultado
from forge.catalogo import separar_frontmatter


class AgenteVerificar(Agente):
    nombre = "verificar"
    tarea = "Verificar el escenario ensamblado (esquema, privacidad, pasos criticos) y emitir revision.md."

    def ejecutar(self, ctx: Contexto) -> Resultado:
        if ctx.validador is None:
            return Resultado(ok=False, mensaje="verificar necesita un validador en el contexto")

        ruta_esc = ctx.raiz / "escenario.md"
        ruta_rules = ctx.raiz / "rules.json"
        if not ruta_esc.exists() or not ruta_rules.exists():
            return Resultado(ok=False, mensaje="faltan escenario.md o rules.json; ejecuta antes 'ensamblar'")

        texto_esc = ruta_esc.read_text(encoding="utf-8")
        texto_rules = ruta_rules.read_text(encoding="utf-8")
        escenario, _ = separar_frontmatter(texto_esc)
        try:
            rules = json.loads(texto_rules)
        except json.JSONDecodeError as exc:
            return Resultado(ok=False, mensaje=f"rules.json no es JSON valido: {exc}")

        # El orden de los pasos vive en el mapa; se usa para las precondiciones.
        mapa_filas: list = []
        ruta_mapa = ctx.raiz / "mapa.md"
        if ruta_mapa.exists():
            mapa, _ = separar_frontmatter(ruta_mapa.read_text(encoding="utf-8"))
            mapa_filas = mapa.get("filas", [])

        # Textos de instruccion/pistas por paso (si ya se redactaron).
        textos_filas: list = []
        ruta_textos = ctx.raiz / "textos.md"
        textos = {}
        if ruta_textos.exists():
            textos, _ = separar_frontmatter(ruta_textos.read_text(encoding="utf-8"))
            textos_filas = textos.get("textos", [])
        elif not ruta_mapa.exists():
            # Compatibilidad con escenarios históricos sin mapa: el texto sigue siendo obligatorio.
            textos_filas = []

        v = ctx.validador
        comprobaciones = [
            ("escenario.md cumple el esquema", v.validar_esquema("escenario", escenario)),
            ("rules.json cumple el esquema", v.validar_esquema("rules", rules)),
            ("sin datos personales ni informacion clinica", v.validar_privacidad(texto_esc) + v.validar_privacidad(texto_rules) + v.validar_privacidad(ruta_textos.read_text(encoding="utf-8") if ruta_textos.exists() else "")),
            ("textos cumplen el esquema", v.validar_esquema("textos", textos) if ruta_textos.exists() else ["falta textos.md"]),
            ("bloques y pasos criticos integros", v.validar_pasos_criticos(escenario, ctx.catalogo)),
            ("condiciones de seguridad respetadas", v.validar_condiciones_seguridad(escenario, mapa_filas)),
            ("textos de instruccion completos", v.validar_textos(textos_filas, mapa_filas) if mapa_filas else []),
        ]
        incidencias = [e for _, errores in comprobaciones for e in errores]
        aprobado = not incidencias

        revision = Artefacto(
            tipo="revision",
            nombre_fichero="revision.md",
            contenido=_render_revision(escenario.get("id", ctx.raiz.name), comprobaciones, aprobado),
            datos={},  # sin esquema: solo se le aplica la comprobacion de privacidad
        )
        return Resultado(
            ok=True,
            artefactos=[revision],
            avanza=aprobado,
            mensaje="" if aprobado else "revision rechazada: " + "; ".join(incidencias),
        )


def _render_revision(escenario_id: str, comprobaciones: list, aprobado: bool) -> str:
    lineas = [
        f"# Revision · {escenario_id}",
        "",
        f"Resultado: **{'APROBADO' if aprobado else 'RECHAZADO'}**",
        "",
        "## Comprobaciones",
    ]
    incidencias: list[str] = []
    for titulo, errores in comprobaciones:
        marca = "OK" if not errores else "FALLO"
        lineas.append(f"- [{marca}] {titulo}")
        incidencias += errores
    lineas += ["", "## Incidencias"]
    if incidencias:
        lineas += [f"- {e}" for e in incidencias]
    else:
        lineas.append("- (ninguna)")
    return "\n".join(lineas) + "\n"
