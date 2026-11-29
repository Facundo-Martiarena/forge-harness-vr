"""Agente `publicar` (validado -> publicado): el ultimo paso del Bucle 1.

NO usa modelo: es una exportacion determinista. Emite `course.spec.json`, el
contrato que consume Unity/VIROO. La secuencia ordenada de pasos sale del mapa
(`mapa.md`); los metadatos (version, niveles, accesibilidad, duracion) del
escenario versionado (`escenario.md`); y el puente pieza -> clase Unity / step de
VIROO, del campo `implementacion` de cada ficha.

Puerta de publicacion: solo se publica si TODAS las piezas usadas existen, estan
`estado: estable` y tienen `implementacion`. Una pieza nueva en `borrador` (sin
modelo 3D ni aprobacion de Virtualware) bloquea la publicacion, como debe ser.

El fichero se escribe junto a `rules.json`; en Unity ambos van a
`Assets/StreamingAssets/<escenario>/` para leerse en runtime sin recompilar.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from forge.agentes.base import Agente, Artefacto, Contexto, Resultado
from forge.catalogo import componer_frontmatter, piezas_de, separar_frontmatter

NOMBRE_APROBACION = "aprobacion.md"


class AgentePublicar(Agente):
    nombre = "publicar"
    tarea = "Exportar course.spec.json (contrato para Unity/VIROO) y publicar el escenario."

    def ejecutar(self, ctx: Contexto) -> Resultado:
        ruta_esc = ctx.raiz / "escenario.md"
        ruta_mapa = ctx.raiz / "mapa.md"
        if not ruta_esc.exists() or not ruta_mapa.exists():
            return Resultado(ok=False, mensaje="faltan escenario.md o mapa.md")
        escenario, _ = separar_frontmatter(ruta_esc.read_text(encoding="utf-8"))
        mapa, _ = separar_frontmatter(ruta_mapa.read_text(encoding="utf-8"))

        # Puerta de firma humana: publicar exige una aprobación explícita (quién +
        # fecha + versión) que ningún agente crea; la firma un humano con `forge aprobar`.
        aprobacion = _leer_aprobacion(ctx.raiz)
        if aprobacion is None:
            return Resultado(ok=True, avanza=False,
                             mensaje=f"falta aprobación humana ({NOMBRE_APROBACION}) para publicar")
        if aprobacion.get("version") != escenario.get("version"):
            return Resultado(ok=True, avanza=False, mensaje=(
                f"la aprobación es de la versión '{aprobacion.get('version')}', "
                f"no de la versión actual '{escenario.get('version')}'"))

        criticos = _componentes_criticos(escenario, ctx.catalogo)
        overrides = escenario.get("overrides", [])
        textos_por_orden = _leer_textos(ctx.raiz)
        if not (ctx.raiz / "textos.md").exists():
            incidencias_iniciales = ["falta textos.md generado"] if ctx.validador else []
        else:
            incidencias_iniciales = []
        pasos: list[dict] = []
        incidencias: list[str] = incidencias_iniciales
        for i, fila in enumerate(mapa.get("filas", []), 1):
            # Un paso puede tener varias piezas; cada una es un componente del paso.
            componentes: list[dict] = []
            for pz in piezas_de(fila):
                pid = str(pz.get("pieza", "")).strip()
                pieza = ctx.catalogo.obtener(pid)
                if pieza is None:
                    incidencias.append(f"paso {i}: la pieza '{pid}' no existe en el catalogo")
                    continue
                if pieza.datos.get("estado") != "estable":
                    incidencias.append(
                        f"paso {i}: la pieza '{pid}' esta en estado '{pieza.datos.get('estado')}', no publicable"
                    )
                    continue
                impl = pieza.datos.get("implementacion") or {}
                if not impl.get("unity") or not impl.get("viroo"):
                    incidencias.append(f"paso {i}: la pieza '{pid}' no tiene implementacion Unity/VIROO")
                    continue
                parametros = _params_efectivos(pieza, overrides, pid)
                componentes.append({
                    "componente": pid,
                    "critico": pid in criticos,
                    **({"parametros": parametros} if parametros else {}),
                    "implementacion": {"unity": impl["unity"], "viroo": impl["viroo"]},
                })
            paso = {
                "orden": i,
                "paso": str(fila.get("paso", "")).strip(),
                "componentes": componentes,
            }
            texto = textos_por_orden.get(i)
            if texto is None:
                if ctx.validador:
                    incidencias.append(f"paso {i}: falta el texto generado")
            else:
                paso["instruccion"] = texto.get("instruccion", "")
                if texto.get("pistas"):
                    paso["pistas"] = list(texto["pistas"])
            pasos.append(paso)

        if incidencias:
            # Produce el diagnostico pero NO publica (se queda en 'validado').
            return Resultado(ok=True, artefactos=[], avanza=False,
                             mensaje="no publicable: " + "; ".join(incidencias))

        course = {
            "id": escenario.get("id", ctx.raiz.name),
            "version": escenario.get("version", "1.0.0"),
            "duracion_objetivo_min": escenario.get("duracion_objetivo_min"),
            "niveles": escenario.get("niveles", []),
            "accesibilidad": escenario.get("accesibilidad", []),
            "reglas": "rules.json",
            "pasos": pasos,
        }
        if ctx.validador:
            errores_course = ctx.validador.validar_esquema("course", course)
            errores_course += ctx.validador.validar_privacidad(json.dumps(course, ensure_ascii=False))
            if errores_course:
                return Resultado(ok=True, avanza=False, mensaje="course no valido: " + "; ".join(errores_course))
        return Resultado(
            ok=True,
            artefactos=[Artefacto(
                tipo="course",
                nombre_fichero="course.spec.json",
                contenido=json.dumps(course, ensure_ascii=False, indent=2) + "\n",
                datos=course,
            )],
        )


def _leer_aprobacion(raiz) -> dict | None:
    """Devuelve la aprobación firmada (si existe y lleva `aprobado_por`), o None."""
    ruta = Path(raiz) / NOMBRE_APROBACION
    if not ruta.exists():
        return None
    datos, _ = separar_frontmatter(ruta.read_text(encoding="utf-8"))
    return datos if datos.get("aprobado_por") else None


def firmar_aprobacion(raiz, por: str, fecha: str | None = None) -> dict:
    """Acción HUMANA (vía `forge aprobar`): firma la publicación del escenario para
    su versión actual. No la ejecuta ningún agente; es la decisión de una persona."""
    raiz = Path(raiz)
    escenario, _ = separar_frontmatter((raiz / "escenario.md").read_text(encoding="utf-8"))
    datos = {
        "escenario": escenario.get("id"),
        "version": escenario.get("version"),
        "aprobado_por": por,
        "fecha": fecha or date.today().isoformat(),
    }
    cuerpo = f"# Aprobación de publicación\n\nFirmado por **{por}** para la versión {datos['version']}.\n"
    (raiz / NOMBRE_APROBACION).write_text(componer_frontmatter(datos, cuerpo), encoding="utf-8")
    return datos


def _componentes_criticos(escenario: dict, catalogo) -> set[str]:
    """Componentes que aparecen como paso critico en algun bloque del escenario."""
    criticos: set[str] = set()
    for bloque_id in escenario.get("bloques", []):
        pieza = catalogo.obtener(bloque_id)
        if pieza is None:
            continue
        for paso in pieza.datos.get("pasos", []):
            if paso.get("critico") and paso.get("componente"):
                criticos.add(paso["componente"])
    return criticos


def _params_efectivos(pieza, overrides: list, pid: str) -> list[dict]:
    """Parametros que recibe Unity: los por_defecto de la ficha, pisados por los
    overrides del escenario (el override gana)."""
    valores: dict = {}
    for p in pieza.datos.get("parametros", []):
        nombre = p.get("nombre")
        if nombre and "por_defecto" in p:
            valores[nombre] = p["por_defecto"]
    for o in overrides:
        if o.get("componente") == pid and o.get("parametro"):
            valores[o["parametro"]] = o.get("valor")
    return [{"nombre": n, "valor": v} for n, v in valores.items()]


def _leer_textos(raiz) -> dict[int, dict]:
    """Textos por paso (orden -> {instruccion, pistas}) si ya se redactaron."""
    ruta = raiz / "textos.md"
    if not ruta.exists():
        return {}
    datos, _ = separar_frontmatter(ruta.read_text(encoding="utf-8"))
    return {t.get("orden"): t for t in datos.get("textos", []) if isinstance(t, dict)}
