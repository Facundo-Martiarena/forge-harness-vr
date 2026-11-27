from forge import memoria
from forge.agentes.mapear import AgenteMapear
from forge.estados import Estado
from forge.modelo import ModeloFake
from forge.orquestador import Orquestador


def test_reconstruye_y_refleja_ediciones_y_borrados(tmp_path, validador):
    nota = memoria.guardar(tmp_path, "utillaje", "Elegir mordaza", "Sujetar", "taller", "apoyo doble")
    consulta = lambda: memoria.antecedentes(tmp_path, "montar mordaza", validador)
    assert "apoyo doble" in consulta()[0]
    (tmp_path / "indice.sqlite3").unlink()
    assert "apoyo doble" in consulta()[0]
    nota.write_text(nota.read_text().replace("doble", "simple"))
    assert "apoyo simple" in consulta()[0]
    nota.unlink()
    assert consulta() == []


def test_mapear_recibe_solo_antecedentes_pertinentes_y_publicables(tmp_path, catalogo, validador):
    raiz = tmp_path / "demo"
    raiz.mkdir()
    (raiz / "pasos.md").write_text("Montar mordaza")
    notas = tmp_path / "memoria"
    for tema, que in [("util", "Mordaza de apoyo doble"), ("otro", "Barniz de secado lento"),
                      ("privado", "Mordaza de prueba: ejemplo@example.org")]:
        memoria.guardar(notas, tema, que, "motivo", "taller", "observacion")
    modelo = ModeloFake(por_defecto='[{"paso":"Montar","pieza":"mordaza"}]')
    orq = Orquestador(raiz, modelo, catalogo, validador, {Estado.BORRADOR: AgenteMapear()}, notas)
    assert orq.ejecutar_paso().avanzo
    prompt, = modelo.llamadas
    assert "Mordaza de apoyo doble" in prompt
    assert "Barniz de secado lento" not in prompt and "ejemplo@example.org" not in prompt


def test_nota_editada_con_datos_privados_sale_del_indice(tmp_path, validador):
    nota = memoria.guardar(tmp_path, "taller", "Mordaza", "motivo", "taller", "apoyo")
    assert memoria.antecedentes(tmp_path, "mordaza", validador)
    nota.write_text(nota.read_text() + "ejemplo@example.org")
    assert memoria.antecedentes(tmp_path, "mordaza", validador) == []
