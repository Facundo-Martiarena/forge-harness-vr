import json

from forge.agentes.base import Contexto
from forge.agentes.verificar import AgenteVerificar
from forge.catalogo import componer_frontmatter
from forge.modelo import ModeloFake

_ESCENARIO_OK = {
    "id": "demo",
    "version": "1.0.0",
    "creado_por": "virtualware",
    "bloques": ["bloque-epi"],
    "duracion_objetivo_min": 12,
    "niveles": ["guiado"],
    "accesibilidad": ["subtitulos", "mas_tiempo", "sin_destellos"],
    "cobertura_catalogo": 0.6,
    "componentes_nuevos": [],
    "horas_creacion": None,
}
_RULES_OK = {
    "version": "1.0.0",
    "umbrales": {"errores_hasta_pista_1": 1, "errores_hasta_pista_2": 2,
                 "factor_tiempo_experto": 1.5, "reintentos_maximos": 3},
    "accesibilidad": ["subtitulos", "mas_tiempo", "sin_destellos"],
}


def _escenario(tmp_path, escenario=None, rules=None):
    esc = tmp_path / "demo"
    esc.mkdir()
    (esc / "escenario.md").write_text(componer_frontmatter(escenario or _ESCENARIO_OK, "# Escenario\n"))
    (esc / "rules.json").write_text(json.dumps(rules or _RULES_OK))
    (esc / "mapa.md").write_text(componer_frontmatter({"filas": [{"paso": "Paso de prueba"}]}, "# Mapa\n"))
    (esc / "textos.md").write_text(componer_frontmatter({"textos": [
        {"orden": 1, "paso": "Paso de prueba", "instruccion": "Completa el paso de prueba con seguridad", "pistas": []}
    ]}, "# Textos\n"))
    return esc


def _ctx(esc, catalogo, validador):
    return Contexto(raiz=esc, modelo=ModeloFake(), catalogo=catalogo, validador=validador)


def test_aprobado_avanza_y_escribe_revision(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    res = AgenteVerificar().ejecutar(_ctx(esc, catalogo, validador))

    assert res.ok and res.avanza is True
    revision = res.artefactos[0].contenido
    assert "APROBADO" in revision
    assert "[OK] bloques y pasos criticos integros" in revision


def test_bloque_inexistente_rechaza_y_no_avanza(catalogo, validador, tmp_path):
    malo = {**_ESCENARIO_OK, "bloques": ["bloque-inexistente"]}
    esc = _escenario(tmp_path, escenario=malo)
    res = AgenteVerificar().ejecutar(_ctx(esc, catalogo, validador))

    assert res.ok and res.avanza is False  # produce informe pero bloquea
    assert "RECHAZADO" in res.artefactos[0].contenido
    assert "no existe" in res.mensaje


def test_accesibilidad_incompleta_rechaza(catalogo, validador, tmp_path):
    malo = {**_ESCENARIO_OK, "accesibilidad": ["subtitulos"]}  # faltan mas_tiempo y sin_destellos
    esc = _escenario(tmp_path, escenario=malo)
    res = AgenteVerificar().ejecutar(_ctx(esc, catalogo, validador))
    assert res.avanza is False
    assert "[FALLO] escenario.md cumple el esquema" in res.artefactos[0].contenido


def _con_condicion(tmp_path, condiciones, orden_piezas):
    esc = _escenario(tmp_path, escenario={**_ESCENARIO_OK, "condiciones_seguridad": condiciones})
    filas = [{"paso": p, "pieza": p, "existe": True} for p in orden_piezas]
    mapa = {"escenario": "demo", "total": len(filas), "cobertura": 1.0, "filas": filas}
    (esc / "mapa.md").write_text(componer_frontmatter(mapa, "# Mapa\n"))
    (esc / "textos.md").write_text(componer_frontmatter({"textos": [
        {"orden": i, "paso": paso, "instruccion": f"Completa con seguridad el paso {i} correctamente", "pistas": []}
        for i, paso in enumerate(orden_piezas, 1)
    ]}, "# Textos\n"))
    return esc


def test_condicion_seguridad_respetada(catalogo, validador, tmp_path):
    esc = _con_condicion(tmp_path, [{"requiere": "selector-estado", "antes_de": "instrumento-medida"}],
                         ["selector-estado", "instrumento-medida"])
    res = AgenteVerificar().ejecutar(_ctx(esc, catalogo, validador))
    assert res.avanza is True
    assert "[OK] condiciones de seguridad respetadas" in res.artefactos[0].contenido


def test_condicion_seguridad_violada_rechaza(catalogo, validador, tmp_path):
    # medir la tension antes de bloquear: viola la precondicion de seguridad.
    esc = _con_condicion(tmp_path, [{"requiere": "selector-estado", "antes_de": "instrumento-medida"}],
                         ["instrumento-medida", "selector-estado"])
    res = AgenteVerificar().ejecutar(_ctx(esc, catalogo, validador))
    assert res.avanza is False
    assert "debe ir antes" in res.mensaje


def test_textos_incompletos_rechazan(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    mapa = {"escenario": "demo", "filas": [{"paso": "Paso A"}, {"paso": "Paso B"}]}
    (esc / "mapa.md").write_text(componer_frontmatter(mapa, "# Mapa\n"))
    (esc / "textos.md").write_text(componer_frontmatter(
        {"escenario": "demo", "textos": [{"orden": 1, "paso": "Paso A", "instruccion": ""}]}, "# T\n"))
    res = AgenteVerificar().ejecutar(_ctx(esc, catalogo, validador))
    assert res.avanza is False
    assert "instruccion" in res.mensaje
    assert "cobertura" in res.mensaje


def test_falla_sin_escenario_ensamblado(catalogo, validador, tmp_path):
    esc = tmp_path / "vacio"
    esc.mkdir()
    res = AgenteVerificar().ejecutar(_ctx(esc, catalogo, validador))
    assert not res.ok and "ensamblar" in res.mensaje


def test_sin_validador_en_contexto_falla(catalogo, tmp_path):
    esc = _escenario(tmp_path)
    ctx = Contexto(raiz=esc, modelo=ModeloFake(), catalogo=catalogo, validador=None)
    res = AgenteVerificar().ejecutar(ctx)
    assert not res.ok and "validador" in res.mensaje
