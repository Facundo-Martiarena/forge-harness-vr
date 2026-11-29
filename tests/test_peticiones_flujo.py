"""El flujo de peticiones (Bucle 2) es dato event-driven: cada transición consulta
`flujos/peticiones.json`. Un evento ilegal desde el estado actual se rechaza
(antes `aprobar()` seteaba 'aprobada' desde cualquier estado)."""

import json
from pathlib import Path

import pytest

from forge.catalogo import componer_frontmatter
from forge.flujo import cargar_flujo, validar_flujo
from forge.modelo import ModeloFake
from forge import peticiones
from forge.peticiones import TransicionInvalida

_RAIZ = Path(__file__).resolve().parent.parent

_ESCENARIO = {
    "id": "demo", "version": "1.0.0", "creado_por": "virtualware",
    "bloques": ["bloque-epi"], "duracion_objetivo_min": 12,
    "niveles": ["guiado", "autonomo", "examen"],
    "accesibilidad": ["subtitulos", "mas_tiempo", "sin_destellos"],
    "cobertura_catalogo": 0.6, "componentes_nuevos": [], "horas_creacion": None,
}


def _escenario(tmp_path):
    esc = tmp_path / "demo"
    esc.mkdir()
    (esc / "escenario.md").write_text(componer_frontmatter(_ESCENARIO, "# Escenario\n"))
    (esc / "rules.json").write_text(json.dumps({"version": "1.0.0"}))
    return esc


def _redactada(esc, catalogo, validador):
    pedido = json.dumps([{"objetivo": "escenario.duracion_objetivo_min", "despues": 15}])
    return peticiones.tramitar_peticion(esc, ModeloFake(por_defecto=pedido), catalogo, validador, "cambio")


def test_el_flujo_de_peticiones_es_valido():
    flujo = cargar_flujo(_RAIZ / "flujos" / "peticiones.json")
    assert validar_flujo(flujo, {}) == []  # event-driven: sin agentes


def test_transicion_legal_avanza(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    p = _redactada(esc, catalogo, validador)
    d = peticiones.aprobar(p.ruta_fichero)
    assert d["estado"] == "aprobada"


def test_aprobar_desde_rechazada_es_ilegal(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    p = _redactada(esc, catalogo, validador)
    peticiones.rechazar(p.ruta_fichero, motivo="fuera de alcance")
    with pytest.raises(TransicionInvalida):
        peticiones.aprobar(p.ruta_fichero)
    # La petición no cambió de estado.
    assert peticiones.cargar_peticion(p.ruta_fichero)["estado"] == "rechazada"


def test_responder_desde_redactada_es_ilegal(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    p = _redactada(esc, catalogo, validador)
    # 'responder' solo es legal desde 'info_solicitada'.
    with pytest.raises(TransicionInvalida):
        peticiones.responder_formador(p.ruta_fichero, "una respuesta")


def test_secuencia_aclaracion_sigue_funcionando(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    p = _redactada(esc, catalogo, validador)
    peticiones.solicitar_info(p.ruta_fichero, "¿detalle?")
    assert peticiones.cargar_peticion(p.ruta_fichero)["estado"] == "info_solicitada"
    peticiones.responder_formador(p.ruta_fichero, "el detalle")
    assert peticiones.cargar_peticion(p.ruta_fichero)["estado"] == "en_revision"
    d = peticiones.rechazar(p.ruta_fichero, motivo="no")
    assert d["estado"] == "rechazada"
