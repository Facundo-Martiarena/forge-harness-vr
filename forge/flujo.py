"""El flujo como dato: define el orden, las transiciones y qué agente resuelve
cada estado, leído de un fichero (`flujos/<nombre>.json`) en vez de estar cableado
en código. El orquestador es agnóstico: recibe un `Flujo` y un registro de agentes
por nombre, y no conoce ningún estado ni agente concreto del dominio.

Un paso puede ser lineal (`siguiente` es un estado) o bifurcar (`siguiente` es un
mapa etiqueta->estado; el agente elige la etiqueta vía `Resultado.salida`). La
etiqueta la decide el agente (código), nunca el modelo: la máquina de estados
sigue fuera del alcance del modelo.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Paso:
    """Una etapa del flujo. Dos formas:
    - agent-driven: `agente` la resuelve y avanza por `siguiente`.
    - event-driven: no hay agente; transiciona por un `evento` externo (`eventos`)."""

    estado: str
    agente: str | None = None
    siguiente: str | dict[str, str] | None = None
    requiere: tuple[str, ...] = ()
    terminal: bool = False
    eventos: dict[str, str] = field(default_factory=dict)  # evento externo -> estado destino


@dataclass(frozen=True)
class Flujo:
    """El grafo de estados declarado como dato. No ejecuta nada; solo responde
    preguntas sobre estructura (qué paso, cuál es el siguiente, si es terminal)."""

    nombre: str
    pasos: dict[str, Paso]
    estado_por_defecto: str
    arranque: tuple[tuple[str, str], ...] = ()  # (fichero, estado): si existe el fichero, arranca ahí

    def paso_de(self, estado: str) -> Paso | None:
        return self.pasos.get(estado)

    def es_terminal(self, estado: str) -> bool:
        paso = self.pasos.get(estado)
        return bool(paso and paso.terminal)

    def siguiente(self, estado: str, salida: str | None = None) -> str | None:
        """Estado posterior. Lineal: ignora `salida`. Rama: requiere una etiqueta
        declarada; devuelve None si falta o no está declarada (fail-closed)."""
        paso = self.pasos.get(estado)
        if paso is None or paso.siguiente is None:
            return None
        if isinstance(paso.siguiente, str):
            return paso.siguiente
        # bifurcación: el agente eligió una etiqueta
        return paso.siguiente.get(salida) if salida is not None else None

    def estado_inicial(self, raiz: Path) -> str:
        """Primer estado según las reglas de arranque (qué fichero existe en la
        carpeta del escenario); si ninguna aplica, el estado por defecto."""
        raiz = Path(raiz)
        for fichero, estado in self.arranque:
            if (raiz / fichero).exists():
                return estado
        return self.estado_por_defecto

    def es_evento(self, estado: str) -> bool:
        """El paso transiciona por evento externo (no por un agente)."""
        paso = self.pasos.get(estado)
        return bool(paso and paso.eventos)

    def por_evento(self, estado: str, evento: str) -> str | None:
        """Estado destino para un evento externo; None si el evento no está
        declarado desde ese estado (transición ilegal, fail-closed)."""
        paso = self.pasos.get(estado)
        if paso is None:
            return None
        return paso.eventos.get(evento)

    def destinos(self, estado: str) -> list[str]:
        """Todos los estados a los que un paso puede llevar: por `siguiente`
        (agente) y por `eventos` (evento externo)."""
        paso = self.pasos.get(estado)
        if paso is None:
            return []
        destinos: list[str] = []
        if isinstance(paso.siguiente, str):
            destinos.append(paso.siguiente)
        elif isinstance(paso.siguiente, dict):
            destinos.extend(paso.siguiente.values())
        destinos.extend(paso.eventos.values())
        return destinos


def cargar_flujo(ruta: Path) -> Flujo:
    """Lee un flujo desde JSON. No valida contra el registro de agentes (eso es
    `validar_flujo`); solo construye la estructura."""
    data = json.loads(Path(ruta).read_text(encoding="utf-8"))
    pasos: dict[str, Paso] = {}
    for p in data["pasos"]:
        pasos[p["estado"]] = Paso(
            estado=p["estado"],
            agente=p.get("agente"),
            siguiente=p.get("siguiente"),
            requiere=tuple(p.get("requiere", [])),
            terminal=bool(p.get("terminal", False)),
            eventos=dict(p.get("eventos", {})),
        )
    arranque = tuple((a["si_existe"], a["estado"]) for a in data.get("arranque", []))
    return Flujo(
        nombre=data["nombre"],
        pasos=pasos,
        estado_por_defecto=data["estado_por_defecto"],
        arranque=arranque,
    )


def validar_flujo(flujo: Flujo, registro) -> list[str]:
    """Comprobaciones fail-closed antes de ejecutar nada. `registro` es cualquier
    colección de nombres de agente disponibles (dict o set).

    - Todo agente referenciado existe en el registro.
    - Todo estado destino está declarado.
    - El estado por defecto está declarado.
    - Hay al menos un estado terminal alcanzable desde los arranques.
    """
    errores: list[str] = []
    estados = set(flujo.pasos)

    if flujo.estado_por_defecto not in estados:
        errores.append(f"el estado por defecto '{flujo.estado_por_defecto}' no está declarado")

    for estado, paso in flujo.pasos.items():
        if not paso.terminal and paso.agente is not None and paso.agente not in registro:
            errores.append(f"no hay agente '{paso.agente}' para el estado '{estado}'")
        for destino in flujo.destinos(estado):
            if destino not in estados:
                errores.append(f"estado destino '{destino}' no existe (desde '{estado}')")

    # Alcanzabilidad de un terminal desde cualquier arranque posible.
    arranques = {flujo.estado_por_defecto} | {e for _, e in flujo.arranque}
    vistos: set[str] = set()
    cola = [e for e in arranques if e in estados]
    hay_terminal = False
    while cola:
        actual = cola.pop()
        if actual in vistos:
            continue
        vistos.add(actual)
        if flujo.es_terminal(actual):
            hay_terminal = True
            break
        cola.extend(d for d in flujo.destinos(actual) if d in estados)
    if not hay_terminal:
        errores.append("ningún estado terminal alcanzable desde el arranque")

    return errores
