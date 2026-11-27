import json

from forge.catalogo import componer_frontmatter, separar_frontmatter
from forge.modelo import ModeloFake
from forge import peticiones

_ESCENARIO = {
    "id": "demo",
    "version": "1.0.0",
    "creado_por": "virtualware",
    "bloques": ["bloque-epi"],
    "duracion_objetivo_min": 12,
    "niveles": ["guiado", "autonomo", "examen"],
    "accesibilidad": ["subtitulos", "mas_tiempo", "sin_destellos"],
    "cobertura_catalogo": 0.6,
    "componentes_nuevos": [],
    "horas_creacion": None,
}
_RULES = {
    "version": "1.0.0",
    "umbrales": {"errores_hasta_pista_1": 1, "errores_hasta_pista_2": 2,
                 "factor_tiempo_experto": 1.5, "reintentos_maximos": 3},
    "accesibilidad": ["subtitulos", "mas_tiempo", "sin_destellos"],
}


def _escenario(tmp_path):
    esc = tmp_path / "demo"
    esc.mkdir()
    (esc / "escenario.md").write_text(componer_frontmatter(_ESCENARIO, "# Escenario\n"))
    (esc / "rules.json").write_text(json.dumps(_RULES))
    return esc


def _peticion(esc, catalogo, validador, pedido_json, texto="cambio", ts="20261127-000000"):
    return peticiones.tramitar_peticion(esc, ModeloFake(por_defecto=pedido_json), catalogo, validador, texto, ts=ts)


# --- ruta auto (camino rapido del formador) ---

