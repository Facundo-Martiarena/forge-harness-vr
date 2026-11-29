import json

from forge import cli
from forge.estados import Estado
from forge.modelo import ModeloFake

# Un unico fake sirve a toda la cadena segun el prompt de cada agente.
_MAPEO = json.dumps([
    {"paso": "EPI", "pieza": "bloque-epi"},
    {"paso": "Medir y marcar", "pieza": "medir-y-marcar"},
    {"paso": "Parar", "pieza": "selector-estado"},
])
_FICHA = json.dumps({"nivel": "N1", "titulo": "Pieza", "que_hace": "algo",
                     "parametros": [], "accesibilidad": ["una_mano"], "datos_que_registra": ["e"]})
_ENSAMBLADO = json.dumps({"niveles": ["guiado"], "accesibilidad": ["subtitulos", "mas_tiempo", "sin_destellos"],
                          "duracion_objetivo_min": 12,
                          "umbrales": {"errores_hasta_pista_1": 1, "errores_hasta_pista_2": 2,
                                       "factor_tiempo_experto": 1.5, "reintentos_maximos": 3},
                          "textos": [{"instruccion": f"Completa el paso {i} de forma segura.",
                                      "pistas": ["Revisa la indicacion del paso."]}
                                     for i in range(3)]})


def test_flujo_completo_avanza_hasta_validado(escenario_carpinteria, catalogo_tmp, validador, tmp_path):
    modelo = ModeloFake(respuestas={
        "Pasos del procedimiento": _MAPEO,
        "Pieza nueva a documentar": _FICHA,
        "Mapa de pasos y piezas": _ENSAMBLADO,
    })
    orq = cli.construir_orquestador(escenario_carpinteria, modelo, catalogo_tmp, validador, tmp_path / "memoria")
    orq.ejecutar_hasta_bloqueo()

    # Mapea piezas NUEVA => publicar bloquea; el flujo llega hasta validado.
    assert orq.estado() == Estado.VALIDADO
    assert (escenario_carpinteria / "course.spec.json").exists() is False
    assert (escenario_carpinteria / "revision.md").exists()


def test_run_sin_pasos_devuelve_error(tmp_path):
    vacio = tmp_path / "vacio"
    vacio.mkdir()
    assert cli.main(["run", str(vacio)]) == 2
