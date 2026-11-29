"""El cuestionario maestro es computable (`estandar/cuestionario.yaml`): 4 bloques,
16 preguntas, tres tipos de respuesta. Las respuestas se validan con JSON Schema."""

from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent


def test_cuestionario_maestro_tiene_4_bloques_y_16_preguntas():
    data = yaml.safe_load((RAIZ / "estandar" / "cuestionario.yaml").read_text(encoding="utf-8"))
    preguntas = data["preguntas"]
    assert len(preguntas) == 16
    assert {p["bloque"] for p in preguntas} == {"contexto", "aprendizaje", "calibracion", "diseno"}
    tipos = {p["tipo"] for p in preguntas}
    assert {"abierta", "opcion_multiple", "multiple_mas_abierta"} <= tipos
    # Toda pregunta de opción múltiple declara sus opciones.
    for p in preguntas:
        if p["tipo"] in ("opcion_multiple", "multiple_mas_abierta"):
            assert p.get("opciones"), f"la pregunta {p['id']} no declara opciones"


def test_respuesta_valida_pasa_el_esquema(validador):
    resp = {
        "cuestionario": "loto-ce2",
        "respuestas": [
            {"id": "c1", "valor": "TS Energías Renovables, nivel intermedio"},
            {"id": "c3", "valor": ["subtitulos", "mas_tiempo"]},
        ],
    }
    assert validador.validar_esquema("cuestionario", resp) == []


def test_respuesta_invalida_falla_el_esquema(validador):
    # valor vacío: respuesta sin contenido.
    resp = {"cuestionario": "x", "respuestas": [{"id": "c1", "valor": ""}]}
    assert validador.validar_esquema("cuestionario", resp) != []
