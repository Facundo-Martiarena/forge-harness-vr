import json

from forge.agentes.base import Contexto
from forge.agentes.peticion import AgentePeticion, clasificar
from forge.catalogo import componer_frontmatter
from forge.modelo import ModeloFake
from forge.peticiones import tramitar_peticion

_ESCENARIO = {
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


def _escenario(tmp_path):
    esc = tmp_path / "demo"
    esc.mkdir()
    (esc / "escenario.md").write_text(componer_frontmatter(_ESCENARIO, "# Escenario\n"))
    return esc


# --- clasificacion (el corazon del Bucle 2) ---

def test_clasifica_param_de_formador_como_auto(catalogo, validador):
    assert clasificar("escenario.duracion_objetivo_min", catalogo, validador) == ("auto", "formador")
    # etiqueta_visible de selector-estado es editable_por: formador
    assert clasificar("componente.selector-estado.etiqueta_visible", catalogo, validador) == ("auto", "formador")


def test_clasifica_param_de_virtualware_como_vw(catalogo, validador):
    # estado_inicial de selector-estado es editable_por: virtualware
    assert clasificar("componente.selector-estado.estado_inicial", catalogo, validador) == ("vw", "virtualware")


def test_clasifica_componente_nuevo_y_desconocido_como_vw(catalogo, validador):
    assert clasificar("nuevo_componente", catalogo, validador) == ("vw", None)
    assert clasificar("escenario.bloques", catalogo, validador) == ("vw", None)  # no es campo de formador


# --- agente + driver ---

def test_cambio_seguro_ruta_auto_sin_tocar_escenario(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    pedido = json.dumps([{"objetivo": "escenario.duracion_objetivo_min", "despues": 15, "motivo": "mas tiempo"}])
    res = tramitar_peticion(esc, ModeloFake(por_defecto=pedido), catalogo, validador,
                            "Dales un poco mas de tiempo", ts="20261127-000000")

    assert res.ok and res.ruta_global == "auto"
    assert res.datos["cambios"][0]["antes"] == 12 and res.datos["cambios"][0]["despues"] == 15
    assert (esc / "peticiones" / "demo-20261127-000000.md").exists()
    # no se toco el escenario
    assert "duracion_objetivo_min: 12" in (esc / "escenario.md").read_text()


def test_cambio_de_virtualware_escala_a_vw(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    pedido = json.dumps([{"objetivo": "componente.selector-estado.estado_inicial", "despues": "OFF"}])
    res = tramitar_peticion(esc, ModeloFake(por_defecto=pedido), catalogo, validador, "Que arranque apagado")
    assert res.ok and res.ruta_global == "vw"


def test_un_cambio_vw_hace_toda_la_peticion_vw(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    pedido = json.dumps([
        {"objetivo": "escenario.accesibilidad", "despues": ["subtitulos", "mas_tiempo", "sin_destellos", "una_mano"]},
        {"objetivo": "nuevo_componente", "despues": "un torno nuevo"},
    ])
    res = tramitar_peticion(esc, ModeloFake(por_defecto=pedido), catalogo, validador, "...")
    assert res.ruta_global == "vw"


def test_privacidad_bloquea_peticion_con_datos_personales(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    pedido = json.dumps([{"objetivo": "escenario.niveles", "despues": ["guiado"]}])
    res = tramitar_peticion(esc, ModeloFake(por_defecto=pedido), catalogo, validador,
                            "lo pide el alumno juan@ejemplo.com")
    assert not res.ok and any("correo" in e for e in res.errores)
    assert not (esc / "peticiones").exists()  # no escribio nada
