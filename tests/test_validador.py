from pathlib import Path

from forge.validador import Validador

ESQUEMAS = Path(__file__).resolve().parents[1] / "esquemas"


def _v():
    return Validador(ESQUEMAS)


def test_mapa_valido_no_tiene_errores():
    datos = {
        "total": 2,
        "cobertura": 0.5,
        "filas": [
            {"paso": "p1", "pieza": "selector-estado", "existe": True},
            {"paso": "p2", "pieza": "medir-y-marcar", "existe": False},
        ],
    }
    assert _v().validar("mapa", datos=datos) == []


def test_mapa_invalido_cobertura_fuera_de_rango():
    datos = {"total": 1, "cobertura": 2, "filas": []}
    errores = _v().validar("mapa", datos=datos)
    assert any("cobertura" in e for e in errores)


def test_privacidad_rechaza_correo_y_dni():
    errores = _v().validar_privacidad("contacto juan@ejemplo.com dni 12345678Z")
    assert any("correo" in e for e in errores)
    assert any("dni" in e for e in errores)


def test_privacidad_rechaza_termino_de_diagnostico():
    errores = _v().validar_privacidad("el alumno tiene un trastorno de atencion")
    assert any("diagnostico" in e for e in errores)


def test_privacidad_acepta_necesidad_declarada():
    # Accesibilidad como necesidad declarada, no como diagnostico.
    assert _v().validar_privacidad("activar subtitulos y modo sentado, mas tiempo") == []


def test_componente_requiere_campos():
    errores = _v().validar_esquema("componente", {"id": "x"})
    assert any("nivel" in e or "version" in e or "estado" in e for e in errores)


def test_pasos_criticos_bloque_valido(catalogo):
    assert _v().validar_pasos_criticos({"bloques": ["bloque-epi"]}, catalogo) == []


def test_pasos_criticos_bloque_inexistente(catalogo):
    errores = _v().validar_pasos_criticos({"bloques": ["no-existe"]}, catalogo)
    assert any("no existe" in e for e in errores)


def test_secuencia_critica_loto_en_orden(catalogo):
    criticos = _v().pasos_criticos_de(catalogo, "bloque-loto")
    assert criticos == [
        "desconectar",
        "bloquear_senalizar",
        "verificar_ausencia",
        "tierra_cortocircuito",
        "proteger_delimitar",
    ]


def test_condiciones_seguridad_segun_orden_del_mapa():
    v = _v()
    esc = {"condiciones_seguridad": [{"requiere": "a", "antes_de": "b"}]}
    assert v.validar_condiciones_seguridad(esc, [{"pieza": "a"}, {"pieza": "b"}]) == []
    assert v.validar_condiciones_seguridad(esc, [{"pieza": "b"}, {"pieza": "a"}])  # violada
    assert v.validar_condiciones_seguridad(esc, [{"pieza": "b"}])  # falta 'a' antes de 'b'
    assert v.validar_condiciones_seguridad(esc, [{"pieza": "a"}]) == []  # 'b' no esta: no aplica
    assert v.validar_condiciones_seguridad({}, []) == []  # sin condiciones


def test_validar_textos_rechaza_vacio_o_corto():
    v = _v()
    mapa = [{"paso": "A"}, {"paso": "B"}]
    assert v.validar_textos([
        {"orden": 1, "paso": "A", "instruccion": "Desconecta el generador y bloquea"},
        {"orden": 2, "paso": "B", "instruccion": "Comprueba el equipo de proteccion"},
    ], mapa) == []
    assert v.validar_textos([{"orden": 1, "paso": "A", "instruccion": ""}], mapa)
    assert v.validar_textos([
        {"orden": 1, "paso": "B", "instruccion": "Desconecta el generador y bloquea"},
        {"orden": 2, "paso": "A", "instruccion": "Comprueba el equipo de proteccion"},
    ], mapa)


def test_fichas_semilla_cumplen_el_esquema():
    from forge.catalogo import separar_frontmatter

    v = _v()
    raiz = Path(__file__).resolve().parents[1] / "catalogo" / "componentes"
    for ruta in raiz.glob("*.md"):
        datos, _ = separar_frontmatter(ruta.read_text())
        assert v.validar_esquema("componente", datos) == [], f"{ruta.name} no valida"
