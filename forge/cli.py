"""CLI de forge: `forge run <directorio>`.

Lee un directorio de escenario que contiene `pasos.md` (la lista de pasos/
requerimientos) y corre el flujo completo del "Antes" hasta `publicado`:
`mapear -> fichas -> ensamblar -> verificar -> publicar`. Es la forma de un solo
comando de lo que antes habia que cablear a mano con el orquestador.

El catalogo, los esquemas y la memoria se resuelven desde la raiz del proyecto
(`--raiz`, por defecto el directorio actual). El modelo es intercambiable
(`--modelo`); por defecto `anthropic` (necesita `ANTHROPIC_API_KEY`), que es lo
que produce artefactos reales. `fake` solo sirve para pruebas internas.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from forge.agentes.ensamblar import AgenteEnsamblar
from forge.agentes.entender import AgenteEntender
from forge.agentes.fichas import AgenteFichas
from forge.agentes.mapear import AgenteMapear
from forge.agentes.publicar import AgentePublicar
from forge.agentes.verificar import AgenteVerificar
from forge.catalogo import Catalogo
from forge.estados import Estado
from forge.modelo import Modelo, RespuestaPendiente, crear_modelo
from forge.orquestador import Orquestador
from forge.validador import Validador


def construir_orquestador(raiz_escenario: Path, modelo: Modelo, catalogo: Catalogo,
                          validador: Validador, raiz_memoria: Path) -> Orquestador:
    """Cablea la cadena completa de agentes del Bucle 1."""
    return Orquestador(
        raiz_escenario, modelo, catalogo, validador,
        {
            Estado.INICIAL: AgenteEntender(),
            Estado.BORRADOR: AgenteMapear(),
            Estado.MAPEADO: AgenteFichas(),
            Estado.FICHADO: AgenteEnsamblar(),
            Estado.ENSAMBLADO: AgenteVerificar(),
            Estado.VALIDADO: AgentePublicar(),
        },
        raiz_memoria,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="forge", description="Orquesta el 'Antes' de un escenario VR.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("run", help="Corre el flujo completo sobre un directorio de escenario (con pasos.md).")
    pr.add_argument("escenario", type=Path, help="directorio del escenario (debe tener pasos.md)")
    pr.add_argument("--raiz", type=Path, default=Path.cwd(), help="raiz del proyecto (catalogo/esquemas/memoria)")
    pr.add_argument("--modelo", default="anthropic",
                    help="proveedor de IA: anthropic (def.), fake, o manual (el que conduce responde)")
    pr.add_argument("--catalogo", type=Path, help="sobreescribe el directorio de catalogo")
    pr.add_argument("--esquemas", type=Path, help="sobreescribe el directorio de esquemas")
    pr.add_argument("--memoria", type=Path, help="sobreescribe el directorio de memoria")
    args = parser.parse_args(argv)

    if args.cmd == "run":
        return _run(args)
    return 2


def _run(args) -> int:
    escenario: Path = args.escenario
    if not (escenario / "pasos.md").exists() and not (escenario / "procedimiento.md").exists():
        print(f"error: {escenario} necesita pasos.md (o procedimiento.md para 'entender')", file=sys.stderr)
        return 2

    catalogo = Catalogo(args.catalogo or args.raiz / "catalogo").cargar()
    validador = Validador(args.esquemas or args.raiz / "esquemas")
    memoria_dir = args.memoria or args.raiz / "memoria"
    # 'manual' = el que conduce es el modelo: deja prompts en <escenario>/_consultas.
    modelo = (crear_modelo("manual", carpeta=escenario / "_consultas")
              if args.modelo == "manual" else crear_modelo(args.modelo))

    orq = construir_orquestador(escenario, modelo, catalogo, validador, memoria_dir)
    print(f"escenario: {escenario.name} | estado inicial: {orq.estado().value}")
    try:
        pasos = orq.ejecutar_hasta_bloqueo()
    except RespuestaPendiente as exc:
        print(f"pausa (modelo manual): {exc}", file=sys.stderr)
        return 3
    except RuntimeError as exc:  # p.ej. ModeloAnthropic sin SDK/clave
        print(f"error ejecutando el flujo: {exc}", file=sys.stderr)
        return 2

    for paso in pasos:
        marca = "OK" if paso.avanzo else "BLOQUEADO"
        print(f"  [{marca}] {paso.estado_antes.value} -> {paso.estado_despues.value} via {paso.agente}")
        for e in paso.errores:
            print(f"      - {e}")

    final = orq.estado()
    print(f"estado final: {final.value}")
    return 0 if final is Estado.PUBLICADO else 1


if __name__ == "__main__":
    raise SystemExit(main())
