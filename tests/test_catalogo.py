from pathlib import Path

from forge.catalogo import Catalogo, separar_frontmatter

RAIZ = Path(__file__).resolve().parents[1] / "catalogo"


def test_separar_frontmatter():
    datos, cuerpo = separar_frontmatter("---\nid: x\nnivel: N1\n---\n# Titulo\ntexto")
    assert datos == {"id": "x", "nivel": "N1"}
    assert cuerpo.startswith("# Titulo")


def test_carga_piezas_de_componentes_y_bloques():
    cat = Catalogo(RAIZ).cargar()
    assert cat.existe("selector-estado")
    assert cat.existe("bloque-epi")  # viene de catalogo/bloques/
    assert not cat.existe("pieza-inventada")


def test_resumen_para_prompt_incluye_titulo():
    cat = Catalogo(RAIZ).cargar()
    resumen = cat.resumen_para_prompt()
    assert "selector-estado (N1): Selector de estado" in resumen


def test_listar_por_nivel():
    cat = Catalogo(RAIZ).cargar()
    n3 = cat.listar(nivel="N3")
    assert [p.id for p in n3] == ["bloque-epi", "bloque-loto"]
