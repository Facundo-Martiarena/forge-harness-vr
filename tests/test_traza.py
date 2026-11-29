"""Trazabilidad: cada paso y cada llamada al modelo deja una línea en
`<escenario>/traza.jsonl`. Se registra el id del modelo y el HASH del prompt,
nunca el prompt crudo (privacidad)."""

import json

from forge import traza
from forge.agentes.mapear import AgenteMapear
from forge.modelo import ModeloFake, ModeloTrazado
from forge.orquestador import Orquestador

_MAPEO = json.dumps([
    {"paso": "Leer plano", "pieza": "orden-trabajo"},
    {"paso": "EPI", "pieza": "bloque-epi"},
    {"paso": "Medir y marcar", "pieza": "medir-y-marcar"},
    {"paso": "Revisar resguardo", "pieza": "inspeccion-previa"},
    {"paso": "Ajustar guia", "pieza": "instrumento-medida"},
    {"paso": "Cortar con empujador", "pieza": "avance-guiado-pieza"},
    {"paso": "Parar y esperar", "pieza": "selector-estado"},
    {"paso": "Comprobar medida", "pieza": "comprobacion-tolerancia"},
    {"paso": "Encolar", "pieza": "colocar-en-objetivo"},
    {"paso": "Desconectar", "pieza": "selector-estado"},
])


def test_hash_no_expone_el_texto():
    h = traza.hash_texto("un prompt con secreto SINTETICO_NO_PERSONAL@MARCADOR")
    assert "secreto" not in h and "@" not in h
    assert traza.hash_texto("a") == traza.hash_texto("a")  # determinista


def test_modelo_trazado_registra_la_llamada(tmp_path):
    inner = ModeloFake(por_defecto="ok")
    m = ModeloTrazado(inner, tmp_path)
    assert m.id == "fake"
    m.generar("hola mundo", sistema="eres util")
    lineas = traza.leer(tmp_path)
    assert len(lineas) == 1
    e = lineas[0]
    assert e["tipo"] == "llamada_modelo" and e["modelo"] == "fake"
    assert e["prompt_sha"] and "hola mundo" not in json.dumps(e)  # solo hash
    assert inner.llamadas == ["hola mundo"]  # la llamada llega al modelo real


def test_un_paso_deja_traza_de_paso_y_de_modelo(escenario_carpinteria, catalogo, validador, flujo_vr, tmp_path):
    orq = Orquestador(
        escenario_carpinteria, ModeloFake(por_defecto=_MAPEO), catalogo, validador,
        flujo_vr, {"mapear": AgenteMapear()}, tmp_path / "memoria",
    )
    orq.ejecutar_paso()

    lineas = traza.leer(escenario_carpinteria)
    tipos = [l["tipo"] for l in lineas]
    assert "llamada_modelo" in tipos
    assert "paso" in tipos
    paso = next(l for l in lineas if l["tipo"] == "paso")
    assert paso["agente"] == "mapear" and paso["estado_antes"] == "borrador"
    assert paso["estado_despues"] == "mapeado" and paso["avanzo"] is True
    # Nunca el prompt crudo en la traza.
    assert "pasos del procedimiento" not in json.dumps(lineas).lower()
