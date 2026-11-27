from forge import memoria


def test_guardar_crea_fichero_con_formato(tmp_path):
    ruta = memoria.guardar(
        tmp_path,
        tema="Decision de modelo",
        que="Modelo intercambiable",
        por_que="No acoplar agentes a un proveedor",
        donde="forge/modelo.py",
        aprendido="ModeloFake permite tests sin red",
        fecha="2026-11-27",
    )
    texto = ruta.read_text()
    assert "# Decision de modelo" in texto
    assert "## 2026-11-27" in texto
    assert "**Que:** Modelo intercambiable" in texto
    assert "**Aprendido:** ModeloFake permite tests sin red" in texto


def test_guardar_anade_segunda_entrada(tmp_path):
    memoria.guardar(tmp_path, "tema", "a", "b", "c", "d", fecha="2026-11-27")
    memoria.guardar(tmp_path, "tema", "e", "f", "g", "h", fecha="2026-11-28")
    texto = memoria.ruta_tema(tmp_path, "tema").read_text()
    assert texto.count("## 2026-11-2") == 2
    assert "**Que:** a" in texto and "**Que:** e" in texto


def test_listar_y_buscar(tmp_path):
    memoria.guardar(tmp_path, "modelo", "intercambiable", "x", "y", "z")
    memoria.guardar(tmp_path, "validador", "puerta entre estados", "x", "y", "z")
    assert memoria.listar(tmp_path) == ["modelo", "validador"]
    hits = memoria.buscar(tmp_path, "PUERTA")
    assert len(hits) == 1
    assert hits[0][0] == "validador"
