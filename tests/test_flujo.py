"""Motor de flujo como dato: parseo, transiciones (lineal y rama), arranque y
validacion fail-closed. Lo que antes vivia como estructura en estados.py.
"""

import json

import pytest

from forge.flujo import Flujo, Paso, cargar_flujo, validar_flujo

# Flujo lineal minimo (el VR expresado como dato, recortado).
_LINEAL = {
    "nombre": "demo-lineal",
    "estado_por_defecto": "borrador",
    "arranque": [
        {"si_existe": "procedimiento.md", "estado": "inicial"},
        {"si_existe": "pasos.md", "estado": "borrador"},
    ],
    "pasos": [
        {"estado": "inicial", "agente": "entender", "siguiente": "borrador"},
        {"estado": "borrador", "agente": "mapear", "siguiente": "mapeado", "requiere": ["antecedentes"]},
        {"estado": "mapeado", "agente": "fichas", "siguiente": "publicado"},
        {"estado": "publicado", "terminal": True},
    ],
}

# Flujo con bifurcacion (el agente elige la salida).
_RAMA = {
    "nombre": "demo-rama",
    "estado_por_defecto": "en_revision",
    "arranque": [],
    "pasos": [
        {"estado": "en_revision", "agente": "revisar",
         "siguiente": {"aprobada": "aprobada", "dudas": "info_solicitada"}},
        {"estado": "info_solicitada", "agente": "aclarar", "siguiente": "en_revision"},
        {"estado": "aprobada", "terminal": True},
    ],
}


def _escribir(tmp_path, data):
    ruta = tmp_path / "flujo.json"
    ruta.write_text(json.dumps(data), encoding="utf-8")
    return ruta


def test_cargar_flujo_lineal(tmp_path):
    flujo = cargar_flujo(_escribir(tmp_path, _LINEAL))
    assert flujo.nombre == "demo-lineal"
    assert flujo.estado_por_defecto == "borrador"
    paso = flujo.paso_de("borrador")
    assert isinstance(paso, Paso)
    assert paso.agente == "mapear"
    assert paso.requiere == ("antecedentes",)
    assert paso.terminal is False


def test_siguiente_lineal(tmp_path):
    flujo = cargar_flujo(_escribir(tmp_path, _LINEAL))
    assert flujo.siguiente("borrador") == "mapeado"
    assert flujo.siguiente("mapeado") == "publicado"


def test_terminal(tmp_path):
    flujo = cargar_flujo(_escribir(tmp_path, _LINEAL))
    assert flujo.es_terminal("publicado") is True
    assert flujo.es_terminal("borrador") is False
    assert flujo.siguiente("publicado") is None


def test_siguiente_rama_elige_por_salida(tmp_path):
    flujo = cargar_flujo(_escribir(tmp_path, _RAMA))
    assert flujo.siguiente("en_revision", salida="aprobada") == "aprobada"
    assert flujo.siguiente("en_revision", salida="dudas") == "info_solicitada"


def test_rama_sin_salida_o_invalida_es_none(tmp_path):
    flujo = cargar_flujo(_escribir(tmp_path, _RAMA))
    assert flujo.siguiente("en_revision") is None          # el paso bifurca: hace falta salida
    assert flujo.siguiente("en_revision", salida="otra") is None  # etiqueta no declarada


def test_estado_inicial_aplica_arranque(tmp_path):
    flujo = cargar_flujo(_escribir(tmp_path, _LINEAL))
    esc = tmp_path / "esc"
    esc.mkdir()
    # Sin ficheros reconocibles: estado por defecto.
    assert flujo.estado_inicial(esc) == "borrador"
    # Con procedimiento crudo: arranca en inicial.
    (esc / "procedimiento.md").write_text("x", encoding="utf-8")
    assert flujo.estado_inicial(esc) == "inicial"


def test_validar_flujo_ok(tmp_path):
    flujo = cargar_flujo(_escribir(tmp_path, _LINEAL))
    registro = {"entender": object(), "mapear": object(), "fichas": object()}
    assert validar_flujo(flujo, registro) == []


