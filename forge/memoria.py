"""Memoria persistente del proyecto: un registro en git.

Inspirada en la idea de Engram, pero acotada y sin servicios externos: un `.md`
por tema en `memoria/`, con entradas en el formato Que / Por que / Donde /
Aprendido. Se puede versionar, leer y buscar por texto simple.
"""

from __future__ import annotations

import re
import sqlite3
import hashlib
from contextlib import closing
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass
class Entrada:
    """Una anotacion dentro del fichero de un tema."""

    fecha: str
    que: str
    por_que: str
    donde: str
    aprendido: str

    def a_markdown(self) -> str:
        return (
            f"## {self.fecha}\n"
            f"- **Que:** {self.que}\n"
            f"- **Por que:** {self.por_que}\n"
            f"- **Donde:** {self.donde}\n"
            f"- **Aprendido:** {self.aprendido}\n"
        )


def _slug(tema: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", tema.lower()).strip("-")
    return base or "sin-tema"


def ruta_tema(raiz_memoria: Path, tema: str) -> Path:
    return Path(raiz_memoria) / f"{_slug(tema)}.md"


def guardar(
    raiz_memoria: Path,
    tema: str,
    que: str,
    por_que: str,
    donde: str,
    aprendido: str,
    fecha: str | None = None,
) -> Path:
    """Anade una entrada al fichero del tema (lo crea si no existe)."""
    raiz = Path(raiz_memoria)
    raiz.mkdir(parents=True, exist_ok=True)
    ruta = ruta_tema(raiz, tema)
    entrada = Entrada(
        fecha=fecha or date.today().isoformat(),
        que=que,
        por_que=por_que,
        donde=donde,
        aprendido=aprendido,
    )
    if ruta.exists():
        contenido = ruta.read_text(encoding="utf-8").rstrip() + "\n\n" + entrada.a_markdown()
    else:
        contenido = f"# {tema}\n\n" + entrada.a_markdown()
    ruta.write_text(contenido, encoding="utf-8")
    return ruta


def listar(raiz_memoria: Path) -> list[str]:
    """Nombres de fichero (sin extension) de todos los temas registrados."""
    raiz = Path(raiz_memoria)
    if not raiz.exists():
        return []
    return sorted(p.stem for p in raiz.glob("*.md"))


def buscar(raiz_memoria: Path, texto: str) -> list[tuple[str, str]]:
    """Busqueda por texto simple, sin dependencias.

    Devuelve pares (tema, linea_coincidente) para cada linea que contenga el
    texto (sin distinguir mayusculas). Es deliberadamente simple: suficiente para
    recuperar decisiones pasadas sin montar un indice ni embeddings.
    """
    raiz = Path(raiz_memoria)
    if not raiz.exists():
        return []
    aguja = texto.lower()
    resultados: list[tuple[str, str]] = []
    for ruta in sorted(raiz.glob("*.md")):
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            if aguja in linea.lower():
                resultados.append((ruta.stem, linea.strip()))
    return resultados


def antecedentes(raiz: Path, consulta: str, validador) -> list[str]:
    """Recupera hasta tres entradas de las notas actuales, por relevancia léxica."""
    ignorar = {"para", "como", "desde", "antes", "despues", "sobre", "pasos", "procedimiento"}
    palabras = [p for p in re.findall(r"[^\W_]{3,}", consulta.casefold()) if p not in ignorar]
    claves = list(dict.fromkeys(palabras))[:64]
    if not claves or not raiz.is_dir():
        return []

    with closing(sqlite3.connect(raiz / "indice.sqlite3")) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS fuentes (tema TEXT PRIMARY KEY, firma TEXT NOT NULL)")
        db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS entradas USING fts5(tema, texto)")
        db.execute("BEGIN IMMEDIATE")
        anteriores = dict(db.execute("SELECT tema, firma FROM fuentes"))
        for ruta in sorted(raiz.glob("*.md")):
            tema = ruta.stem
            contenido = ruta.read_text(encoding="utf-8")
            if validador.validar_privacidad(tema + "\n" + contenido):
                continue  # Si ya estaba indexada se retira abajo.
            firma = hashlib.sha256(contenido.encode()).hexdigest()
            if anteriores.pop(tema, None) == firma:
                continue
            db.execute("DELETE FROM entradas WHERE tema = ?", (tema,))
            bloques = re.split(r"(?m)^## ", contenido)[1:]
            db.executemany("INSERT INTO entradas VALUES (?, ?)",
                           ((tema, b.strip()) for b in bloques if b.strip()))
            db.execute("INSERT OR REPLACE INTO fuentes VALUES (?, ?)", (tema, firma))
        for tema in anteriores:
            db.execute("DELETE FROM fuentes WHERE tema = ?", (tema,))
            db.execute("DELETE FROM entradas WHERE tema = ?", (tema,))
        filas = db.execute(
            "SELECT tema, texto FROM entradas WHERE entradas MATCH ? ORDER BY rank, rowid DESC LIMIT 3",
            (" OR ".join(f'"{p}"' for p in claves),),
        )
        return [f"{tema}.md: {texto[:800]}" for tema, texto in filas]
