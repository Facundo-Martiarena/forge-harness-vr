# forge-harness

Harness del **"Antes"** de la formación inmersiva en VR: orquesta la **creación y
el ajuste de escenarios adaptativos** para VIROO, antes de la sesión.

- Contexto completo del reto y la arquitectura: [`CONTEXTO.md`](CONTEXTO.md).
- Reglas para cualquier agente (persona o IA) que trabaje aquí: [`AGENTS.md`](AGENTS.md).
- Flujo de cambios del formador (Bucle 2): [`docs/flujo-cambios-formador.md`](docs/flujo-cambios-formador.md).
- Integración con Unity / VIROO (contrato `course.spec.json`, StreamingAssets): [`docs/integracion-unity.md`](docs/integracion-unity.md).

> Este repo cubre solo el **"Antes"**. Durante la sesión en VIROO corren reglas
> explicables en C#, **sin IA generativa en tiempo real**.

---

## Preparar la carpeta de un curso

Para empezar un curso, copie la [plantilla](estandar/plantillas/curso) completa a un
directorio **nuevo**. El [ejemplo LOTO CE2](cursos/loto-ce2/curso.yaml) es un borrador
intencionadamente incompleto, no un procedimiento de trabajo.

```bash
cp -R estandar/plantillas/curso cursos/mi-curso
./venv/bin/python -m forge.revisar_curso cursos/mi-curso
```

Complete `id`, `titulo` y `estado` en `curso.yaml`. En cada ficha Markdown,
escriba el dato solicitado después de los dos puntos en la cabecera entre
`---`; el texto inferior orienta al autor y no cuenta como respuesta.
Deje el dato vacío si no hay fuente. Repita la consulta desde la raíz del repo.

| Dónde | Quién aporta o mantiene qué |
|---|---|
| [estandar/](estandar/) | El equipo mantenedor conserva los esquemas de autoría, ficheros base, políticas y rúbricas comunes. |
| [biblioteca/](biblioteca/) | Los responsables de dominio documentan recursos reutilizables y su procedencia; las referencias sin contrastar siguen en borrador. |
| [skills/](skills/) | El equipo mantenedor define cómo proponer o revisar documentos. La consulta local no ejecuta estas instrucciones. |
| `cursos/<id>/1_contexto` a `3_calibracion` | El formador aporta el perfil agregado, el entorno, los resultados, los criterios y los acuerdos de la sesión. |
| `cursos/<id>/4_diseno` | El equipo de diseño relaciona objetivos y fuentes con el formador. No sustituye el procedimiento autorizado. |
| `generado/escena/` y `aprobaciones/` del curso | La primera carpeta reserva espacio para productos posteriores; la segunda, para decisiones reales del formador o Virtualware según su ámbito. Los marcadores vacíos no son entregables. |

**Interpretación:** el informe indica ruta y campo pendiente (salida `1`), o
ausencia de faltantes documentales (salida `0`). Solo lee fichas locales; no
comprueba la veracidad del texto, el cumplimiento normativo ni la preparación
para VR. No llama a un modelo, no genera productos y no cambia el estado del
harness. Los esquemas de autoría no reemplazan los contratos de `esquemas/`.

## Idea en una línea

El código decide el flujo; cada agente hace **una sola tarea**; el validador es la
**puerta** entre estados; la memoria es un **registro en git**. El modelo de IA
solo *propone*: las personas deciden.

## Cómo funciona

El estado de cada escenario vive en disco (`escenarios/<id>/estado.txt`) y es lo
que decide el siguiente paso. El orquestador ejecuta el agente de ese estado, pasa
su salida por el validador y **solo entonces** escribe los ficheros y avanza.

```
inicial ──entender──▶ borrador ──mapear──▶ mapeado ──fichas──▶ fichado ──ensamblar──▶ ensamblado ──verificar──▶ validado ──▶ publicado
```

El estado de arranque se infiere: si el directorio tiene `procedimiento.md` (crudo)
empieza en `inicial`; si ya tiene `pasos.md`, en `borrador`.

| Estado        | Agente       | Entrada                     | Salida                                       |
|---------------|--------------|-----------------------------|----------------------------------------------|
| `inicial`     | `entender`   | `procedimiento.md`          | `brief.md` + `pasos.md`                       |
| `borrador`    | `mapear`     | `pasos.md`                  | `mapa.md` (pasos → piezas + cobertura)       |
| `mapeado`     | `fichas`     | `mapa.md`                   | `catalogo/componentes/<nueva>.md` (borrador) |
| `fichado`     | `ensamblar`  | `mapa.md`                   | `escenario.md` + `rules.json`                |
| `ensamblado`  | `verificar`  | `escenario.md` + `rules.json` | `revision.md`; avanza a `validado` si pasa |
| `validado`    | `publicar`   | `escenario.md` + `mapa.md`  | `course.spec.json` (contrato Unity); → `publicado` |

