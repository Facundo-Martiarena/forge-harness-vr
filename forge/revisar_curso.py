"""Consulta local de faltantes en las fichas de autoría de un curso."""

import argparse
from pathlib import Path

import yaml


CAMPOS = {
    "curso.yaml": ("id", "titulo", "estado"),
    "1_contexto/grupo.md": ("perfil",),
    "1_contexto/entorno.md": ("entorno",),
    "2_aprendizaje/resultados.md": ("resultado_observable",),
    "2_aprendizaje/errores-criticos.md": ("criterio_revision",),
    "3_calibracion/sesion-formador.md": ("acuerdo",),
    "4_diseno/procedimiento.md": ("fuente_interna",),
    "4_diseno/escenarios.md": ("objetivo",),
}


class ErrorDeFicha(ValueError):
    """Diagnóstico documental que no incluye contenido del curso."""


def _leer_ficha(ruta: Path) -> dict:
    texto = ruta.read_text(encoding="utf-8")
    if ruta.suffix == ".md":
        lineas = texto.splitlines()
        if not lineas or lineas[0] != "---" or "---" not in lineas[1:]:
            raise ErrorDeFicha("falta la cabecera YAML delimitada por ---")
        texto = "\n".join(lineas[1:lineas.index("---", 1)])
    datos = yaml.safe_load(texto)
    if datos is None:
        return {}
    if not isinstance(datos, dict):
        raise ErrorDeFicha("se esperaba un mapa de campos YAML")
    return datos


def revisar_curso(raiz: Path) -> list[str]:
    """Devuelve rutas relativas y campos pendientes sin copiar valores al informe."""
    faltantes = []
    for archivo, campos in CAMPOS.items():
        try:
            datos = _leer_ficha(raiz / archivo)
        except FileNotFoundError:
            motivo = "falta el fichero"
        except (OSError, UnicodeError):
            motivo = "no se puede leer el fichero como texto UTF-8"
        except ErrorDeFicha as error:
            motivo = str(error)
        except (yaml.YAMLError, ValueError, OverflowError):
            motivo = "YAML no válido"
        else:
            for campo in campos:
                valor = datos.get(campo)
                if not isinstance(valor, str) or not valor.strip():
                    faltantes.append(f"{archivo}: {campo} (falta texto)")
            continue
        faltantes.append(f"{archivo}: {motivo}")
    return faltantes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("curso", type=Path, help="directorio que contiene curso.yaml")
    faltantes = revisar_curso(parser.parse_args().curso)
    if faltantes:
        print("Faltantes documentales:", *faltantes, sep="\n")
    else:
        print("Sin faltantes documentales.")
    print("Solo se comprueba la presencia de datos. No es aprobación ni validación VR.")
    return int(bool(faltantes))


if __name__ == "__main__":
    raise SystemExit(main())
