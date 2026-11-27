"""El validador: la puerta entre estados.

Comprueba (1) que un objeto cumple su JSON Schema y (2) que un texto no filtra
datos personales ni terminos de diagnostico (RGPD / AI Act). El armazon deja
preparadas las comprobaciones de pasos criticos y `editable_por`, que ejercitara
el paso `ensamblar` / `chat_formador`; aqui se implementan esquema y privacidad,
que es lo que necesita la rebanada de `mapear`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import jsonschema

# Patrones de datos personales que nunca deben aparecer en un artefacto.
_PATRONES_PII: dict[str, re.Pattern] = {
    "correo": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "dni": re.compile(r"\b\d{8}[A-Za-z]\b"),
    "nie": re.compile(r"\b[XYZxyz]\d{7}[A-Za-z]\b"),
    "telefono": re.compile(r"\b(?:\+34[\s-]?)?\d{9}\b"),
}

# Terminos de diagnostico prohibidos. Adaptar sin diagnosticar: la accesibilidad
# se guarda como necesidad declarada (subtitulos, modo sentado), nunca asi.
_TERMINOS_DIAGNOSTICO = (
    "tdah",
    "autis",
    "dislex",
    "ansiedad",
    "depresi",
    "diagnost",
    "diagnóst",
    "trastorno",
    "sindrome",
    "síndrome",
)


class Validador:
    def __init__(self, esquemas_dir: Path):
        self.esquemas_dir = Path(esquemas_dir)
        self._esquemas: dict[str, dict] = {}
        for ruta in self.esquemas_dir.glob("*.schema.json"):
            nombre = ruta.name.removesuffix(".schema.json")
            self._esquemas[nombre] = json.loads(ruta.read_text(encoding="utf-8"))

    # --- esquema ---

    def validar_esquema(self, tipo: str, datos: dict) -> list[str]:
        esquema = self._esquemas.get(tipo)
        if esquema is None:
            return [f"no hay esquema para el tipo '{tipo}'"]
        validador = jsonschema.Draft202012Validator(esquema)
        errores = sorted(validador.iter_errors(datos), key=lambda e: list(e.path))
        return [f"{'/'.join(map(str, e.path)) or '(raiz)'}: {e.message}" for e in errores]

    # --- privacidad ---

    def validar_privacidad(self, texto: str) -> list[str]:
        errores: list[str] = []
        for nombre, patron in _PATRONES_PII.items():
            if patron.search(texto):
                errores.append(f"posible dato personal ({nombre}) en el texto")
        bajo = texto.lower()
        for termino in _TERMINOS_DIAGNOSTICO:
            if termino in bajo:
                errores.append(f"termino de diagnostico prohibido: '{termino}'")
        return errores

    # --- pasos criticos ---

    def validar_pasos_criticos(self, escenario: dict, catalogo) -> list[str]:
        """Comprueba que cada bloque referenciado existe y conserva, en orden, los
        pasos marcados `critico: true` en su ficha del catalogo.

        En el Bucle 1 esto valida la integridad del escenario ensamblado. El orden
        declarado aqui es la linea base contra la que el Bucle 2 (chat_formador)
        comprobara que un ajuste del formador no quita ni reordena pasos criticos.
        """
        errores: list[str] = []
        for bloque_id in escenario.get("bloques", []):
            pieza = catalogo.obtener(bloque_id)
            if pieza is None:
                errores.append(f"bloque referenciado no existe en el catalogo: {bloque_id}")
                continue
            pasos = pieza.datos.get("pasos", [])
            criticos = [p.get("id") for p in pasos if p.get("critico")]
            if not criticos:
                errores.append(f"el bloque '{bloque_id}' no declara ningun paso critico")
        return errores

    def editable_por_de(self, catalogo, componente_id: str, parametro: str) -> str | None:
        """Quien puede editar un parametro de una pieza: 'formador', 'virtualware'
        o None si la pieza o el parametro no existen. Base de la clasificacion de
        peticiones del Bucle 2.
        """
        pieza = catalogo.obtener(componente_id)
        if pieza is None:
            return None
        for p in pieza.datos.get("parametros", []):
            if p.get("nombre") == parametro:
                return p.get("editable_por")
        return None

    def pasos_criticos_de(self, catalogo, bloque_id: str) -> list[str]:
        """Secuencia ordenada de ids de pasos criticos de un bloque (linea base)."""
        pieza = catalogo.obtener(bloque_id)
        if pieza is None:
            return []
        return [p.get("id") for p in pieza.datos.get("pasos", []) if p.get("critico")]

    def validar_condiciones_seguridad(self, escenario: dict, mapa_filas: list) -> list[str]:
        """Comprueba las precondiciones de seguridad contra el ORDEN del mapa.

        Cada condicion es 'la pieza requiere debe aparecer antes que antes_de'
        (p.ej. bloquear el rotor antes de tocar el generador). Si la accion
        protegida (antes_de) no esta en el escenario, la condicion no aplica.
        """
        condiciones = escenario.get("condiciones_seguridad", [])
        if not condiciones:
            return []
        if not mapa_filas:
            return ["hay condiciones de seguridad pero falta mapa.md para verificarlas"]

        # primer indice de paso en el que aparece cada pieza (pasos compuestos: una
        # pieza hereda la posicion de su paso)
        from forge.catalogo import piezas_de

        orden: dict[str, int] = {}
        for i, fila in enumerate(mapa_filas):
            for pz in piezas_de(fila):
                pieza = str(pz.get("pieza", ""))
                if pieza and pieza not in orden:
                    orden[pieza] = i

        errores: list[str] = []
        for c in condiciones:
            requiere, antes_de = c.get("requiere"), c.get("antes_de")
            if antes_de not in orden:
                continue  # la accion protegida no esta en este escenario
            if requiere not in orden or orden[requiere] >= orden[antes_de]:
                errores.append(
                    f"condicion de seguridad: '{requiere}' debe ir antes que '{antes_de}'"
                )
        return errores

    def validar_textos(self, textos: list, mapa_filas: list) -> list[str]:
        """Comprueba que cada paso tiene una instruccion util: no vacia ni trivial.
        Las pistas son opcionales; la instruccion no."""
        errores: list[str] = []
        if not mapa_filas:
            return ["falta mapa.md para comprobar cobertura y orden de textos"]
        if len(textos) != len(mapa_filas):
            errores.append(f"cobertura de textos incorrecta: {len(textos)} para {len(mapa_filas)} pasos")
        for i, fila in enumerate(mapa_filas):
            t = textos[i] if i < len(textos) and isinstance(textos[i], dict) else {}
            orden = t.get("orden", "?")
            paso_esperado = str(fila.get("paso", "")).strip()
            if orden != i + 1 or str(t.get("paso", "")).strip() != paso_esperado:
                errores.append(f"paso {i + 1}: textos fuera de orden o asociados a otro paso")
            instruccion = str(t.get("instruccion", "")).strip()
            if len(instruccion) < 8:
                errores.append(f"paso {orden}: la instruccion esta vacia o es demasiado corta")
            pistas = t.get("pistas", [])
            if not isinstance(pistas, list) or len(pistas) > 2 or any(not isinstance(p, str) or not p.strip() for p in pistas):
                errores.append(f"paso {orden}: las pistas deben ser hasta dos textos no vacios")
        return errores

    # --- entrada unica para el orquestador ---

    def validar(
        self,
        tipo: str,
        datos: dict | None = None,
        texto: str | None = None,
    ) -> list[str]:
        """Valida una salida de agente. Devuelve lista de errores (vacia = OK)."""
        errores: list[str] = []
        if datos is not None:
            errores += self.validar_esquema(tipo, datos)
        if texto is not None:
            errores += self.validar_privacidad(texto)
        return errores
