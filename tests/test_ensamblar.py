import json

from forge.agentes.base import Contexto
from forge.agentes.ensamblar import AgenteEnsamblar
from forge.catalogo import componer_frontmatter
from forge.modelo import ModeloFake

# Mapa ya producido por 'mapear': bloque-epi (N3, existe) + una pieza nueva.
_MAPA = {
    "escenario": "demo",
    "total": 3,
    "cobertura": 0.6667,
    "filas": [
        {"paso": "EPI", "pieza": "bloque-epi", "existe": True},
        {"paso": "Parar", "pieza": "selector-estado", "existe": True},
        {"paso": "Medir", "pieza": "medir-y-marcar", "existe": False},
    ],
}


def _escenario_con_mapa(tmp_path):
    esc = tmp_path / "demo"
    esc.mkdir()
    (esc / "mapa.md").write_text(componer_frontmatter(_MAPA, "# Mapa\n"))
    return esc


def test_genera_dos_artefactos(catalogo, tmp_path):
    esc = _escenario_con_mapa(tmp_path)
    propuesta = json.dumps(
        {
            "niveles": ["guiado", "examen"],
            "accesibilidad": ["una_mano"],
            "duracion_objetivo_min": 14,
            "umbrales": {"errores_hasta_pista_1": 1, "errores_hasta_pista_2": 2,
                         "factor_tiempo_experto": 1.5, "reintentos_maximos": 3},
        }
    )
    ctx = Contexto(raiz=esc, modelo=ModeloFake(por_defecto=propuesta), catalogo=catalogo)
    res = AgenteEnsamblar().ejecutar(ctx)

    assert res.ok
    tipos = {a.tipo for a in res.artefactos}
    assert tipos == {"escenario", "rules", "textos"}


def test_genera_textos_por_paso_sin_fallback(catalogo, tmp_path):
    esc = _escenario_con_mapa(tmp_path)
    propuesta = json.dumps({
        "textos": [{"instruccion": "Coloca el equipo de proteccion", "pistas": ["Empieza por el casco"]}]
    })
    ctx = Contexto(raiz=esc, modelo=ModeloFake(por_defecto=propuesta), catalogo=catalogo)
    textos = next(a.datos for a in AgenteEnsamblar().ejecutar(ctx).artefactos if a.tipo == "textos")["textos"]

    assert len(textos) == 3                                   # una por paso del mapa (_MAPA)
    assert textos[0]["instruccion"] == "Coloca el equipo de proteccion"
    assert textos[0]["pistas"] == ["Empieza por el casco"]
    assert textos[1]["instruccion"] == ""  # falta texto generado: no sintetizar contenido publicable
    from forge.validador import Validador
    assert Validador(__import__("pathlib").Path(__file__).resolve().parents[1] / "esquemas").validar_esquema(
        "textos", {"escenario": "demo", "textos": textos}
    )


def test_el_codigo_fija_cobertura_bloques_y_nuevos(catalogo, tmp_path):
    esc = _escenario_con_mapa(tmp_path)
    ctx = Contexto(raiz=esc, modelo=ModeloFake(por_defecto="{}"), catalogo=catalogo)
    escenario = next(a.datos for a in AgenteEnsamblar().ejecutar(ctx).artefactos if a.tipo == "escenario")

    assert escenario["cobertura_catalogo"] == 0.6667          # leida del mapa, no del modelo
    assert escenario["bloques"] == ["bloque-epi"]             # unica pieza N3 presente
    assert escenario["componentes_nuevos"] == ["medir-y-marcar"]


def test_garantiza_accesibilidad_minima_aunque_el_modelo_la_omita(catalogo, tmp_path):
    esc = _escenario_con_mapa(tmp_path)
    propuesta = json.dumps({"accesibilidad": ["una_mano"]})
    ctx = Contexto(raiz=esc, modelo=ModeloFake(por_defecto=propuesta), catalogo=catalogo)
    escenario = next(a.datos for a in AgenteEnsamblar().ejecutar(ctx).artefactos if a.tipo == "escenario")

    for minima in ("subtitulos", "mas_tiempo", "sin_destellos"):
        assert minima in escenario["accesibilidad"]


def test_umbrales_por_defecto_si_el_modelo_no_los_da(catalogo, tmp_path):
    esc = _escenario_con_mapa(tmp_path)
    ctx = Contexto(raiz=esc, modelo=ModeloFake(por_defecto="{}"), catalogo=catalogo)
    rules = next(a.datos for a in AgenteEnsamblar().ejecutar(ctx).artefactos if a.tipo == "rules")
    assert rules["umbrales"]["reintentos_maximos"] == 3


def test_falla_sin_mapa(catalogo, tmp_path):
    esc = tmp_path / "vacio"
    esc.mkdir()
    ctx = Contexto(raiz=esc, modelo=ModeloFake(por_defecto="{}"), catalogo=catalogo)
    res = AgenteEnsamblar().ejecutar(ctx)
    assert not res.ok and "mapa.md" in res.mensaje