def test_aplica_cambio_auto_y_bumpea_version(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    pedido = json.dumps([{"objetivo": "escenario.duracion_objetivo_min", "despues": 15}])
    p = _peticion(esc, catalogo, validador, pedido)
    assert p.ruta_global == "auto"

    res = peticiones.aplicar_peticion(esc, catalogo, validador, p.ruta_fichero, fecha="2026-11-27")

    assert res.ok and res.version_nueva == "1.1.0"
    escenario, _ = separar_frontmatter((esc / "escenario.md").read_text())
    assert escenario["duracion_objetivo_min"] == 15 and escenario["version"] == "1.1.0"
    assert "v1.1.0" in (esc / "ajustes.md").read_text()
    assert peticiones.cargar_peticion(p.ruta_fichero)["estado"] == "aplicada"


def test_no_aplica_dos_veces(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    pedido = json.dumps([{"objetivo": "escenario.niveles", "despues": ["guiado"]}])
    p = _peticion(esc, catalogo, validador, pedido)
    peticiones.aplicar_peticion(esc, catalogo, validador, p.ruta_fichero)
    res2 = peticiones.aplicar_peticion(esc, catalogo, validador, p.ruta_fichero)
    assert not res2.ok and "ya fue aplicada" in res2.errores[0]


def test_re_verificacion_bloquea_accesibilidad_minima(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    # Quitar sin_destellos/mas_tiempo rompe el minimo de accesibilidad.
    pedido = json.dumps([{"objetivo": "escenario.accesibilidad", "despues": ["subtitulos"]}])
    p = _peticion(esc, catalogo, validador, pedido)
    res = peticiones.aplicar_peticion(esc, catalogo, validador, p.ruta_fichero)

    assert not res.ok and res.errores
    # no se escribio nada: escenario intacto en v1.0.0
    escenario, _ = separar_frontmatter((esc / "escenario.md").read_text())
    assert escenario["version"] == "1.0.0"
    assert not (esc / "ajustes.md").exists()


# --- gate de Virtualware (ruta vw) ---

def test_vw_sin_aprobar_no_se_aplica(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    pedido = json.dumps([{"objetivo": "componente.selector-estado.estado_inicial", "despues": "OFF"}])
    p = _peticion(esc, catalogo, validador, pedido)
    assert p.ruta_global == "vw"

    res = peticiones.aplicar_peticion(esc, catalogo, validador, p.ruta_fichero)
    assert not res.ok and "sin aprobar" in res.errores[0]


def test_vw_aprobada_guarda_override_local(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    pedido = json.dumps([{"objetivo": "componente.selector-estado.estado_inicial", "despues": "OFF"}])
    p = _peticion(esc, catalogo, validador, pedido)
    peticiones.aprobar(p.ruta_fichero)
    assert peticiones.cargar_peticion(p.ruta_fichero)["estado"] == "aprobada"

    res = peticiones.aplicar_peticion(esc, catalogo, validador, p.ruta_fichero)
    assert res.ok
    datos, _ = separar_frontmatter((esc / "escenario.md").read_text())
    assert datos["overrides"] == [{"componente": "selector-estado", "parametro": "estado_inicial", "valor": "OFF"}]


def test_transiciones_del_gate(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    pedido = json.dumps([{"objetivo": "nuevo_componente", "despues": "un torno"}])
    p = _peticion(esc, catalogo, validador, pedido)

    peticiones.solicitar_info(p.ruta_fichero, "¿Que torno exactamente?")
    assert peticiones.cargar_peticion(p.ruta_fichero)["estado"] == "info_solicitada"
    peticiones.responder_formador(p.ruta_fichero, "El de bancada corta")
    assert peticiones.cargar_peticion(p.ruta_fichero)["estado"] == "en_revision"
    d = peticiones.rechazar(p.ruta_fichero, motivo="fuera de alcance")
    assert d["estado"] == "rechazada" and d["motivo_rechazo"] == "fuera de alcance"


def test_ficha_aprobada_solo_se_escribe_si_toda_la_peticion_es_valida(catalogo_tmp, validador, tmp_path):
    esc = _escenario(tmp_path)
    nueva = {"objetivo": "nuevo_componente", "despues": "Un torno", "id_sugerido": "torno"}
    invalido = {"objetivo": "escenario.accesibilidad", "despues": []}
    p = _peticion(esc, catalogo_tmp, validador, json.dumps([nueva, invalido]))
    peticiones.aprobar(p.ruta_fichero)
    assert not peticiones.aplicar_peticion(esc, catalogo_tmp, validador, p.ruta_fichero).ok
    ficha = catalogo_tmp.raiz / "componentes/torno.md"
    assert not ficha.exists()
    p = _peticion(esc, catalogo_tmp, validador, json.dumps([nueva]), ts="20261127-100000")
    assert not peticiones.aplicar_peticion(esc, catalogo_tmp, validador, p.ruta_fichero).ok
    peticiones.aprobar(p.ruta_fichero)
    assert peticiones.aplicar_peticion(esc, catalogo_tmp, validador, p.ruta_fichero).fichas_nuevas == ["torno"]
    datos, _ = separar_frontmatter(ficha.read_text())
    assert datos["estado"] == "borrador"


def test_override_reemplaza_valor_y_no_cambia_otro_escenario(catalogo_tmp, validador, tmp_path):
    esc = _escenario(tmp_path)
    otro = tmp_path / "otro"
    otro.mkdir()
    vecino = _escenario(otro) / "escenario.md"
    ficha = catalogo_tmp.obtener("selector-estado").ruta
    anterior = vecino.read_bytes(), ficha.read_bytes()
    for ts, valor in [("20261127-100000", "OFF"), ("20261127-100001", "ON")]:
        pedido = [{"objetivo": "componente.selector-estado.estado_inicial", "despues": valor}]
        p = _peticion(esc, catalogo_tmp, validador, json.dumps(pedido), ts=ts)
        if valor == "ON":
            assert p.datos["cambios"][0]["antes"] == "OFF"
        peticiones.aprobar(p.ruta_fichero)
        assert peticiones.aplicar_peticion(esc, catalogo_tmp, validador, p.ruta_fichero).ok
    datos, _ = separar_frontmatter((esc / "escenario.md").read_text())
    assert [o["valor"] for o in datos["overrides"]] == ["ON"]
    assert (vecino.read_bytes(), ficha.read_bytes()) == anterior
