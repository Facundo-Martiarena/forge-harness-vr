"""El orquestador: el codigo que decide el flujo.

Lee el estado del escenario en disco, ejecuta el agente que resuelve ese estado,
pasa su salida por el validador (la puerta), y solo entonces escribe el fichero,
avanza el estado y deja constancia en la memoria. El modelo nunca decide el paso.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from forge import memoria
from forge.agentes.base import Agente, Contexto, Resultado
from forge.catalogo import Catalogo, piezas_de
from forge.estados import Estado, es_terminal, escribir_estado, leer_estado, siguiente
from forge.modelo import Modelo
from forge.validador import Validador


class PasoNoImplementado(Exception):
    """No hay agente registrado para el estado actual."""


@dataclass
class ResultadoPaso:
    estado_antes: Estado
    estado_despues: Estado
    agente: str
    avanzo: bool
    errores: list[str] = field(default_factory=list)
    resultado: Resultado | None = None


class Orquestador:
    def __init__(
        self,
        raiz_escenario: Path,
        modelo: Modelo,
        catalogo: Catalogo,
        validador: Validador,
        agentes: dict[Estado, Agente],
        raiz_memoria: Path,
    ):
        self.raiz = Path(raiz_escenario)
        self.modelo = modelo
        self.catalogo = catalogo
        self.validador = validador
        self.agentes = agentes
        self.raiz_memoria = Path(raiz_memoria)

    def estado(self) -> Estado:
        return leer_estado(self.raiz)

    def ejecutar_paso(self) -> ResultadoPaso:
        estado = self.estado()
        if es_terminal(estado):
            return ResultadoPaso(estado, estado, "", avanzo=False, errores=["estado terminal"])

        agente = self.agentes.get(estado)
        if agente is None:
            raise PasoNoImplementado(f"no hay agente para el estado '{estado.value}'")

        ctx = Contexto(
            raiz=self.raiz, modelo=self.modelo, catalogo=self.catalogo, validador=self.validador
        )
        if estado == Estado.BORRADOR and agente.nombre == "mapear":
            ctx.consultar_antecedentes = lambda texto: memoria.antecedentes(
                self.raiz_memoria, texto, self.validador
            )
        resultado = agente.ejecutar(ctx)
        if not resultado.ok:
            return ResultadoPaso(estado, estado, agente.nombre, False, [resultado.mensaje], resultado)

        # La puerta: esquema + privacidad sobre TODOS los artefactos. Si uno falla,
        # no se escribe ninguno y no se avanza (todo o nada).
        errores: list[str] = []
        for art in resultado.artefactos:
            errores += self.validador.validar(
                art.tipo, datos=art.datos or None, texto=art.contenido or None
            )
        if errores:
            return ResultadoPaso(estado, estado, agente.nombre, False, errores, resultado)

        for art in resultado.artefactos:
            ruta = self._ruta_artefacto(art)
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(art.contenido, encoding="utf-8")

        # Un agente puede producir su artefacto y pedir NO avanzar (p.ej. 'verificar'
        # escribe revision.md pero bloquea si el escenario no pasa la revision).
        if not resultado.avanza:
            errores = [resultado.mensaje] if resultado.mensaje else []
            return ResultadoPaso(estado, estado, agente.nombre, False, errores, resultado)

        nuevo = siguiente(estado)
        assert nuevo is not None  # no es terminal
        escribir_estado(self.raiz, nuevo)
        self._registrar(estado, nuevo, agente, resultado)
        return ResultadoPaso(estado, nuevo, agente.nombre, True, [], resultado)

    def ejecutar_hasta_bloqueo(self) -> list[ResultadoPaso]:
        """Ejecuta pasos mientras haya agente y se pueda avanzar."""
        pasos: list[ResultadoPaso] = []
        while True:
            estado = self.estado()
            if es_terminal(estado) or estado not in self.agentes:
                break
            paso = self.ejecutar_paso()
            pasos.append(paso)
            if not paso.avanzo:
                break
        return pasos

    def _ruta_artefacto(self, art) -> Path:
        base = self.catalogo.raiz if art.destino == "catalogo" else self.raiz
        return base / art.nombre_fichero

    def _registrar(self, antes: Estado, despues: Estado, agente: Agente, resultado: Resultado) -> None:
        ficheros = [a.nombre_fichero for a in resultado.artefactos]
        if "cobertura" in resultado.datos:
            aprendido = f"cobertura del catalogo: {resultado.datos['cobertura']}"
        else:
            aprendido = f"artefactos: {', '.join(ficheros)}" if ficheros else "sin observaciones"
        if agente.nombre == "mapear":
            pares = [f"{f['paso']}: {pz['pieza']}"
                     for f in resultado.datos.get("filas", [])
                     for pz in piezas_de(f) if pz.get("existe")]
            if pares:
                aprendido += "; mapeos del catálogo: " + "; ".join(pares)
        memoria.guardar(
            self.raiz_memoria,
            tema=f"escenario {self.raiz.name}",
            que=f"{antes.value} -> {despues.value} via agente '{agente.nombre}'",
            por_que=agente.tarea,
            donde=", ".join(f"{self.raiz.name}/{f}" for f in ficheros) or self.raiz.name,
            aprendido=aprendido,
        )
