import json

from forge.agentes.base import Contexto
from forge.agentes.mapear import AgenteMapear, _extraer_json
from forge.modelo import ModeloFake


def test_extraer_json_tolera_cercado():
    txt = 'bla\n```json\n[{"paso": "p", "pieza": "x"}]\n```\nfin'
    assert _extraer_json(txt) == [{"paso": "p", "pieza": "x"}]


def test_extraer_json_sin_cercado():
    assert _extraer_json('resp: [{"paso":"p","pieza":"x"}] listo') == [{"paso": "p", "pieza": "x"}]


def test_el_codigo_decide_existe_no_el_modelo(catalogo, escenario_carpinteria):
    # El modelo miente diciendo que una pieza inventada "existe"; el agente la
    # marca como NUEVA porque no esta en el catalogo real.
    respuesta = json.dumps(
        [
            {"paso": "p1", "pieza": "selector-estado"},
            {"paso": "p2", "pieza": "pieza-inventada"},
        ]
    )
    agente = AgenteMapear()
    ctx = Contexto(raiz=escenario_carpinteria, modelo=ModeloFake(por_defecto=respuesta), catalogo=catalogo)
    res = agente.ejecutar(ctx)

    assert res.ok and res.artefactos[0].tipo == "mapa"
    filas = {f["paso"]: f["piezas"][0] for f in res.datos["filas"]}
    assert filas["p1"]["existe"] is True
    assert filas["p2"]["existe"] is False
    assert res.datos["cobertura"] == 0.5


def test_cobertura_cuenta_parcial_como_media(catalogo, escenario_carpinteria):
    # existe completo (1.0) + parcial (0.5) + nueva (0) => 1.5/3 = 0.5
    respuesta = json.dumps([
        {"paso": "p1", "pieza": "selector-estado"},
        {"paso": "p2", "pieza": "instrumento-medida", "parcial": True},
        {"paso": "p3", "pieza": "pieza-inexistente", "parcial": True},  # parcial se ignora si no existe
    ])
    ctx = Contexto(raiz=escenario_carpinteria, modelo=ModeloFake(por_defecto=respuesta), catalogo=catalogo)
    datos = AgenteMapear().ejecutar(ctx).datos

    filas = {f["paso"]: f["piezas"][0] for f in datos["filas"]}
    assert filas["p2"].get("parcial") is True
    assert "parcial" not in filas["p3"]          # no existe => no puede ser parcial
    assert datos["cobertura"] == 0.5


def test_paso_compuesto_varias_piezas(catalogo, escenario_carpinteria):
    # un paso con 3 piezas (2 existen, 1 nueva) => cobertura del paso = 2/3;
    # junto con un paso completo => (0.6667 + 1) / 2 = 0.8333
    respuesta = json.dumps([
        {"paso": "EPI y anclaje", "piezas": [
            {"pieza": "bloque-epi"}, {"pieza": "colocar-en-objetivo"}, {"pieza": "condicion-nueva"}]},
        {"paso": "parar", "piezas": [{"pieza": "selector-estado"}]},
    ])
    ctx = Contexto(raiz=escenario_carpinteria, modelo=ModeloFake(por_defecto=respuesta), catalogo=catalogo)
    datos = AgenteMapear().ejecutar(ctx).datos

    compuesto = datos["filas"][0]
    assert [p["pieza"] for p in compuesto["piezas"]] == ["bloque-epi", "colocar-en-objetivo", "condicion-nueva"]
    assert datos["cobertura"] == 0.8333


def test_falla_si_no_hay_pasos(catalogo, tmp_path):
    ctx = Contexto(raiz=tmp_path, modelo=ModeloFake(por_defecto="[]"), catalogo=catalogo)
    res = AgenteMapear().ejecutar(ctx)
    assert not res.ok and "pasos.md" in res.mensaje
