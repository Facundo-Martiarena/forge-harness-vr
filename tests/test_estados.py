from forge.estados import (
    Estado,
    siguiente,
    es_terminal,
    leer_estado,
    escribir_estado,
)


def test_orden_lineal():
    assert siguiente(Estado.INICIAL) is Estado.BORRADOR
    assert siguiente(Estado.BORRADOR) is Estado.MAPEADO
    assert siguiente(Estado.MAPEADO) is Estado.FICHADO
    assert siguiente(Estado.FICHADO) is Estado.ENSAMBLADO
    assert siguiente(Estado.PUBLICADO) is None


def test_terminal():
    assert es_terminal(Estado.PUBLICADO)
    assert not es_terminal(Estado.BORRADOR)


def test_estado_por_defecto_es_borrador(tmp_path):
    # Escenario sin fichero de estado => borrador.
    assert leer_estado(tmp_path) is Estado.BORRADOR


def test_persistencia_de_estado(tmp_path):
    escribir_estado(tmp_path, Estado.MAPEADO)
    assert leer_estado(tmp_path) is Estado.MAPEADO
    assert (tmp_path / "estado.txt").read_text().strip() == "mapeado"
