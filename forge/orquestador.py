"""El orquestador: el codigo que decide el flujo.

Lee el estado del escenario en disco, ejecuta el agente que resuelve ese estado,
pasa su salida por el validador (la puerta), y solo entonces escribe el fichero,
avanza el estado y deja constancia en la memoria. El modelo nunca decide el paso.

El flujo (orden, transiciones, qué agente resuelve cada estado y qué capacidades
necesita) no vive aquí: es un `Flujo` cargado como dato. El orquestador es
agnóstico al dominio; resuelve el agente por nombre contra un `registro` y no
conoce ningún estado ni agente concreto.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from forge import memoria, traza
from forge.agentes.base import Agente, Contexto, Resultado
from forge.catalogo import Catalogo
from forge.estados import NOMBRE_FICHERO_ESTADO, escribir_estado
from forge.flujo import Flujo
from forge.modelo import Modelo, ModeloTrazado
from forge.validador import Validador


class PasoNoImplementado(Exception):
    """No hay agente registrado para el estado actual."""


@dataclass
class ResultadoPaso:
    estado_antes: str
    estado_despues: str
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
        flujo: Flujo,
        registro: dict[str, Agente],
        raiz_memoria: Path,
    ):
        self.raiz = Path(raiz_escenario)
        self.modelo = modelo
        self.catalogo = catalogo
        self.validador = validador
        self.flujo = flujo
        self.registro = registro
        self.raiz_memoria = Path(raiz_memoria)

    def estado(self) -> str:
        """Estado actual: lo persistido en disco, o el inicial según el flujo."""
        ruta = self.raiz / NOMBRE_FICHERO_ESTADO
        if ruta.exists():
            return ruta.read_text(encoding="utf-8").strip()
        return self.flujo.estado_inicial(self.raiz)

    def ejecutar_paso(self) -> ResultadoPaso:
        estado = self.estado()
        if self.flujo.es_terminal(estado):
            return ResultadoPaso(estado, estado, "", avanzo=False, errores=["estado terminal"])

        paso = self.flujo.paso_de(estado)
        if paso is None or paso.agente is None:
            raise PasoNoImplementado(f"no hay paso con agente para el estado '{estado}'")
        agente = self.registro.get(paso.agente)
        if agente is None:
            raise PasoNoImplementado(f"no hay agente '{paso.agente}' registrado para '{estado}'")

        # El modelo va envuelto para trazar cada llamada bajo este escenario.
        ctx = Contexto(
            raiz=self.raiz, modelo=ModeloTrazado(self.modelo, self.raiz),
            catalogo=self.catalogo, validador=self.validador,
        )
        # Capacidades declaradas por el paso (en vez de cablear nombres de dominio).
        if "antecedentes" in paso.requiere:
            ctx.consultar_antecedentes = lambda texto: memoria.antecedentes(
                self.raiz_memoria, texto, self.validador
            )

        def _fin(rp: ResultadoPaso) -> ResultadoPaso:
            """Registra el paso en la traza y lo devuelve (auditoría por escenario)."""
            traza.registrar(
                self.raiz, tipo="paso", agente=rp.agente, modelo=self.modelo.id,
                estado_antes=rp.estado_antes, estado_despues=rp.estado_despues,
                avanzo=rp.avanzo, errores=rp.errores,
            )
            return rp

        resultado = agente.ejecutar(ctx)
        if not resultado.ok:
            return _fin(ResultadoPaso(estado, estado, agente.nombre, False, [resultado.mensaje], resultado))

        # La puerta: esquema + privacidad sobre TODOS los artefactos. Si uno falla,
        # no se escribe ninguno y no se avanza (todo o nada).
        errores: list[str] = []
        for art in resultado.artefactos:
            errores += self.validador.validar(
                art.tipo, datos=art.datos or None, texto=art.contenido or None
            )
        if errores:
            return _fin(ResultadoPaso(estado, estado, agente.nombre, False, errores, resultado))

        for art in resultado.artefactos:
            ruta = self._ruta_artefacto(art)
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(art.contenido, encoding="utf-8")

        # Un agente puede producir su artefacto y pedir NO avanzar (p.ej. 'verificar'
        # escribe revision.md pero bloquea si el escenario no pasa la revision).
        if not resultado.avanza:
            errores = [resultado.mensaje] if resultado.mensaje else []
            return _fin(ResultadoPaso(estado, estado, agente.nombre, False, errores, resultado))

        # Destino: lineal, o la rama elegida por el agente (Resultado.salida).
        nuevo = self.flujo.siguiente(estado, resultado.salida)
        if nuevo is None:
            return _fin(ResultadoPaso(
                estado, estado, agente.nombre, False,
                [f"no hay destino para '{estado}' con salida '{resultado.salida}'"], resultado,
            ))
        escribir_estado(self.raiz, nuevo)
        self._registrar(estado, nuevo, agente, resultado)
        return _fin(ResultadoPaso(estado, nuevo, agente.nombre, True, [], resultado))

    def ejecutar_hasta_bloqueo(self) -> list[ResultadoPaso]:
        """Ejecuta pasos mientras haya agente registrado y se pueda avanzar."""
        pasos: list[ResultadoPaso] = []
        while True:
            estado = self.estado()
            if self.flujo.es_terminal(estado):
                break
            paso_def = self.flujo.paso_de(estado)
            if paso_def is None or paso_def.agente not in self.registro:
                break
            paso = self.ejecutar_paso()
            pasos.append(paso)
            if not paso.avanzo:
                break
        return pasos

    def _ruta_artefacto(self, art) -> Path:
        base = self.catalogo.raiz if art.destino == "catalogo" else self.raiz
        return base / art.nombre_fichero

    def _registrar(self, antes: str, despues: str, agente: Agente, resultado: Resultado) -> None:
        ficheros = [a.nombre_fichero for a in resultado.artefactos]
        # El agente aporta su nota de dominio; el orquestador no conoce el dominio.
        if resultado.resumen_memoria:
            aprendido = resultado.resumen_memoria
        else:
            aprendido = f"artefactos: {', '.join(ficheros)}" if ficheros else "sin observaciones"
        memoria.guardar(
            self.raiz_memoria,
            tema=f"escenario {self.raiz.name}",
            que=f"{antes} -> {despues} via agente '{agente.nombre}'",
            por_que=agente.tarea,
            donde=", ".join(f"{self.raiz.name}/{f}" for f in ficheros) or self.raiz.name,
            aprendido=aprendido,
        )
