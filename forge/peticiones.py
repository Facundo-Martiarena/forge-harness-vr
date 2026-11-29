"""Tramitacion de peticiones del formador (Bucle 2).

La peticion no es un paso de la maquina de estados lineal del escenario, asi que
tiene su propio driver en vez de pasar por el orquestador. Aun asi mantiene la
misma puerta: el validador revisa la peticion (esquema + privacidad) antes de
escribirla. No muta el escenario: solo deja la peticion clasificada en disco.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from forge.agentes.base import Contexto
from forge.agentes.ensamblar import _cuerpo as _cuerpo_escenario
from forge.agentes.fichas import preparar_ficha
from forge.agentes.peticion import AgentePeticion, clasificar
from forge.catalogo import Catalogo, componer_frontmatter, separar_frontmatter
from forge.flujo import cargar_flujo
from forge.modelo import Modelo
from forge.validador import Validador

# Campos del escenario que el driver sabe aplicar hoy (T8). Los overrides de
# parametros de componente y la creacion de piezas nuevas llegan en T9.
_CAMPOS_ESCENARIO_APLICABLES = {"duracion_objetivo_min", "niveles", "accesibilidad"}

# La maquina de estados de la peticion es dato (event-driven). Cada transicion
# consulta este flujo; un evento ilegal desde el estado actual se rechaza.
_FLUJO = cargar_flujo(Path(__file__).resolve().parent.parent / "flujos" / "peticiones.json")


class TransicionInvalida(Exception):
    """Se pidio un evento no permitido desde el estado actual de la peticion."""


@dataclass
class ResultadoPeticion:
    ok: bool
    ruta_global: str = ""           # 'auto' o 'vw'
    ruta_fichero: Path | None = None
    errores: list[str] = field(default_factory=list)
    datos: dict = field(default_factory=dict)


def tramitar_peticion(
    raiz_escenario: Path,
    modelo: Modelo,
    catalogo: Catalogo,
    validador: Validador,
    texto_formador: str,
    ts: str | None = None,
) -> ResultadoPeticion:
    ctx = Contexto(raiz=Path(raiz_escenario), modelo=modelo, catalogo=catalogo, validador=validador)
    res = AgentePeticion(texto_formador, ts=ts).ejecutar(ctx)
    if not res.ok:
        return ResultadoPeticion(ok=False, errores=[res.mensaje])

    errores: list[str] = []
    for art in res.artefactos:
        errores += validador.validar(art.tipo, datos=art.datos or None, texto=art.contenido or None)
    if errores:
        return ResultadoPeticion(ok=False, errores=errores)

    art = res.artefactos[0]
    ruta = Path(raiz_escenario) / art.nombre_fichero
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(art.contenido, encoding="utf-8")
    return ResultadoPeticion(
        ok=True, ruta_global=art.datos["ruta"], ruta_fichero=ruta, datos=art.datos
    )


# --- lectura y gate de Virtualware -------------------------------------------
# Las decisiones (aprobar/rechazar/consultar) son HUMANAS; el harness solo ofrece
# la operacion que registra la decision en la peticion.

def cargar_peticion(ruta_peticion: Path) -> dict:
    datos, _ = separar_frontmatter(Path(ruta_peticion).read_text(encoding="utf-8"))
    return datos


def _actualizar(ruta_peticion: Path, nuevo_estado: str, **extra) -> dict:
    ruta = Path(ruta_peticion)
    datos, cuerpo = separar_frontmatter(ruta.read_text(encoding="utf-8"))
    datos["estado"] = nuevo_estado
    datos.update(extra)
    ruta.write_text(componer_frontmatter(datos, cuerpo), encoding="utf-8")
    return datos


def _transicion(ruta_peticion: Path, evento: str, **extra) -> dict:
    """Aplica una transicion por evento consultando el flujo (dato). Si el evento
    no es legal desde el estado actual, no escribe nada y lanza TransicionInvalida."""
    estado = cargar_peticion(ruta_peticion).get("estado")
    destino = _FLUJO.por_evento(estado, evento)
    if destino is None:
        raise TransicionInvalida(f"evento '{evento}' no permitido desde '{estado}'")
    return _actualizar(ruta_peticion, destino, **extra)


def aprobar(ruta_peticion: Path) -> dict:
    return _transicion(ruta_peticion, "aprobar")


def rechazar(ruta_peticion: Path, motivo: str = "") -> dict:
    return _transicion(ruta_peticion, "rechazar", motivo_rechazo=motivo)


def solicitar_info(ruta_peticion: Path, pregunta: str) -> dict:
    """VW tiene dudas: pregunta al formador (bucle de aclaracion)."""
    return _transicion(ruta_peticion, "solicitar_info", pregunta_vw=pregunta)


def responder_formador(ruta_peticion: Path, respuesta: str) -> dict:
    """El formador responde la duda; vuelve a la cola de revision de VW."""
    return _transicion(ruta_peticion, "responder", respuesta_formador=respuesta)


# --- aplicar -----------------------------------------------------------------

@dataclass
class ResultadoAplicar:
    ok: bool
    version_nueva: str = ""
    fichas_nuevas: list[str] = field(default_factory=list)
    errores: list[str] = field(default_factory=list)


def _bump_minor(version: str) -> str:
    try:
        mayor, menor, _parche = (version or "1.0.0").split(".")
        return f"{int(mayor)}.{int(menor) + 1}.0"
    except (ValueError, AttributeError):
        return "1.1.0"


def _slug(texto: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", (texto or "").lower()).strip("-")
    return base or "pieza-nueva"


def _soportado(objetivo: str) -> bool:
    if objetivo.startswith("escenario."):
        return objetivo.split(".", 1)[1] in _CAMPOS_ESCENARIO_APLICABLES
    return objetivo.startswith("componente.") or objetivo == "nuevo_componente"


def _upsert_override(overrides: list[dict], componente: str, parametro: str, valor) -> None:
    for o in overrides:
        if o.get("componente") == componente and o.get("parametro") == parametro:
            o["valor"] = valor
            return
    overrides.append({"componente": componente, "parametro": parametro, "valor": valor})


def aplicar_peticion(
    raiz_escenario: Path,
    catalogo: Catalogo,
    validador: Validador,
    ruta_peticion: Path,
    fecha: str | None = None,
) -> ResultadoAplicar:
    """Aplica una peticion de cambios de nivel escenario: bump de version,
    `ajustes.md`, re-verificacion (todo-o-nada) y marca la peticion `aplicada`.

    Gate de VW en codigo: una peticion `ruta: vw` no se aplica si no esta aprobada.
    """
    raiz = Path(raiz_escenario)
    peticion = cargar_peticion(ruta_peticion)
    errores = validador.validar("peticion", datos=peticion, texto=Path(ruta_peticion).read_text(encoding="utf-8"))
    if errores:
        return ResultadoAplicar(False, errores=errores)
    estado, ruta_global = peticion.get("estado"), peticion.get("ruta")

    if estado == "aplicada":
        return ResultadoAplicar(False, errores=["la peticion ya fue aplicada"])
    requiere_vw = any(clasificar(c["objetivo"], catalogo, validador)[0] == "vw" for c in peticion["cambios"])
    if (ruta_global == "vw" or requiere_vw) and estado != "aprobada":
        return ResultadoAplicar(False, errores=[f"peticion a Virtualware sin aprobar (estado: {estado})"])

    cambios = peticion.get("cambios", [])
    no_soportados = [c["objetivo"] for c in cambios if not _soportado(c["objetivo"])]
    if no_soportados:
        return ResultadoAplicar(False, errores=[f"objetivos no soportados: {no_soportados}"])

    ruta_esc, ruta_rules = raiz / "escenario.md", raiz / "rules.json"
    if not ruta_esc.exists() or not ruta_rules.exists():
        return ResultadoAplicar(False, errores=["faltan escenario.md o rules.json"])
    escenario, _ = separar_frontmatter(ruta_esc.read_text(encoding="utf-8"))
    rules = json.loads(ruta_rules.read_text(encoding="utf-8"))

    if peticion["escenario"] != escenario["id"] or peticion.get("version_base") != escenario.get("version"):
        return ResultadoAplicar(False, errores=["escenario o version base no coincide"])
    if _FLUJO.por_evento(estado, "aplicar") is None:
        return ResultadoAplicar(False, errores=["estado no aplicable"])
    nuevo = dict(escenario)
    overrides = [dict(o) for o in escenario.get("overrides", [])]
    toca_escenario = False
    borradores = {}
    for c in cambios:
        obj = c["objetivo"]
        if obj.startswith("escenario."):
            nuevo[obj.split(".", 1)[1]] = c["despues"]
            toca_escenario = True
        elif obj.startswith("componente."):
            partes = obj.split(".")
            if len(partes) != 3 or not validador.editable_por_de(catalogo, partes[1], partes[2]):
                return ResultadoAplicar(False, errores=[f"parametro desconocido: {obj}"])
            _upsert_override(overrides, partes[1], partes[2], c["despues"])
            toca_escenario = True
        elif obj == "nuevo_componente":
            pid = c.get("id_sugerido") or _slug(str(c["despues"]))
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", pid):
                return ResultadoAplicar(False, errores=["id de componente no valido"])
            ruta = catalogo.raiz / "componentes" / f"{pid}.md"
            if pid in borradores or catalogo.existe(pid) or ruta.exists():
                return ResultadoAplicar(False, errores=[f"componente duplicado: {pid}"])
            art = preparar_ficha(pid, {"que_hace": c["despues"]})
            errores = validador.validar(art.tipo, datos=art.datos, texto=art.contenido)
            if errores:
                return ResultadoAplicar(False, errores=errores)
            borradores[pid] = (ruta, art.contenido)

    version_nueva = escenario.get("version", "1.0.0")
    if toca_escenario:
        nuevo["overrides"] = overrides
        version_nueva = _bump_minor(version_nueva)
        nuevo["version"] = version_nueva
        nuevo_rules = {**rules, "accesibilidad": nuevo.get("accesibilidad", rules.get("accesibilidad"))}

        # La puerta sigue aplicando: si el resultado no pasa, no se escribe nada.
        texto_esc = componer_frontmatter(nuevo, _cuerpo_escenario(nuevo))
        texto_rules = json.dumps(nuevo_rules, ensure_ascii=False, indent=2) + "\n"
        incidencias = (
            validador.validar_esquema("escenario", nuevo)
            + validador.validar_esquema("rules", nuevo_rules)
            + validador.validar_privacidad(texto_esc)
            + validador.validar_privacidad(texto_rules)
            + validador.validar_pasos_criticos(nuevo, catalogo)
        )
        if incidencias:
            return ResultadoAplicar(False, errores=incidencias)
        ruta_esc.write_text(texto_esc, encoding="utf-8")
        ruta_rules.write_text(texto_rules, encoding="utf-8")

    for ruta, contenido in borradores.values():
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with ruta.open("x", encoding="utf-8") as fichero:
            fichero.write(contenido)
    fichas_nuevas = list(borradores)
    if fichas_nuevas:
        catalogo.cargar()
    _append_ajustes(raiz, version_nueva, peticion, fecha, fichas_nuevas)
    _transicion(ruta_peticion, "aplicar", aplicada_version=version_nueva if toca_escenario else None)
    return ResultadoAplicar(True, version_nueva=version_nueva if toca_escenario else "", fichas_nuevas=fichas_nuevas)


def _append_ajustes(raiz: Path, version: str, peticion: dict, fecha: str | None,
                    fichas_nuevas: list[str] | None = None) -> None:
    lineas = [
        f"## {fecha or date.today().isoformat()} · v{version} · formador",
        f"Pidio: {peticion.get('texto_original', '')}",
        "Cambios:",
    ]
    for c in peticion.get("cambios", []):
        lineas.append(f"- {c['objetivo']}: {c.get('antes')} -> {c.get('despues')}")
    if fichas_nuevas:
        lineas.append(f"Fichas nuevas (borrador, van al Bucle 1): {', '.join(fichas_nuevas)}")
    lineas.append("Validacion: OK")
    entrada = "\n".join(lineas) + "\n"
    ruta = raiz / "ajustes.md"
    if ruta.exists():
        ruta.write_text(ruta.read_text(encoding="utf-8").rstrip() + "\n\n" + entrada, encoding="utf-8")
    else:
        ruta.write_text("# Ajustes\n\n" + entrada, encoding="utf-8")
