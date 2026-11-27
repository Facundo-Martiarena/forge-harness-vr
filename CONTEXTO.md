# CONTEXTO · forge-harness

> Fichero de contexto para seguir el proyecto desde el IDE, solo o con un agente de IA.
> Harness del "Antes" para formacion inmersiva en VR sobre VIROO (Virtualware).
> Última actualización: 27/11/2026.

---

## 1. El reto en una página

**Pregunta de diseño**
¿Cómo podríamos utilizar la IA para adaptar cada etapa del aprendizaje inmersivo en VR a las capacidades y ritmo de cada estudiante de formación profesional, creando experiencias seguras, equitativas, eficaces y memorables sin comprometer la escalabilidad?

**Cambio de paradigma:** el entorno se adapta al estudiante, y no al revés.

**Tres momentos de la formación**

| Momento | Qué pasa | Dónde está la IA |
|---|---|---|
| **Antes** | Se crea o ajusta el escenario y se caracteriza al grupo | **Aquí trabaja forge-harness**: agentes que ayudan a crear y ajustar escenarios |
| **Durante** | Sesión de 10–15 min en VIROO | Reglas explicables en la app (C#), **sin IA generativa en tiempo real** |
| **Después** | Resumen, datos para el formador, recomendación | Datos xAPI agregados; solo vuelven al Antes aprendizajes anónimos |

**Principios que no se negocian**
- **Adaptar sin diagnosticar.** Solo datos de desempeño (tiempos, errores, ayudas). Nada de emociones, salud ni rasgos psicológicos (AI Act art. 5; el uso educativo puede ser alto riesgo según el Anexo III).
- **Privacidad (RGPD).** Ni el repositorio ni los agentes ven datos personales. La accesibilidad se guarda como **necesidades declaradas y contadas** (subtítulos, modo sentado, una mano, más tiempo), nunca como diagnóstico.
- **La VR prepara, no certifica.** No sustituye la formación obligatoria del sector (por ejemplo, GWO en eólica).
- **Las personas deciden.** La IA propone; el validador comprueba; Virtualware o el formador aprueban.

---

## 2. Lo que sabemos de Virtualware y VIROO

- VIROO es su plataforma de VR. **No tiene IA propia** y se vende por licencias.
- No hay login de usuario. Solo existen los modos **guiado** y **no guiado**. El formador diseña la instrucción.
- VIROO registra el paso hecho, el tiempo por paso y algunos intentos, y lo exporta en CSV o Excel.
- El hardware y los mandos son lo que más disgusta a los usuarios.
- **VIROO Studio:** Unity 6000.0.60f1, `com.viroo.studio` 3.0.625 y Exercise Builder 3.0.16. Las piezas son `StepRunner`, `ProcessStep`, `ExecutionModeSelectionStep`, `WaitForTriggerStep`, `PlaceObjectStep`, `WaitForObjectInteractionStep`, `UpdateHelpScreenStep`, etc.
- Tenemos licencia de VIROO Studio durante 7 días y contacto con un técnico desarrollador.

**Preguntas pendientes para el técnico**
1. ¿Cómo se fija el modo guiado o no guiado por código?
2. ¿Hay eventos de inicio y fin de cada paso del StepRunner?
3. ¿Se puede actualizar la Help Screen desde código?
4. ¿Basta `XRSimpleInteractable` o hace falta `InteractableObject`?
5. ¿Se pueden cambiar textos y parámetros de un escenario publicado **sin recompilar**, leyendo un fichero? Es **clave para el chat del formador**.
6. ¿En qué lenguaje mantienen sus herramientas internas?
7. ¿Cuánto tardan hoy en crear un escenario desde cero? Es la línea base para medir la mejora.

---

## 3. Prototipo que ya existe (Unity, C#)

Paquete `HiTwoMate` (namespace `HiTwoMate.Adaptive`), con un escenario LOTO de cuadro eléctrico de 3 pasos. Se monta desde el menú **HiTwoMate ▸ Crear escena de prueba LOTO (sin VIROO)**.

| Componente | Qué hace | Pieza genérica del catálogo |
|---|---|---|
| `AdaptiveSessionManager` | Perfil → modo de entrada, flujo de pasos, cambio de modo, resumen | Núcleo: sesión adaptativa |
| `AdaptiveStep` | Paso con tiempo del experto, errores y pistas de nivel 1 y 2 | Núcleo: paso adaptativo |
| `HintPresenter` | Panel de pista con resaltado y flecha | Pedagógico: pista en dos niveles |
| `GhostDemonstrator` | Mano translúcida del experto, grabable | Pedagógico: gemelo del experto |
| `ErrorSimulator` + `DoorSafetyCheck` | Consecuencia simulada y rebobinado | Pedagógico: error con rebobinado y condición de seguridad |
| `SurpriseScenario` | Avería sorpresa con opciones | Pedagógico: escenario sorpresa |
| `LotoMachineState` | Seccionador ON/OFF, piloto, avería, bloqueo | Interacción: **selector de estado** |
| `SimpleDoor` | Puerta del cuadro | Interacción: **articulación** |
| `PadlockPlacement` | Candado en el seccionador | Interacción: **colocar en objetivo** |
| Comprobador | Lectura «0 V» | Interacción: **instrumento de medida** |
| `InteractionPoint` | Clic en escritorio o selección en VIROO | Interacción: punto de interacción |
| `SessionLogger` | `eventos.csv`, `pasos.csv`, `xapi.jsonl` | Núcleo: registro |
| `rules.json` | Umbrales de adaptación | Núcleo: reglas |

**Pendiente en el prototipo:** solo cubre 3 de las 5 reglas de oro del RD 614/2001. Faltan «poner a tierra y en cortocircuito» y «proteger y delimitar la zona».

---

## 4. Arquitectura del Antes (decisión actual)

### 4.1 Dos bucles

**Bucle 1 · Virtualware crea un escenario desde cero, ensamblando en vez de programarlo todo.** Solo Virtualware crea escenarios.

| Paso | Qué ocurre | Quién | Fichero |
|---|---|---|---|
| 1. Entender | Procedimiento real, objetivos, errores críticos, normativa | Virtualware + experto (la IA resume) | `brief.md` |
| 2. Descomponer | Acción, objeto y condición de seguridad de cada paso | Virtualware + IA | `pasos.md` |
| 3. Mapear | Cada paso → pieza del catálogo; marca huecos; calcula la cobertura | IA | `mapa.md` |
| 4. Construir lo que falta | Modelos 3D y piezas nuevas; la IA redacta la ficha | Virtualware | `catalogo/componentes/<nueva>.md` |
| 5. Ensamblar | Parámetros, niveles, sorpresas, accesibilidad | IA + Virtualware | `escenario.md` v1.0 |
| 6. Verificar y publicar | Validador + revisión; publicación en VIROO | Automático + Virtualware | `revision.md` |

**Bucle 2 · El formador ajusta su escenario desde un chat, con límites.**

| Paso | Qué ocurre |
|---|---|
| 1. Pedir | El formador escribe lo que quiere cambiar o pregunta por los datos del grupo |
| 2. Proponer | La IA muestra un «antes / después» **solo de los parámetros con `editable_por: formador`** |
| 3. Validar | Dentro de los límites, pasos críticos intactos, accesibilidad, privacidad |
| 4. Probar | Vista previa en VIROO (modo escritorio) |
| 5. Confirmar | Nueva versión (1.0 → 1.1) con entrada en `ajustes.md`; se puede deshacer |

| El formador **puede** | El formador **no puede** |
|---|---|
| Textos e instrucciones, pistas | Quitar o reordenar pasos críticos |
| Tiempos de referencia (con margen) | Crear objetos, máquinas o interacciones |
| Dificultad y sorpresas que ya existen en el catálogo | Cambiar parámetros `editable_por: virtualware` |
| Accesibilidad, idioma, vocabulario | Ver datos de un alumno o inferir emociones |
| Consultar datos agregados del grupo | — |

Lo que no puede hacer se convierte en una **petición a Virtualware** (`peticiones/`), que vuelve al Bucle 1.

### 4.2 Catálogo de componentes (5 niveles)

| Nivel | Qué es | Ejemplos |
|---|---|---|
| N4 · Plantilla de escenario | Entorno + máquina + bloques | Mantenimiento de aerogenerador, taller de carpintería |
| N3 · Bloque de procedimiento | Secuencia reutilizable | LOTO (5 reglas de oro), colocación de EPI |
| N2 · Pedagógico | Cómo se aprende en un paso | Pista en dos niveles, gemelo del experto, error con rebobinado, escenario sorpresa, condición de seguridad, modo examen, orden de trabajo, inspección previa, comprobación de tolerancia |
| N1 · Interacción | Qué hace el alumno con un objeto | Selector de estado, articulación, colocar en objetivo, instrumento de medida, punto de interacción, medir y marcar, avance guiado de pieza |
| N0 · Núcleo | Siempre presente | Sesión adaptativa, paso adaptativo, reglas, registro xAPI, resumen |

### 4.3 Formatos de ficha

**Componente (N0–N2)**: `catalogo/componentes/<id>.md`

```markdown
---
id: selector-estado
nivel: N1
version: 1.0.0
estado: estable            # borrador | estable | obsoleto
depende_de: [punto-interaccion]
implementacion:
  unity: HiTwoMate.Adaptive.SelectorEstado
  viroo: WaitForObjectInteractionStep + XRSimpleInteractable
parametros:
  - {nombre: estados, tipo: lista, por_defecto: [ON, OFF], editable_por: virtualware}
  - {nombre: estado_inicial, tipo: texto, por_defecto: ON, editable_por: virtualware}
  - {nombre: puede_averiarse, tipo: booleano, por_defecto: false, editable_por: formador}
  - {nombre: etiqueta_visible, tipo: texto, editable_por: formador}
eventos: [al_cambiar_estado, al_intentar_averiado, al_intentar_bloqueado]
acciones: [alternar, fijar_estado, averiar, bloquear, desbloquear]
accesibilidad: [una_mano, modo_sentado]
datos_que_registra: [cambio_estado, intento_bloqueado]   # nunca datos personales
pruebas: [cambia de estado, no cambia si está bloqueado, avisa si está averiado]
usado_en: []
---
# Selector de estado
Qué hace, cuándo usarlo, cuándo no y un ejemplo.
```

**Bloque (N3)**: `catalogo/bloques/<id>.md`

```markdown
---
id: bloque-loto
nivel: N3
version: 1.0.0
normativa: [RD 614/2001, Anexo II.A.1]
pasos:
  - {id: desconectar, componente: selector-estado, critico: true}
  - {id: bloquear_senalizar, componente: colocar-en-objetivo, critico: true}
  - {id: verificar_ausencia, componente: instrumento-medida, critico: true}
  - {id: tierra_cortocircuito, componente: colocar-en-objetivo, critico: true}
  - {id: proteger_delimitar, componente: colocar-en-objetivo, critico: true}
modos: [normal, reposicion]     # reposición = orden inverso
pedagogia_por_defecto: [pista-dos-niveles, error-con-rebobinado, gemelo-experto]
---
```

**Escenario (N4)**: `escenarios/<id>/escenario.md`

```markdown
---
id: aerogenerador-escobillas
version: 1.0.0
creado_por: virtualware
bloques: [bloque-epi, bloque-loto]
duracion_objetivo_min: 12
niveles: [guiado, autonomo, examen]
accesibilidad: [subtitulos, mas_tiempo, sin_destellos]
cobertura_catalogo: null      # se calcula en el paso 3 (mapear)
componentes_nuevos: []
horas_creacion: null
---
```

**Ajuste del formador**: entrada en `escenarios/<id>/ajustes.md`

```markdown
## 2026-12-02 · v1.1 · formador
Pidió: …
Cambió: <paso>.<parametro>
Antes: … / Después: …
Validación: OK
```

### 4.4 Métricas («tardamos menos»)
En cada escenario se anotan la **cobertura del catálogo** (que debe subir), los **componentes nuevos** (que deben bajar) y las **horas de creación** (que deben bajar).

---

## 5. Decisiones técnicas del harness

- **No dependemos de gentle-ai ni de Engram.** Tomamos sus ideas y las implementamos nosotros:
  - El **estado en disco decide el siguiente paso**, no el modelo.
  - Las **skills son prompts versionados**: un `.md` por tarea con entrada, pasos, salida y verificación.
  - La **memoria es un registro en git**: un fichero por tema con el formato *Qué / Por qué / Dónde / Aprendido*.
  - Un **`AGENTS.md`** con las reglas para cualquier agente.
  - **Revisión obligatoria:** validador + aprobación humana (rama protegida o CI).
- **Lenguajes:**
  - **Python** para el harness (orquestador, agentes, validador, catálogo).
  - **C#** para todo lo que corre en Unity y VIROO.
  - **TypeScript** para la interfaz web del chat del formador (más adelante).
- **El contrato entre el harness y Unity son ficheros:** `escenario.md`, `course.spec.json` y `rules.json`, validados con JSON Schema. Cualquiera de los dos lados puede cambiar de lenguaje sin romper el otro.
- **Modelo agéntico:**
  - **El código decide el flujo.** En cada paso actúa un agente con **una sola tarea** y herramientas limitadas (leer el catálogo, escribir un fichero concreto, ejecutar el validador).
  - **El validador comprueba la salida** antes de avanzar.
  - **El modelo de IA es intercambiable** (`forge/modelo.py`).
  - No hay agentes que hablen entre sí.

---

## 6. Estructura del proyecto

```
forge-harness/
├─ pyproject.toml               dependencias: pyyaml, jsonschema (+ pytest)
├─ README.md
├─ AGENTS.md                    reglas para cualquier agente que trabaje aquí
├─ CONTEXTO.md                  este fichero
├─ forge/
│  ├─ estados.py                borrador → mapeado → fichado → ensamblado → validado → publicado
│  ├─ orquestador.py            ejecuta el paso que toca y llama al agente de ese paso
│  ├─ modelo.py                 interfaz común para cualquier proveedor de IA
│  ├─ agentes/
│  │  ├─ mapear.py              pasos → piezas del catálogo, huecos y cobertura
│  │  ├─ fichas.py              redacta la ficha .md de una pieza nueva
│  │  ├─ ensamblar.py           genera escenario.md y rules.json
│  │  └─ chat_formador.py       propone cambios solo en parámetros editables
│  ├─ prompts/                  skills: un .md por tarea
│  ├─ validador.py              esquemas, pasos críticos, accesibilidad, privacidad
│  ├─ catalogo.py               leer y buscar en catalogo/
│  └─ mcp_catalogo.py           (más adelante) el catálogo como servidor MCP
├─ esquemas/                    JSON Schema: componente, bloque, escenario, rules
├─ catalogo/
│  ├─ componentes/
│  ├─ bloques/
│  └─ plantillas/
├─ escenarios/
│  ├─ aerogenerador-escobillas/
│  └─ carpinteria-corte-basico/
├─ peticiones/
├─ memoria/                     registro de decisiones (un .md por tema)
└─ tests/
```

**Qué tiene que comprobar el validador (mínimo)**
- Las fichas y escenarios cumplen su JSON Schema.
- Cada paso crítico del bloque sigue presente y en orden (por ejemplo, las 5 reglas de oro).
- Ningún cambio del formador toca un parámetro `editable_por: virtualware` ni se sale de sus márgenes.
- Accesibilidad mínima: `subtitulos`, `mas_tiempo` y `sin_destellos`.
- Privacidad: rechaza correos, DNI/NIE, teléfonos y términos de diagnóstico.

---

## 7. Casos de uso de referencia

### Caso A · Aerogenerador (dominio conocido)
- **Tarea:** bloquear el rotor y dejar sin tensión el generador para cambiar las escobillas.
- **FP:** Técnico Superior en Energías Renovables (RD 385/2011).
- **Normas:** RD 614/2001 y NTP 1022–1024 del INSST. Formación GWO en el sector.

| # | Paso | Pieza | ¿Existe? |
|---|---|---|---|
| 1 | Orden de trabajo y condiciones de viento | Orden de trabajo (N2) | **Nueva** |
| 2 | EPI y anclaje del arnés | Bloque EPI + colocar en objetivo + condición | Sí |
| 3 | Parar la turbina (modo mantenimiento) | Selector de estado | Sí |
| 4 | Freno + pasador de bloqueo del rotor | Selector + colocar + condición | Sí |
| 5 | Desconectar, bloquear y señalizar el generador | Bloque LOTO | Sí |
| 6 | Verificar ausencia de tensión | Instrumento de medida | Sí |
| 7 | Tierra y protección de partes próximas | Bloque LOTO | Sí |
| 8 | Cambiar escobillas | Colocar en objetivo | Sí |
| 9 | Reponer en orden inverso | Bloque LOTO (reposición) | Sí (parámetro nuevo) |

Cobertura estimada: **8/9 (~90 %)**. Domina el Bucle 2.

### Caso B · Carpintería básica (dominio desconocido)
- **Tarea:** cortar a medida con la sierra circular de mesa y montar una unión encolada.
- **FP:** Técnico en Carpintería y Mueble (RD 1128/2010).
- **Normas:** RD 1215/1997 (equipos de trabajo) y NTP 1157/1158 del INSST.

| # | Paso | Pieza | ¿Existe? |
|---|---|---|---|
| 1 | Leer plano y lista de piezas | Orden de trabajo | Sí (del caso A) |
| 2 | Gafas, protección auditiva, ropa ajustada | Bloque EPI | Sí |
| 3 | Medir y marcar | Medir y marcar (N1) | **Nueva** |
| 4 | Revisar resguardo, cuchilla divisora y disco | Inspección previa (N2) | **Nueva** |
| 5 | Ajustar guía y altura del disco | Instrumento de medida (valor objetivo) | Parcial |
| 6 | Cortar con empujador, manos fuera | Avance guiado de pieza (N1) + condición | **Nueva** |
| 7 | Parar y esperar a que el disco se detenga | Selector + condición | Sí |
| 8 | Comprobar la medida con el plano | Comprobación de tolerancia (N2) | **Nueva** |
| 9 | Encolar y apretar con sargentos | Colocar en objetivo | Sí |
| 10 | Desconectar y limpiar | Selector de estado | Sí |

Cobertura estimada: **5/10 (~50 %)**, con 4 piezas nuevas reutilizables en otros talleres. Domina el Bucle 1.

> Las coberturas son estimaciones para ilustrar el método, no mediciones.

### Actores
- **Virtualware:** producto, diseño instruccional, arte 3D y desarrollo VIROO. **Crea** escenarios (Bucle 1).
- **Centro FP:**
  - Formador: **ajusta** escenarios (Bucle 2) y aprueba versiones.
  - Alumnado.
  - Coordinación.
  - Protección de datos.
- **Industria:** el experto del sector **calibra y valida**; la empresa puede patrocinar o adoptar el escenario.
- **Normas y reguladores:** el validador las convierte en comprobaciones.
- **Sistema:** asistente de IA, catálogo, validador y app VIROO. **Propone y comprueba; no decide.**

---

## 8. Plan de implementación

1. [ ] Esquemas JSON (componente, bloque, escenario, rules) + `validador.py` + tests.
2. [ ] Fichas del catálogo a partir del prototipo (unos 12 componentes y los bloques LOTO y EPI).
3. [ ] Escenario del aerogenerador **hecho a mano**, como referencia.
4. [ ] `estados.py` + `orquestador.py` (sin IA todavía).
5. [ ] `modelo.py` + agente `mapear` + su prompt; probarlo con el caso de carpintería.
6. [ ] Agentes `fichas` y `ensamblar`.
7. [ ] `chat_formador` con 3 ajustes reales (pista, tiempo, accesibilidad) y su registro en `ajustes.md`.
8. [ ] Evaluación: agente solo frente a harness (validador + skills + memoria) sobre un escenario nuevo; medir cobertura, correcciones humanas y tiempo.

---

## 9. Documentos y artefactos del equipo
- PNG: `Arquitectura_Antes_Modular_HiTwoMate.png` (arquitectura actual) y `Arquitectura_Antes_HiTwoMate.png` (versión anterior)
- Paquete Unity: `HiTwoMate_Prototipo_VIROO.unitypackage`

## 10. Glosario
- **Bucle 1 / Bucle 2:** creación por Virtualware / ajuste por el formador.
- **Cobertura del catálogo:** porcentaje de pasos de un escenario resueltos con piezas que ya existían.
- **Pieza o componente:** unidad reutilizable con ficha `.md` (N0–N3).
- **Paso crítico:** paso de seguridad que nadie puede quitar desde el chat.
- **Condición de seguridad:** regla del tipo «la acción X exige el estado Y».
- **LOTO:** bloqueo y etiquetado (lockout/tagout).
- **Reglas de oro:** las 5 operaciones del RD 614/2001 para trabajar sin tensión.
- **Gemelo del experto:** mano translúcida que reproduce cómo hace el paso el formador.
