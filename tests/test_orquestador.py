import json
from pathlib import Path

from forge import memoria
from forge.agentes.ensamblar import AgenteEnsamblar
from forge.agentes.fichas import AgenteFichas
from forge.agentes.mapear import AgenteMapear
from forge.agentes.verificar import AgenteVerificar
from forge.estados import Estado, leer_estado
from forge.flujo import cargar_flujo
from forge.modelo import ModeloFake
from forge.orquestador import Orquestador

# El flujo VR, cargado como dato: es lo que antes estaba cableado en el orquestador.
_FLUJO = cargar_flujo(Path(__file__).resolve().parent.parent / "flujos" / "antes-vr.json")

# Mapeo canonico del caso carpinteria: 6 piezas existentes de 10 pasos => 0.6.
_MAPEO_CARPINTERIA = json.dumps(
    [
        {"paso": "Leer plano", "pieza": "orden-trabajo"},
        {"paso": "EPI", "pieza": "bloque-epi"},
        {"paso": "Medir y marcar", "pieza": "medir-y-marcar"},
        {"paso": "Revisar resguardo", "pieza": "inspeccion-previa"},
        {"paso": "Ajustar guia", "pieza": "instrumento-medida"},
        {"paso": "Cortar con empujador", "pieza": "avance-guiado-pieza"},
        {"paso": "Parar y esperar", "pieza": "selector-estado"},
        {"paso": "Comprobar medida", "pieza": "comprobacion-tolerancia"},
        {"paso": "Encolar", "pieza": "colocar-en-objetivo"},
        {"paso": "Desconectar", "pieza": "selector-estado"},
    ]
)


def _orq(escenario, catalogo, validador, modelo, memoria_dir, registro=None):
    return Orquestador(
        raiz_escenario=escenario,
        modelo=modelo,
        catalogo=catalogo,
        validador=validador,
        flujo=_FLUJO,
        registro=registro or {"mapear": AgenteMapear()},
        raiz_memoria=memoria_dir,
    )


def test_flujo_borrador_a_mapeado(escenario_carpinteria, catalogo, validador, tmp_path):
    modelo = ModeloFake(por_defecto=_MAPEO_CARPINTERIA)
    orq = _orq(escenario_carpinteria, catalogo, validador, modelo, tmp_path / "memoria")

    assert orq.estado() == Estado.BORRADOR
    paso = orq.ejecutar_paso()

    assert paso.avanzo is True
    assert paso.estado_despues == Estado.MAPEADO
    assert leer_estado(escenario_carpinteria) is Estado.MAPEADO

    mapa = (escenario_carpinteria / "mapa.md").read_text()
    assert "Cobertura del catalogo: **6/10 (60 %)**" in mapa
    assert "NUEVA" in mapa  # las piezas que no existen aparecen marcadas


def test_el_paso_queda_registrado_en_memoria(escenario_carpinteria, catalogo, validador, tmp_path):
    modelo = ModeloFake(por_defecto=_MAPEO_CARPINTERIA)
    mem = tmp_path / "memoria"
    _orq(escenario_carpinteria, catalogo, validador, modelo, mem).ejecutar_paso()

    hits = memoria.buscar(mem, "cobertura del catalogo")
    assert hits, "el avance deberia registrarse en memoria"


def test_privacidad_bloquea_el_avance(escenario_carpinteria, catalogo, validador, tmp_path):
    # El modelo mete un correo en una nota => el validador bloquea y no se avanza.
    respuesta = json.dumps(
        [{"paso": "p1", "pieza": "selector-estado", "nota": "avisar a juan@ejemplo.com"}]
    )
    modelo = ModeloFake(por_defecto=respuesta)
    orq = _orq(escenario_carpinteria, catalogo, validador, modelo, tmp_path / "memoria")

    paso = orq.ejecutar_paso()

    assert paso.avanzo is False
    assert any("correo" in e for e in paso.errores)
    assert orq.estado() == Estado.BORRADOR  # no avanzo
    assert not (escenario_carpinteria / "mapa.md").exists()  # no escribio nada


def test_cadena_completa_mapear_fichas_ensamblar(escenario_carpinteria, catalogo_tmp, validador, tmp_path):
    # Un unico ModeloFake sirve a los tres agentes segun el prompt que reciben.
    ficha = json.dumps(
        {"nivel": "N1", "titulo": "Pieza nueva", "que_hace": "El alumno hace algo.",
         "parametros": [], "accesibilidad": ["una_mano"], "datos_que_registra": ["evento"]}
    )
    ensamblado = json.dumps(
        {
            "niveles": ["guiado", "autonomo", "examen"],
            "accesibilidad": ["subtitulos", "mas_tiempo", "sin_destellos"],
            "duracion_objetivo_min": 12,
            "umbrales": {"errores_hasta_pista_1": 1, "errores_hasta_pista_2": 2,
                         "factor_tiempo_experto": 1.5, "reintentos_maximos": 3},
            "textos": [
                {"instruccion": f"Completa el paso {i} de forma segura.",
                 "pistas": ["Revisa la indicacion del paso."]}
                for i in range(10)
            ],
        }
    )
    modelo = ModeloFake(
        respuestas={
            "Pasos del procedimiento": _MAPEO_CARPINTERIA,  # mapear
            "Pieza nueva a documentar": ficha,              # fichas
            "Mapa de pasos y piezas": ensamblado,           # ensamblar
        }
    )
    orq = _orq(
        escenario_carpinteria, catalogo_tmp, validador, modelo, tmp_path / "memoria",
        registro={
            "mapear": AgenteMapear(),
            "fichas": AgenteFichas(),
            "ensamblar": AgenteEnsamblar(),
            "verificar": AgenteVerificar(),
        },
    )

    pasos = orq.ejecutar_hasta_bloqueo()

    assert [p.avanzo for p in pasos] == [True, True, True, True]
    assert orq.estado() == Estado.VALIDADO
    assert (escenario_carpinteria / "mapa.md").exists()
    assert (escenario_carpinteria / "rules.json").exists()
    assert "APROBADO" in (escenario_carpinteria / "revision.md").read_text()

    # fichas redacto las 4 piezas NUEVA en el catalogo temporal (estado borrador).
    nueva = catalogo_tmp.raiz / "componentes" / "medir-y-marcar.md"
    assert nueva.exists()
    assert "estado: borrador" in nueva.read_text()

    escenario = (escenario_carpinteria / "escenario.md").read_text()
    assert "cobertura_catalogo: 0.6" in escenario
    assert "bloque-epi" in escenario  # la unica pieza N3 presente


def test_estado_terminal_no_hace_nada(escenario_carpinteria, catalogo, validador, tmp_path):
    from forge.estados import escribir_estado

    escribir_estado(escenario_carpinteria, Estado.PUBLICADO)
    orq = _orq(escenario_carpinteria, catalogo, validador, ModeloFake(), tmp_path / "memoria")
    paso = orq.ejecutar_paso()
    assert paso.avanzo is False
