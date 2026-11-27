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

from forge.agentes.base import Agente, Artefacto, Contexto, Resultado
from forge.catalogo import piezas_de, separar_frontmatter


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

        criticos = _componentes_criticos(escenario, ctx.catalogo)
        pasos: list[dict] = []
        incidencias: list[str] = []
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
                parametros = [{"nombre": o["parametro"], "valor": o["valor"]}
                              for o in escenario.get("overrides", []) if o["componente"] == pid]
                componentes.append({
                    "componente": pid,
                    "critico": pid in criticos,
                    **({"parametros": parametros} if parametros else {}),
                    "implementacion": {"unity": impl["unity"], "viroo": impl["viroo"]},
                })
            pasos.append({
                "orden": i,
                "paso": str(fila.get("paso", "")).strip(),
                "componentes": componentes,
            })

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
        return Resultado(
            ok=True,
            artefactos=[Artefacto(
                tipo="course",
                nombre_fichero="course.spec.json",
                contenido=json.dumps(course, ensure_ascii=False, indent=2) + "\n",
                datos=course,
            )],
        )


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
