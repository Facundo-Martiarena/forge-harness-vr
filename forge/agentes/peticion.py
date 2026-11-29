"""Agente `peticion` (chat del formador, Bucle 2): interpreta el pedido en lenguaje
natural y lo convierte en una `peticion.md` estructurada y CLASIFICADA.

No toca el escenario. El modelo propone los cambios; el CODIGO clasifica cada uno
con `editable_por` (de las fichas) y decide la ruta:
- `auto`: parametro `editable_por: formador` (se podra auto-aplicar como version).
- `vw`: `editable_por: virtualware`, componente nuevo, paso critico o desconocido
  (se escala como peticion a Virtualware, que decide).

La ruta global de la peticion es `vw` si algun cambio es `vw`; si no, `auto`.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from forge.agentes.base import Agente, Artefacto, Contexto, Resultado
from forge.catalogo import componer_frontmatter, separar_frontmatter
from forge.seguridad import CONTRATO_DATOS, envolver_datos_no_confiables

_RUTA_PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "peticion.md"

_SISTEMA = (
    "Conviertes el pedido del formador en cambios estructurados. No decides si se "
    "aplican. No inventas datos personales ni diagnosticos. Solo el bloque JSON. "
    + CONTRATO_DATOS
)

# Campos del escenario que el formador puede ajustar (CONTEXTO §4.1 Bucle 2).
_CAMPOS_FORMADOR_ESCENARIO = {
    "duracion_objetivo_min",
    "accesibilidad",
    "niveles",
    "textos",
    "instrucciones",
    "pistas",
    "idioma",
    "vocabulario",
    "dificultad",
}


def _extraer_lista(texto: str) -> list:
    cercado = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", texto, re.DOTALL)
    bruto = cercado.group(1) if cercado else None
    if bruto is None:
        inicio, fin = texto.find("["), texto.rfind("]")
        if inicio == -1 or fin == -1 or fin < inicio:
            raise ValueError("la respuesta del modelo no contiene una lista JSON")
        bruto = texto[inicio : fin + 1]
    datos = json.loads(bruto)
    if not isinstance(datos, list):
        raise ValueError("el JSON de peticion no es una lista")
    return datos


def clasificar(objetivo: str, catalogo, validador) -> tuple[str, str | None]:
    """Devuelve (ruta, editable_por) para un objetivo. Conservador: lo desconocido
    se escala a Virtualware."""
    o = (objetivo or "").strip()
    if o.startswith("componente."):
        partes = o.split(".")
        comp = partes[1] if len(partes) > 1 else ""
        param = partes[2] if len(partes) > 2 else ""
        ep = validador.editable_por_de(catalogo, comp, param)
        return ("auto" if ep == "formador" else "vw"), ep
    if o.startswith("escenario."):
        campo = o.split(".", 1)[1]
        if campo in _CAMPOS_FORMADOR_ESCENARIO:
            return "auto", "formador"
        return "vw", None
    # nuevo_componente, pasos criticos o cualquier otro objetivo -> Virtualware.
    return "vw", None


class AgentePeticion(Agente):
    nombre = "peticion"
    tarea = "Interpretar el pedido del formador y redactar una peticion clasificada."

    def __init__(self, texto_formador: str, ruta_prompt: Path | None = None, ts: str | None = None):
        self._texto = texto_formador
        self._ts = ts or datetime.now().strftime("%Y%m%d-%H%M%S")
        texto = Path(ruta_prompt or _RUTA_PROMPT).read_text(encoding="utf-8")
        _, self._plantilla = separar_frontmatter(texto)

    def ejecutar(self, ctx: Contexto) -> Resultado:
        if ctx.validador is None:
            return Resultado(ok=False, mensaje="peticion necesita un validador en el contexto")
        ruta_esc = ctx.raiz / "escenario.md"
        if not ruta_esc.exists():
            return Resultado(ok=False, mensaje="falta escenario.md; no hay escenario que ajustar")
        escenario, _ = separar_frontmatter(ruta_esc.read_text(encoding="utf-8"))

        # El pedido del formador es texto libre de terceros: va envuelto como datos.
        prompt = self._plantilla.format(
            escenario=json.dumps(escenario, ensure_ascii=False),
            parametros=ctx.catalogo.resumen_para_prompt(),
            pedido=envolver_datos_no_confiables(self._texto, "pedido_del_formador"),
        )
        try:
            propuestas = _extraer_lista(ctx.modelo.generar(prompt, sistema=_SISTEMA))
        except ValueError as exc:
            return Resultado(ok=False, mensaje=str(exc))
        if not propuestas:
            return Resultado(ok=False, mensaje="el pedido no produjo ningun cambio")

        cambios = []
        for prop in propuestas:
            objetivo = str(prop.get("objetivo", "")).strip()
            ruta, editable_por = clasificar(objetivo, ctx.catalogo, ctx.validador)
            cambio = {
                "objetivo": objetivo,
                "antes": _antes(objetivo, escenario),
                "despues": prop.get("despues"),
                "editable_por": editable_por,
                "ruta": ruta,
                "motivo": str(prop.get("motivo", "")).strip(),
            }
            if prop.get("id_sugerido"):
                cambio["id_sugerido"] = str(prop["id_sugerido"]).strip()
            cambios.append(cambio)

        ruta_global = "vw" if any(c["ruta"] == "vw" for c in cambios) else "auto"
        peticion = {
            "id": f"{escenario.get('id', ctx.raiz.name)}-{self._ts}",
            "escenario": escenario.get("id", ctx.raiz.name),
            "version_base": escenario.get("version"),
            "solicitante": "formador",
            "fecha": self._ts[:8],
            "estado": "redactada",
            "ruta": ruta_global,
            "texto_original": self._texto,
            "cambios": cambios,
        }
        return Resultado(
            ok=True,
            artefactos=[
                Artefacto(
                    tipo="peticion",
                    nombre_fichero=f"peticiones/{peticion['id']}.md",
                    contenido=componer_frontmatter(peticion, _cuerpo(peticion)),
                    datos=peticion,
                )
            ],
        )


def _antes(objetivo: str, escenario: dict):
    if objetivo.startswith("escenario."):
        return escenario.get(objetivo.split(".", 1)[1])
    for ajuste in escenario.get("overrides", []):
        if objetivo == f"componente.{ajuste['componente']}.{ajuste['parametro']}":
            return ajuste["valor"]
    return None


def _cuerpo(peticion: dict) -> str:
    etiqueta = "a Virtualware" if peticion["ruta"] == "vw" else "auto-aplicable"
    lineas = [
        f"# Peticion · {peticion['escenario']} ({etiqueta})",
        "",
        f"> {peticion['texto_original']}",
        "",
        "| Objetivo | Antes | Despues | Editable por | Ruta |",
        "|---|---|---|---|---|",
    ]
    for c in peticion["cambios"]:
        lineas.append(
            f"| `{c['objetivo']}` | {c['antes']} | {c['despues']} | {c['editable_por'] or '-'} | {c['ruta']} |"
        )
    return "\n".join(lineas) + "\n"
