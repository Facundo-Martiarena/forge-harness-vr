import json

from forge.agentes.base import Contexto
from forge.agentes.publicar import AgentePublicar
from forge.catalogo import componer_frontmatter
from forge.estados import Estado, escribir_estado
from forge.modelo import ModeloFake
from forge.orquestador import Orquestador

# Escenario publicable: solo piezas estables con implementacion. Referencia
# bloque-loto para que sus componentes cuenten como criticos.
_ESCENARIO = {
    "id": "aerogenerador-demo",
    "version": "1.0.0",
    "creado_por": "virtualware",
    "bloques": ["bloque-loto"],
    "duracion_objetivo_min": 12,
    "niveles": ["guiado", "autonomo", "examen"],
    "accesibilidad": ["subtitulos", "mas_tiempo", "sin_destellos"],
    "cobertura_catalogo": 1.0,
    "componentes_nuevos": [],
    "horas_creacion": None,
}
_MAPA = {
    "escenario": "aerogenerador-demo",
    "total": 4,
    "cobertura": 1.0,
    "filas": [
        {"paso": "Leer orden de trabajo", "pieza": "orden-trabajo", "existe": True},
        {"paso": "Desconectar", "pieza": "selector-estado", "existe": True},
        {"paso": "Bloquear y senalizar", "pieza": "colocar-en-objetivo", "existe": True},
        {"paso": "Verificar ausencia de tension", "pieza": "instrumento-medida", "existe": True},
    ],
}


def _escenario(tmp_path, mapa=None):
    esc = tmp_path / "aerogenerador-demo"
    esc.mkdir()
    (esc / "escenario.md").write_text(componer_frontmatter(_ESCENARIO, "# Escenario\n"))
    (esc / "mapa.md").write_text(componer_frontmatter(mapa or _MAPA, "# Mapa\n"))
    textos = {"escenario": "aerogenerador-demo", "textos": [
        {"orden": i, "paso": fila["paso"], "instruccion": f"Completa con seguridad el paso {i} correctamente", "pistas": []}
        for i, fila in enumerate((mapa or _MAPA)["filas"], 1)
    ]}
    (esc / "textos.md").write_text(componer_frontmatter(textos, "# Textos\n"))
    return esc


def _ctx(esc, catalogo, validador):
    return Contexto(raiz=esc, modelo=ModeloFake(), catalogo=catalogo, validador=validador)


def test_exporta_course_spec_valido(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    res = AgentePublicar().ejecutar(_ctx(esc, catalogo, validador))

    assert res.ok and res.avanza is True
    course = res.artefactos[0].datos
    assert course["id"] == "aerogenerador-demo" and course["reglas"] == "rules.json"
    assert [p["orden"] for p in course["pasos"]] == [1, 2, 3, 4]
    # cada paso lleva sus componentes con el mapeo pieza -> clase Unity / step VIROO
    assert course["pasos"][1]["componentes"][0]["implementacion"]["unity"] == "HiTwoMate.Adaptive.LotoMachineState"
    # el course.spec cumple su esquema
    assert validador.validar("course", datos=course, texto=res.artefactos[0].contenido) == []


def test_marca_criticos_segun_el_bloque(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    course = AgentePublicar().ejecutar(_ctx(esc, catalogo, validador)).artefactos[0].datos
    por_pieza = {c["componente"]: c["critico"] for p in course["pasos"] for c in p["componentes"]}
    assert por_pieza["selector-estado"] is True       # paso critico de bloque-loto
    assert por_pieza["orden-trabajo"] is False          # no es parte del bloque critico


def test_no_publica_pieza_inexistente(catalogo, validador, tmp_path):
    mapa = {**_MAPA, "filas": [{"paso": "x", "pieza": "medir-y-marcar", "existe": False}]}
    esc = _escenario(tmp_path, mapa=mapa)
    res = AgentePublicar().ejecutar(_ctx(esc, catalogo, validador))
    assert res.avanza is False and "no existe" in res.mensaje


def test_no_publica_pieza_en_borrador(catalogo_tmp, validador, tmp_path):
    # Una pieza nueva, sin modelo 3D ni aprobacion, no es publicable.
    nueva = catalogo_tmp.raiz / "componentes" / "medir-y-marcar.md"
    nueva.write_text(componer_frontmatter(
        {"id": "medir-y-marcar", "nivel": "N1", "version": "1.0.0", "estado": "borrador"},
        "# Medir y marcar\n",
    ))
    catalogo_tmp.cargar()
    mapa = {**_MAPA, "filas": [{"paso": "Medir", "pieza": "medir-y-marcar", "existe": True}]}
    esc = _escenario(tmp_path, mapa=mapa)
    res = AgentePublicar().ejecutar(_ctx(esc, catalogo_tmp, validador))
    assert res.avanza is False and "borrador" in res.mensaje


def test_adjunta_textos_por_paso_si_existen(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    textos = {"escenario": "aerogenerador-demo", "textos": [
        {"orden": i, "paso": fila["paso"], "instruccion": "Lee la orden de trabajo con calma",
         "pistas": ["Mira las condiciones de viento"]}
        for i, fila in enumerate(_MAPA["filas"], 1)
    ]}
    (esc / "textos.md").write_text(componer_frontmatter(textos, "# T\n"))
    course = AgentePublicar().ejecutar(_ctx(esc, catalogo, validador)).artefactos[0].datos
    assert course["pasos"][0]["instruccion"] == "Lee la orden de trabajo con calma"
    assert course["pasos"][0]["pistas"] == ["Mira las condiciones de viento"]
    assert validador.validar("course", datos=course) == []


def test_orquestador_valida_a_publicado(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    escribir_estado(esc, Estado.VALIDADO)
    orq = Orquestador(esc, ModeloFake(), catalogo, validador,
                      {Estado.VALIDADO: AgentePublicar()}, tmp_path / "memoria")
    paso = orq.ejecutar_paso()

    assert paso.avanzo is True and orq.estado() is Estado.PUBLICADO
    course = json.loads((esc / "course.spec.json").read_text())
    assert len(course["pasos"]) == 4


def test_exporta_parametros_solo_en_pasos_de_la_pieza(catalogo, validador, tmp_path):
    esc = _escenario(tmp_path)
    override = {"componente": "selector-estado", "parametro": "estado_inicial", "valor": "OFF"}
    (esc / "escenario.md").write_text(componer_frontmatter({**_ESCENARIO, "overrides": [override]}, ""))
    pasos = AgentePublicar().ejecutar(_ctx(esc, catalogo, validador)).artefactos[0].datos["pasos"]
    comp = pasos[1]["componentes"][0]  # 'Desconectar' -> selector-estado
    assert comp["componente"] == "selector-estado"
    params = {p["nombre"]: p["valor"] for p in comp["parametros"]}
    assert params["estado_inicial"] == "OFF"      # el override gana sobre el por_defecto
    assert params["estados"] == ["ON", "OFF"]     # por_defecto exportado (no solo overrides)
