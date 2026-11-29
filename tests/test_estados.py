from forge.estados import (
    Estado,
    leer_estado,
    escribir_estado,
)

# El orden y las transiciones son dato: se prueban en tests/test_flujo.py.
# Aquí solo queda el vocabulario VR y la persistencia en disco.


def test_estado_por_defecto_es_borrador(tmp_path):
    # Escenario sin fichero de estado => borrador.
    assert leer_estado(tmp_path) is Estado.BORRADOR


def test_persistencia_de_estado(tmp_path):
    escribir_estado(tmp_path, Estado.MAPEADO)
    assert leer_estado(tmp_path) is Estado.MAPEADO
    assert (tmp_path / "estado.txt").read_text().strip() == "mapeado"


def test_escribir_estado_acepta_texto(tmp_path):
    # El orquestador avanza con estados como str; escribir_estado debe aceptarlo.
    escribir_estado(tmp_path, "mapeado")
    assert (tmp_path / "estado.txt").read_text().strip() == "mapeado"
