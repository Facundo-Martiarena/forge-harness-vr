import json

from forge.agentes.base import Contexto
from forge.agentes.entender import AgenteEntender
from forge.estados import Estado, leer_estado
from forge.modelo import ModeloFake
from forge.orquestador import Orquestador

_RESPUESTA = json.dumps({
    "brief": "Cambio de escobillas del generador en la gondola; riesgo electrico.",
    "pasos": ["Revisar la orden de trabajo", "Parar la turbina", "Bloquear y señalizar"],
})


def _escenario(tmp_path, texto="Procedimiento real crudo del experto."):
    esc = tmp_path / "aero"
    esc.mkdir()
    (esc / "procedimiento.md").write_text(texto)
    return esc


def test_produce_brief_y_pasos(catalogo, tmp_path):
    esc = _escenario(tmp_path)
    ctx = Contexto(raiz=esc, modelo=ModeloFake(por_defecto=_RESPUESTA), catalogo=catalogo)
    res = AgenteEntender().ejecutar(ctx)

    assert res.ok
    ficheros = {a.nombre_fichero: a.contenido for a in res.artefactos}
    assert set(ficheros) == {"brief.md", "pasos.md"}
    assert "riesgo electrico" in ficheros["brief.md"]
    assert "1. Revisar la orden de trabajo" in ficheros["pasos.md"]


def test_falla_sin_procedimiento(catalogo, tmp_path):
    esc = tmp_path / "vacio"
    esc.mkdir()
    ctx = Contexto(raiz=esc, modelo=ModeloFake(por_defecto=_RESPUESTA), catalogo=catalogo)
    res = AgenteEntender().ejecutar(ctx)
    assert not res.ok and "procedimiento.md" in res.mensaje


def test_estado_inicial_si_hay_procedimiento(tmp_path):
    esc = _escenario(tmp_path)
    assert leer_estado(esc) is Estado.INICIAL  # inferido: hay procedimiento crudo


def test_orquestador_inicial_a_borrador(catalogo, validador, tmp_path, flujo_vr):
    esc = _escenario(tmp_path)
    orq = Orquestador(esc, ModeloFake(por_defecto=_RESPUESTA), catalogo, validador,
                      flujo_vr, {"entender": AgenteEntender()}, tmp_path / "memoria")
    assert orq.estado() == Estado.INICIAL
    paso = orq.ejecutar_paso()
    assert paso.avanzo is True and orq.estado() == Estado.BORRADOR
    assert (esc / "pasos.md").exists() and (esc / "brief.md").exists()