def test_validar_flujo_agente_inexistente(tmp_path):
    flujo = cargar_flujo(_escribir(tmp_path, _LINEAL))
    registro = {"entender": object(), "mapear": object()}  # falta 'fichas'
    errores = validar_flujo(flujo, registro)
    assert any("fichas" in e for e in errores)


def test_validar_flujo_siguiente_colgado(tmp_path):
    data = json.loads(json.dumps(_LINEAL))
    data["pasos"][1]["siguiente"] = "inexistente"  # borrador -> estado no declarado
    flujo = cargar_flujo(_escribir(tmp_path, data))
    registro = {"entender": object(), "mapear": object(), "fichas": object()}
    errores = validar_flujo(flujo, registro)
    assert any("inexistente" in e for e in errores)


def test_validar_flujo_sin_terminal_alcanzable(tmp_path):
    data = json.loads(json.dumps(_RAMA))
    # Quitamos el terminal: 'aprobada' deja de ser terminal y no hay salida del ciclo.
    data["pasos"] = [
        {"estado": "en_revision", "agente": "revisar", "siguiente": {"dudas": "info_solicitada"}},
        {"estado": "info_solicitada", "agente": "aclarar", "siguiente": "en_revision"},
    ]
    data["estado_por_defecto"] = "en_revision"
    flujo = cargar_flujo(_escribir(tmp_path, data))
    registro = {"revisar": object(), "aclarar": object()}
    errores = validar_flujo(flujo, registro)
    assert any("terminal" in e.lower() for e in errores)


def test_validar_flujo_destino_de_rama_ausente(tmp_path):
    data = json.loads(json.dumps(_RAMA))
    data["pasos"][0]["siguiente"] = {"aprobada": "aprobada", "dudas": "fantasma"}
    flujo = cargar_flujo(_escribir(tmp_path, data))
    registro = {"revisar": object(), "aclarar": object()}
    errores = validar_flujo(flujo, registro)
    assert any("fantasma" in e for e in errores)


# --- transiciones por evento externo (event-driven) --------------------------

_EVENTOS = {
    "nombre": "peticiones-demo",
    "estado_por_defecto": "redactada",
    "arranque": [],
    "pasos": [
        {"estado": "redactada", "eventos": {"aprobar": "aprobada", "rechazar": "rechazada"}},
        {"estado": "aprobada", "eventos": {"aplicar": "aplicada"}},
        {"estado": "rechazada", "terminal": True},
        {"estado": "aplicada", "terminal": True},
    ],
}


def test_cargar_eventos(tmp_path):
    flujo = cargar_flujo(_escribir(tmp_path, _EVENTOS))
    paso = flujo.paso_de("redactada")
    assert paso.eventos == {"aprobar": "aprobada", "rechazar": "rechazada"}
    assert flujo.es_evento("redactada") is True
    assert flujo.es_evento("rechazada") is False


def test_por_evento(tmp_path):
    flujo = cargar_flujo(_escribir(tmp_path, _EVENTOS))
    assert flujo.por_evento("redactada", "aprobar") == "aprobada"
    assert flujo.por_evento("aprobada", "aplicar") == "aplicada"
    # Evento no declarado desde ese estado: None (transición ilegal).
    assert flujo.por_evento("redactada", "aplicar") is None
    assert flujo.por_evento("rechazada", "aprobar") is None


def test_validar_flujo_con_eventos_ok(tmp_path):
    flujo = cargar_flujo(_escribir(tmp_path, _EVENTOS))
    # Flujo event-driven: sin agentes, el registro vacío basta.
    assert validar_flujo(flujo, {}) == []


def test_validar_flujo_evento_destino_ausente(tmp_path):
    data = json.loads(json.dumps(_EVENTOS))
    data["pasos"][0]["eventos"]["rechazar"] = "fantasma"
    flujo = cargar_flujo(_escribir(tmp_path, data))
    errores = validar_flujo(flujo, {})
    assert any("fantasma" in e for e in errores)
