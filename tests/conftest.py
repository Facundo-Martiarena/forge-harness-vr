import shutil
from pathlib import Path

import pytest

from forge.catalogo import Catalogo
from forge.flujo import cargar_flujo
from forge.validador import Validador

RAIZ_REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def flujo_vr():
    """El flujo VR del 'Antes', cargado como dato (flujos/antes-vr.json)."""
    return cargar_flujo(RAIZ_REPO / "flujos" / "antes-vr.json")


@pytest.fixture
def catalogo():
    return Catalogo(RAIZ_REPO / "catalogo").cargar()


@pytest.fixture
def catalogo_tmp(tmp_path):
    """Copia del catalogo real en tmp, para tests que ESCRIBEN fichas nuevas."""
    destino = tmp_path / "catalogo"
    shutil.copytree(RAIZ_REPO / "catalogo", destino)
    return Catalogo(destino).cargar()


@pytest.fixture
def validador():
    return Validador(RAIZ_REPO / "esquemas")


@pytest.fixture
def escenario_carpinteria(tmp_path):
    """Copia pasos.md de carpinteria a un escenario temporal (estado = borrador)."""
    destino = tmp_path / "carpinteria-corte-basico"
    destino.mkdir()
    origen = RAIZ_REPO / "escenarios" / "carpinteria-corte-basico" / "pasos.md"
    shutil.copy(origen, destino / "pasos.md")
    return destino
