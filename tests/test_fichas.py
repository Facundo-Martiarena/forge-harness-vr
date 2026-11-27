import json

from forge.agentes.base import Contexto
from forge.agentes.fichas import AgenteFichas
from forge.catalogo import componer_frontmatter, separar_frontmatter
from forge.modelo import ModeloFake
from forge.validador import Validador

_MAPA = {
    "escenario": "demo",
    "total": 3,
    "cobertura": 0.3333,
    "filas": [
        {"paso": "EPI", "pieza": "bloque-epi", "existe": True},
        {"paso": "Medir y marcar", "pieza": "medir-y-marcar", "existe": False},
        {"paso": "Volver a medir", "pieza": "medir-y-marcar", "existe": False},  # duplicado
    ],
}

_PROPUESTA = json.dumps(
    {
        "nivel": "N1",
        "titulo": "Medir y marcar",
        "que_hace": "El alumno mide una cota y marca la linea de corte.",
        "parametros": [{"nombre": "tolerancia_cm", "editable_por": "formador"}],
        "accesibilidad": ["una_mano", "modo_sentado"],
        "datos_que_registra": ["medicion"],
    }
)


def _escenario_con_mapa(tmp_path):
    esc = tmp_path / "demo"
    esc.mkdir()
    (esc / "mapa.md").write_text(componer_frontmatter(_MAPA, "# Mapa\n"))
    return esc


def test_redacta_una_ficha_por_pieza_nueva_sin_duplicar(catalogo_tmp, tmp_path):
    esc = _escenario_con_mapa(tmp_path)
    ctx = Contexto(raiz=esc, modelo=ModeloFake(por_defecto=_PROPUESTA), catalogo=catalogo_tmp)
    res = AgenteFichas().ejecutar(ctx)

    assert res.ok
    assert len(res.artefactos) == 1  # pieza duplicada => una sola ficha
    art = res.artefactos[0]
    assert art.destino == "catalogo"
    assert art.nombre_fichero == "componentes/medir-y-marcar.md"


def test_el_codigo_fija_id_version_y_estado_borrador(catalogo_tmp, tmp_path):
    esc = _escenario_con_mapa(tmp_path)
    ctx = Contexto(raiz=esc, modelo=ModeloFake(por_defecto=_PROPUESTA), catalogo=catalogo_tmp)
    datos = AgenteFichas().ejecutar(ctx).artefactos[0].datos

    assert datos["id"] == "medir-y-marcar"
    assert datos["version"] == "1.0.0"
    assert datos["estado"] == "borrador"  # pendiente de 3D y revision humana


def test_la_ficha_cumple_el_esquema_componente(catalogo_tmp, tmp_path):
    esc = _escenario_con_mapa(tmp_path)
    ctx = Contexto(raiz=esc, modelo=ModeloFake(por_defecto=_PROPUESTA), catalogo=catalogo_tmp)
    art = AgenteFichas().ejecutar(ctx).artefactos[0]

    v = Validador(__import__("pathlib").Path(__file__).resolve().parents[1] / "esquemas")
    assert v.validar("componente", datos=art.datos, texto=art.contenido) == []
    # y el contenido vuelve a parsearse como frontmatter valido
    fm, _ = separar_frontmatter(art.contenido)
    assert fm["id"] == "medir-y-marcar"


def test_no_pisa_una_pieza_existente(catalogo_tmp, tmp_path):
    # Si el mapa marcase (por error) una pieza existente como nueva, no se redacta.
    mapa = {"escenario": "demo", "total": 1, "cobertura": 0.0,
            "filas": [{"paso": "x", "pieza": "selector-estado", "existe": False}]}
    esc = tmp_path / "demo"
    esc.mkdir()
    (esc / "mapa.md").write_text(componer_frontmatter(mapa, "# Mapa\n"))
    ctx = Contexto(raiz=esc, modelo=ModeloFake(por_defecto=_PROPUESTA), catalogo=catalogo_tmp)
    res = AgenteFichas().ejecutar(ctx)
    assert res.ok and res.artefactos == []


def test_sin_piezas_nuevas_no_hay_fichas(catalogo_tmp, tmp_path):
    mapa = {"escenario": "demo", "total": 1, "cobertura": 1.0,
            "filas": [{"paso": "x", "pieza": "selector-estado", "existe": True}]}
    esc = tmp_path / "demo"
    esc.mkdir()
    (esc / "mapa.md").write_text(componer_frontmatter(mapa, "# Mapa\n"))
    ctx = Contexto(raiz=esc, modelo=ModeloFake(por_defecto=_PROPUESTA), catalogo=catalogo_tmp)
    res = AgenteFichas().ejecutar(ctx)
    assert res.ok and res.artefactos == []
