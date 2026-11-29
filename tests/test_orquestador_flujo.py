"""El orquestador maneja flujos declarados como dato: resuelve el agente por
nombre, inyecta capacidades segun `requiere`, y en una bifurcacion aterriza en el
estado que el agente eligio con `Resultado.salida`.
"""

from forge.agentes.base import Agente, Resultado
from forge.flujo import Flujo, Paso
from forge.modelo import ModeloFake
from forge.orquestador import Orquestador


class _AgenteElige(Agente):
    nombre = "elige"
    tarea = "elige una rama"

    def __init__(self, salida):
        self._salida = salida

    def ejecutar(self, ctx):
        return Resultado(ok=True, salida=self._salida)


class _AgenteEspia(Agente):
    nombre = "espia"
    tarea = "captura el contexto que recibe"

    def __init__(self):
        self.ctx = None

    def ejecutar(self, ctx):
        self.ctx = ctx
        return Resultado(ok=True)


def _flujo_rama():
    return Flujo(
        nombre="t",
        estado_por_defecto="a",
        pasos={
            "a": Paso("a", agente="elige", siguiente={"x": "bx", "y": "by"}),
            "bx": Paso("bx", terminal=True),
            "by": Paso("by", terminal=True),
        },
    )


def _orq(raiz, flujo, registro):
    return Orquestador(
        raiz_escenario=raiz,
        modelo=ModeloFake(),
        catalogo=None,
        validador=None,
        flujo=flujo,
        registro=registro,
        raiz_memoria=raiz / "mem",
    )


def test_bifurcacion_aterriza_segun_salida(tmp_path):
    orq = _orq(tmp_path, _flujo_rama(), {"elige": _AgenteElige("y")})
    paso = orq.ejecutar_paso()
    assert paso.avanzo is True
    assert paso.estado_despues == "by"
    assert orq.estado() == "by"


def test_salida_no_declarada_bloquea(tmp_path):
    orq = _orq(tmp_path, _flujo_rama(), {"elige": _AgenteElige("z")})
    paso = orq.ejecutar_paso()
    assert paso.avanzo is False
    assert orq.estado() == "a"  # no avanzo


def test_capacidad_antecedentes_se_inyecta_si_el_paso_la_pide(tmp_path):
    espia = _AgenteEspia()
    flujo = Flujo(
        nombre="t", estado_por_defecto="a",
        pasos={
            "a": Paso("a", agente="espia", siguiente="fin", requiere=("antecedentes",)),
            "fin": Paso("fin", terminal=True),
        },
    )
    _orq(tmp_path, flujo, {"espia": espia}).ejecutar_paso()
    assert callable(espia.ctx.consultar_antecedentes)


def test_capacidad_no_se_inyecta_si_no_se_pide(tmp_path):
    espia = _AgenteEspia()
    flujo = Flujo(
        nombre="t", estado_por_defecto="a",
        pasos={
            "a": Paso("a", agente="espia", siguiente="fin"),
            "fin": Paso("fin", terminal=True),
        },
    )
    _orq(tmp_path, flujo, {"espia": espia}).ejecutar_paso()
    assert espia.ctx.consultar_antecedentes is None


def test_agente_no_registrado_falla(tmp_path):
    from forge.orquestador import PasoNoImplementado
    import pytest

    flujo = Flujo(
        nombre="t", estado_por_defecto="a",
        pasos={"a": Paso("a", agente="ausente", siguiente="fin"), "fin": Paso("fin", terminal=True)},
    )
    orq = _orq(tmp_path, flujo, {})
    with pytest.raises(PasoNoImplementado):
        orq.ejecutar_paso()