`verificar` y `publicar` no llaman al modelo: son deterministas. `verificar`
valida (esquema, privacidad, pasos críticos y **condiciones de seguridad** —
precondiciones de orden, p. ej. bloquear antes de medir) y solo avanza si no hay
incidencias. Un paso del mapa puede ser **compuesto** (varias piezas, p. ej.
bloque EPI + colocar + condición); la cobertura de un paso es el promedio de sus
piezas, y una pieza **parcial** (existe pero necesita un parámetro nuevo) cuenta
como media.
`publicar` exporta el contrato `course.spec.json` para Unity/VIROO y solo publica
si todas las piezas están `estables` y con `implementacion`. Ver
[`docs/integracion-unity.md`](docs/integracion-unity.md).

Reparto de responsabilidad en cada agente: **el código fija lo determinista e
innegociable** (cobertura, `id`, `estado: borrador`, mínimo de accesibilidad…) y
**el modelo propone** lo de diseño (piezas candidatas, niveles, textos…), siempre
saneado por el código.

## Instalación

Requiere Python 3.11+.

```bash
python3 -m venv venv
./venv/bin/pip install -e .          # pyyaml + jsonschema
./venv/bin/pip install pytest        # para los tests
```

### ¿Cuándo hace falta `anthropic` + API key?

Solo cuando forge corre **desatendido** —sin agente ni persona en el loop: un
cron, CI, un batch—, porque entonces tiene que *pensar por su cuenta*:

```bash
./venv/bin/pip install -e ".[anthropic]"
export ANTHROPIC_API_KEY=...   # credencial PROPIA de forge, distinta de tu sesión de Claude
```

Cuando **Claude Code (o una persona) conduce**, el que conduce aporta las
propuestas y **no hace falta nada de esto**: forge y la sesión de Claude son
procesos distintos (forge no usa tu auth de la sesión), y además el que razona ya
está en el loop. El default es `ModeloFake` (offline, determinista).

Para ese caso hay un modo explícito: `forge run <esc> --modelo manual` deja cada
prompt en `<esc>/_consultas/*.prompt.md` y pausa; el que conduce escribe la
respuesta en el `*.respuesta.md` correspondiente y vuelve a ejecutar (reanudable).

## Instalar forge-harness en un proyecto y usarlo

forge-harness es un **harness de Python autocontenido**. Se **instala dentro del
proyecto** (por ejemplo, junto al proyecto Unity) y se usa ahí **ejecutándolo** —
no es un servicio ni un MCP: es correr Python. Si trabajás con Claude, le pedís
*"instalá forge-harness en este proyecto"* y, como tiene acceso al proyecto, hace
la instalación y después corre los comandos por vos en el mismo chat.

### Instalarlo en el proyecto

```bash
# dentro del proyecto (p.ej. junto al proyecto Unity)
git clone <repo> forge-harness        # o copiar la carpeta
cd forge-harness
python3 -m venv venv
./venv/bin/pip install -e .           # pyyaml + jsonschema
./venv/bin/pip install pytest         # para los tests
```

El extra `anthropic` + `ANTHROPIC_API_KEY` **solo** hace falta si forge va a correr
**desatendido** (ver *¿Cuándo hace falta `anthropic`?* arriba). Si lo conduce
Claude o una persona, el que conduce es el modelo y no se instala nada extra.

### Usarlo

- Preparar / revisar un curso:
  `./venv/bin/python -m forge.revisar_curso cursos/mi-curso`
- **Correr el flujo completo de un solo comando** sobre un directorio con
  `pasos.md`: `./venv/bin/forge run escenarios/mi-escenario` (o
  `forge run … --modelo fake`). Lee el `.md`, cablea la cadena
  `mapear → fichas → ensamblar → verificar → publicar` y reporta el estado final.
- También vía la API de `forge.orquestador` (ver la sección *Uso*) o pidiéndoselo
  a Claude.
- Al **publicar**, el harness deja `course.spec.json` + `rules.json`; esos dos se
  copian a `Assets/StreamingAssets/<escenario>/` del proyecto Unity, donde los lee
  el loader (ver [`docs/integracion-unity.md`](docs/integracion-unity.md) y
  [`unity/`](unity/)).

### Cómo saber si forge se instaló bien

1. **Importa:** `./venv/bin/python -c "import forge; print('ok')"` imprime `ok`.
2. **Tests en verde:** `./venv/bin/python -m pytest` pasa toda la suite (offline).
3. **Corre un comando real:** `./venv/bin/python -m forge.revisar_curso <un-curso>`
   devuelve su informe.

Si los tres funcionan, forge quedó bien instalado en el proyecto.

## Uso

Por defecto el harness corre con `ModeloFake` (determinista, sin red). Ejemplo
mínimo de la cadena completa sobre un escenario:

