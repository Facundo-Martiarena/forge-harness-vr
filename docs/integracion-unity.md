# Integración con Unity / VIROO

> Cómo un escenario producido por el harness (el "Antes") llega a una escena de
> VIROO. El harness y Unity no se hablan directamente: **el puente son ficheros**
> (CONTEXTO §5). Relacionado: [`CONTEXTO.md`](../CONTEXTO.md) §3 y §7.

## El contrato: dos ficheros

Al publicar un escenario (`validado → publicado`), el harness emite en
`escenarios/<X>/`:

- **`course.spec.json`** — el contrato que consume Unity. Secuencia ordenada de
  pasos; cada paso lleva su pieza, si es crítico, y el mapeo `implementacion`
  (qué clase de `HiTwoMate.Adaptive` y qué step de VIROO instancia esa pieza).
  Lo valida `esquemas/course.schema.json`.
- **`rules.json`** — umbrales de adaptación que lee `AdaptiveSessionManager`.

El puente pieza → Unity vive en la ficha de cada componente, en el campo
`implementacion`:

```yaml
implementacion:
  unity: HiTwoMate.Adaptive.LotoMachineState
  viroo: WaitForObjectInteractionStep + XRSimpleInteractable
```

### Puerta de publicación

`publicar` **solo exporta** si todas las piezas usadas existen, están
`estado: estable` y tienen `implementacion`. Una pieza nueva en `borrador` (sin
modelo 3D ni aprobación de Virtualware) **bloquea la publicación**, como debe ser:
no se publica un escenario con piezas a medio terminar.

## Dónde van los ficheros en Unity

Se copian a una carpeta **legible en runtime**:

```
Assets/StreamingAssets/<X>/course.spec.json
Assets/StreamingAssets/<X>/rules.json
```

**Por qué `StreamingAssets`:** es la carpeta de Unity cuyos ficheros se leen en
ejecución **sin recompilar**. Eso permite que una nueva versión de un escenario
(p. ej. un ajuste del formador, v1.0 → v1.1) se cargue reemplazando el fichero,
sin rebuild. Es exactamente la pregunta pendiente para el técnico de VIROO
(CONTEXTO §7, pregunta 5: *"¿se pueden cambiar textos y parámetros de un escenario
publicado sin recompilar, leyendo un fichero?"*). Si la respuesta es **sí**, este
enfoque file-driven funciona tal cual; si es **no**, habría que recompilar por
escenario (mucho más pesado) y el diseño cambia.

## Loader de referencia

En [`../unity/`](../unity/) hay un **loader C# de referencia** (`CourseLoader.cs`
+ `CourseModels.cs`), **no verificado** (escrito fuera de un proyecto Unity). Es
el punto de partida que el equipo de VIROO adapta a su API real. Ver
[`../unity/README.md`](../unity/README.md).

## Lo que falta del lado Unity (C#)

El harness entrega el contrato y el loader de referencia; el **loader real sobre
VIROO todavía no existe** (el prototipo hoy arma una escena LOTO fija por menú).
Se implementa una sola vez:

1. **`CourseLoader`** lee `course.spec.json` + `rules.json` desde `StreamingAssets`
   (`JsonUtility` o Newtonsoft).
2. **Registro pieza → clase:** por cada paso, según su `implementacion`, instancia
   el componente de `HiTwoMate.Adaptive` y lo encadena en el `StepRunner` de VIROO.
3. Setea **parámetros** y **textos** (Help Screen) desde el spec.
4. Pasa `rules.json` al **`AdaptiveSessionManager`** para la adaptación en vivo
   (pistas, tiempos).
5. El **`SessionLogger`** ya escribe `eventos.csv / pasos.csv / xapi.jsonl`.

## El camino completo para un proyecto X

```
Harness (Python)                         Unity / VIROO (C#)
──────────────────                       ──────────────────
escenarios/X/pasos.md
  mapear → fichas → ensamblar → verificar
  publicar  ─────────▶ course.spec.json ─┐
                        rules.json ───────┼─▶ StreamingAssets/X/
                                          │     CourseLoader arma la escena
                                          │     AdaptiveSessionManager adapta
                                          │     SessionLogger → xAPI
  (Después) xAPI anonimizado ◀────────────┘
  vuelve al "Antes" para la próxima versión
```

Un cambio del formador (Bucle 2) → nueva versión → se re-exporta `course.spec.json`
→ se reemplaza en `StreamingAssets/X/` → se recarga en VIROO (idealmente sin
recompilar).
