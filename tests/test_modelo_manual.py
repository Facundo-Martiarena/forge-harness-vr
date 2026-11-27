import pytest

from forge.modelo import ModeloManual, RespuestaPendiente, crear_modelo


def test_deja_el_prompt_y_corta_si_no_hay_respuesta(tmp_path):
    m = ModeloManual(tmp_path / "_consultas")
    with pytest.raises(RespuestaPendiente) as exc:
        m.generar("mapea estos pasos", sistema="eres un asistente")
    # dejo el prompt en disco para que lo responda quien conduce
    assert exc.value.prompt.exists()
    assert "mapea estos pasos" in exc.value.prompt.read_text()
    assert not exc.value.respuesta.exists()


def test_devuelve_la_respuesta_cuando_existe(tmp_path):
    m = ModeloManual(tmp_path / "_consultas")
    try:
        m.generar("prompt X")
    except RespuestaPendiente as e:
        e.respuesta.write_text("[]")  # el que conduce responde
    # al reintentar el MISMO prompt (misma clave), ya continua
    assert m.generar("prompt X") == "[]"


def test_prompts_distintos_claves_distintas(tmp_path):
    m = ModeloManual(tmp_path / "_consultas")
    for p in ("uno", "dos"):
        try:
            m.generar(p)
        except RespuestaPendiente:
            pass
    assert len(list((tmp_path / "_consultas").glob("*.prompt.md"))) == 2


def test_crear_modelo_manual_requiere_carpeta():
    with pytest.raises(ValueError):
        crear_modelo("manual")
