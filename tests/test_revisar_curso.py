import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
PLANTILLA = RAIZ / "estandar/plantillas/curso"
CAMPOS = {
    "1_contexto/grupo.md": "perfil",
    "1_contexto/entorno.md": "entorno",
    "2_aprendizaje/resultados.md": "resultado_observable",
    "2_aprendizaje/errores-criticos.md": "criterio_revision",
    "3_calibracion/sesion-formador.md": "acuerdo",
    "4_diseno/procedimiento.md": "fuente_interna",
    "4_diseno/escenarios.md": "objetivo",
}


def consultar(ruta):
    return subprocess.run(
        [sys.executable, "-m", "forge.revisar_curso", str(ruta)],
        cwd=RAIZ, capture_output=True, text=True, check=False,
    )


def test_plantilla_y_ejemplo_no_pasan():
    for ruta in (PLANTILLA, RAIZ / "cursos/loto-ce2"):
        informe = consultar(ruta)
        assert informe.returncode == 1
        for archivo, campo in CAMPOS.items():
            assert f"{archivo}: {campo}" in informe.stdout


def test_curso_con_datos_no_necesita_productos_ni_aprobaciones(tmp_path):
    curso = shutil.copytree(PLANTILLA, tmp_path / "prueba")
    (curso / "curso.yaml").write_text("id: prueba\ntitulo: Lectura de fichas\nestado: borrador\n")
    for archivo, campo in CAMPOS.items():
        ruta = curso / archivo
        ruta.write_text(ruta.read_text().replace(f"{campo}:\n", f"{campo}: Texto de prueba\n"))
    antes = {p: p.read_bytes() for p in curso.rglob("*") if p.is_file()}
    informe = consultar(curso)
    assert informe.returncode == 0, informe.stdout + informe.stderr
    assert "Sin faltantes documentales" in informe.stdout
    assert antes == {p: p.read_bytes() for p in curso.rglob("*") if p.is_file()}


@pytest.mark.parametrize("contenido", ["", "perfil: [", "---\nperfil: []\n---", "# Título solamente"])
def test_diagnosticos_sin_volcar_contenido(tmp_path, contenido):
    curso = shutil.copytree(PLANTILLA, tmp_path / "incompleto")
    (curso / "1_contexto/grupo.md").write_text(contenido)
    (curso / "4_diseno/escenarios.md").unlink()
    (curso / "curso.yaml").write_text("clave_reservada: [")
    informe = consultar(curso)
    assert informe.returncode == 1
    assert "1_contexto/grupo.md:" in informe.stdout
    assert "4_diseno/escenarios.md: falta el fichero" in informe.stdout
    assert "curso.yaml: YAML" in informe.stdout
    assert "clave_reservada" not in informe.stdout + informe.stderr