```python
from pathlib import Path
from forge.catalogo import Catalogo
from forge.validador import Validador
from forge.modelo import crear_modelo           # 'fake' (default) o 'anthropic'
from forge.estados import Estado
from forge.agentes.mapear import AgenteMapear
from forge.agentes.fichas import AgenteFichas
from forge.agentes.ensamblar import AgenteEnsamblar
from forge.agentes.verificar import AgenteVerificar
from forge.orquestador import Orquestador

raiz = Path(".")
orq = Orquestador(
    raiz_escenario=raiz / "escenarios" / "carpinteria-corte-basico",
    modelo=crear_modelo("anthropic"),           # o "fake"
    catalogo=Catalogo(raiz / "catalogo").cargar(),
    validador=Validador(raiz / "esquemas"),
    agentes={
        Estado.BORRADOR:   AgenteMapear(),
        Estado.MAPEADO:    AgenteFichas(),
        Estado.FICHADO:    AgenteEnsamblar(),
        Estado.ENSAMBLADO: AgenteVerificar(),
    },
    raiz_memoria=raiz / "memoria",
)

for paso in orq.ejecutar_hasta_bloqueo():
    print(f"{paso.estado_antes.value} -> {paso.estado_despues.value}  (avanzo={paso.avanzo})")
```

El modelo es intercambiable (`forge/modelo.py`): ningún agente se acopla a un
proveedor concreto.

## Tests

```bash
./venv/bin/python -m pytest
```

Toda la suite corre **offline** con `ModeloFake` (determinista). Los tests que
escriben fichas usan una copia temporal del catálogo para no tocar el repo.

## Transparencia y efectos

El harness es **transparente** (estado y artefactos en disco, prompts y memoria
versionados, sin procesos en segundo plano) pero **no es de huella cero**: escribe
ficheros, puede ampliar el catálogo compartido y, en modo IA real, hace llamadas
de red con coste. El humano solo interviene cuando el validador bloquea o cuando
hay una decisión que le corresponde. El contrato completo está en
[`AGENTS.md`](AGENTS.md#transparencia-y-efectos).

## Estructura

```
forge/
  estados.py        máquina de estados en disco
  orquestador.py    ejecuta el paso que toca; valida y solo entonces avanza
  modelo.py         interfaz de IA intercambiable (ModeloFake / ModeloAnthropic)
  validador.py      puerta: JSON Schema + privacidad (PII / diagnóstico)
  catalogo.py       lectura y búsqueda del catálogo de piezas
  memoria.py        registro .md por tema (Qué / Por qué / Dónde / Aprendido)
  agentes/          entender, mapear, fichas, ensamblar, verificar, publicar (uno por tarea)
  peticiones.py     Bucle 2: tramitar/aprobar/aplicar peticiones del formador
  prompts/          skills: un .md versionado por agente
esquemas/           JSON Schema: componente, bloque, escenario, rules, mapa, peticion, course
catalogo/           componentes/ y bloques/ (fichas .md con frontmatter)
escenarios/         un directorio por escenario (pasos.md, estado.txt, salidas)
memoria/            registro de decisiones del harness
tests/              suite offline
```

## Estado del proyecto

**Bucle 1 completo** `borrador → … → publicado` (`mapear` → `fichas` →
`ensamblar` → `verificar` → `publicar`), con validador (esquema, privacidad y
pasos críticos), modelo intercambiable, memoria y el contrato `course.spec.json`
para Unity/VIROO. **Bucle 2:** capturar/clasificar peticiones del formador y
aplicar la ruta auto (version bump + `ajustes.md`) con gate de Virtualware.
**Pendiente:** aplicar la ruta vw real (overrides de componente y creación de
piezas nuevas enrutadas al Bucle 1) y el loader C# del lado Unity. Ver el plan en
[`CONTEXTO.md`](CONTEXTO.md) §8 y [`docs/integracion-unity.md`](docs/integracion-unity.md).

### Memoria al preparar un escenario

Guarda las decisiones compartidas en `memoria/*.md`, con el formato de
`forge.memoria.guardar`. Al mapear otro procedimiento, el harness busca palabras
de sus pasos y presenta al modelo hasta tres entradas relacionadas, con el
nombre de la nota de origen. Los mapeos ya realizados también registran las
asociaciones entre pasos y piezas existentes. Son antecedentes, no aprobaciones.

La primera consulta crea `memoria/indice.sqlite3` si existe la carpeta de
notas. Las siguientes incorporan ediciones y eliminaciones. Las notas que no
superan el filtro de privacidad se excluyen. Solo se versionan los Markdown:
si se pierde el índice, la siguiente consulta lo reconstruye. Requiere SQLite
con FTS5 en el Python del harness; no requiere Engram ni un servidor.
