"""Interfaz comun para cualquier proveedor de IA. El modelo es intercambiable:
ningun agente debe acoplarse a un proveedor concreto.

- `ModeloFake`: determinista, sin red. Es el default para tests y para correr el
  harness sin credenciales.
- `ModeloAnthropic`: Claude. Importa el SDK de forma perezosa y lee
  `ANTHROPIC_API_KEY`, para que el harness no dependa de tenerlo instalado.
"""

from __future__ import annotations

import hashlib
import os
from abc import ABC, abstractmethod
from pathlib import Path


class Modelo(ABC):
    @abstractmethod
    def generar(self, prompt: str, *, sistema: str | None = None) -> str:
        """Devuelve texto a partir de un prompt (y un mensaje de sistema opcional)."""

    @property
    def id(self) -> str:
        """Identificador del proveedor/modelo para la traza (p.ej. 'fake')."""
        return "modelo"


class ModeloFake(Modelo):
    """Modelo programable para tests.

    Si alguna clave de `respuestas` aparece en el prompt, devuelve su valor; si no,
    devuelve `por_defecto` (o un eco del prompt). Registra las llamadas.
    """

    id = "fake"

    def __init__(self, respuestas: dict[str, str] | None = None, por_defecto: str = ""):
        self._respuestas = respuestas or {}
        self._por_defecto = por_defecto
        self.llamadas: list[str] = []

    def generar(self, prompt: str, *, sistema: str | None = None) -> str:
        self.llamadas.append(prompt)
        for clave, respuesta in self._respuestas.items():
            if clave in prompt:
                return respuesta
        return self._por_defecto or prompt


class ModeloAnthropic(Modelo):
    def __init__(self, modelo: str = "claude-opus-4-8", api_key: str | None = None, max_tokens: int = 4096):
        self._modelo = modelo
        self._api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        self._max_tokens = max_tokens

    @property
    def id(self) -> str:
        return self._modelo

    def generar(self, prompt: str, *, sistema: str | None = None) -> str:
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover - depende del entorno
            raise RuntimeError(
                "Instala el extra 'anthropic' para usar ModeloAnthropic"
            ) from exc
        cliente = anthropic.Anthropic(api_key=self._api_key)
        mensaje = cliente.messages.create(
            model=self._modelo,
            max_tokens=self._max_tokens,
            system=sistema or "",
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(
            bloque.text for bloque in mensaje.content if getattr(bloque, "type", None) == "text"
        )


class RespuestaPendiente(RuntimeError):
    """Se lanza cuando `ModeloManual` necesita que el que conduce responda un
    prompt. Lleva las rutas del prompt dejado y de la respuesta esperada."""

    def __init__(self, prompt: Path, respuesta: Path):
        self.prompt = prompt
        self.respuesta = respuesta
        super().__init__(
            f"respuesta pendiente: rellena '{respuesta}' con la respuesta al prompt "
            f"de '{prompt}' y vuelve a ejecutar"
        )


class ModeloManual(Modelo):
    """El que conduce (Claude o una persona) ES el modelo.

    En vez de llamar a una API, deja cada prompt en un fichero y lee la respuesta
    de otro. Si la respuesta aun no esta, corta con `RespuestaPendiente` indicando
    que fichero rellenar; al volver a ejecutar, el mismo prompt (misma clave) ya
    encuentra la respuesta y continua. Asi 'Claude es el modelo' de forma
    reanudable, sin red ni credenciales.
    """

    id = "manual"

    def __init__(self, carpeta: Path):
        self.carpeta = Path(carpeta)

    def generar(self, prompt: str, *, sistema: str | None = None) -> str:
        self.carpeta.mkdir(parents=True, exist_ok=True)
        clave = hashlib.sha1(f"{sistema or ''}\n{prompt}".encode("utf-8")).hexdigest()[:12]
        ruta_prompt = self.carpeta / f"{clave}.prompt.md"
        ruta_resp = self.carpeta / f"{clave}.respuesta.md"
        if not ruta_prompt.exists():
            cabecera = f"<!-- sistema: {sistema} -->\n\n" if sistema else ""
            ruta_prompt.write_text(cabecera + prompt, encoding="utf-8")
        if ruta_resp.exists():
            return ruta_resp.read_text(encoding="utf-8")
        raise RespuestaPendiente(ruta_prompt, ruta_resp)


class ModeloTrazado(Modelo):
    """Envuelve un modelo y registra cada llamada en la traza del escenario
    (id del modelo + hash del prompt, sin texto crudo). Delega el trabajo real."""

    def __init__(self, interno: Modelo, raiz: Path):
        self._interno = interno
        self._raiz = Path(raiz)

    @property
    def id(self) -> str:
        return self._interno.id

    def generar(self, prompt: str, *, sistema: str | None = None) -> str:
        from forge import traza

        traza.registrar(
            self._raiz,
            tipo="llamada_modelo",
            modelo=self._interno.id,
            prompt_sha=traza.hash_texto(prompt),
            sistema_sha=traza.hash_texto(sistema) if sistema else None,
        )
        return self._interno.generar(prompt, sistema=sistema)


def crear_modelo(nombre: str = "fake", **kwargs) -> Modelo:
    """Fabrica: `fake` (default), `anthropic` o `manual` (requiere `carpeta`)."""
    if nombre == "fake":
        return ModeloFake(**kwargs)
    if nombre == "anthropic":
        return ModeloAnthropic(**kwargs)
    if nombre == "manual":
        if "carpeta" not in kwargs:
            raise ValueError("ModeloManual necesita 'carpeta' (donde dejar prompts y leer respuestas)")
        return ModeloManual(**kwargs)
    raise ValueError(f"modelo desconocido: {nombre!r}")
