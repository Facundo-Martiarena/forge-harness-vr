# Flujo de cambios del formador (Bucle 2)

> Cómo se hacen cambios en un escenario a partir de peticiones del formador,
> cuando el producto se entrega de forma **abstracta** (el formador no ve las
> tripas del harness). Decisión de producto: **clasificar y escalar**.
> Relacionado: [`CONTEXTO.md`](../CONTEXTO.md) §4.1 (Bucle 2), [`AGENTS.md`](../AGENTS.md).

## El punto clave de la abstracción

Entregar abstracto al formador significa que **nunca ve las tripas**: ni
`editable_por`, ni ids de componentes, ni pasos críticos, ni esquemas, ni estados
internos. Él solo tiene **su escenario corriendo en VIROO + un chat**. Hace
cambios *hablando*, y el harness traduce, clasifica y versiona por debajo.

Por eso el diseño encaja: el **modelo traduce** el lenguaje natural y el **código
clasifica** con datos que el formador no necesita conocer.

El flujo tiene dos capas.

## Capa del formador (lo que él vive)

1. Abre el chat de su escenario y escribe natural: *"dales más tiempo", "la pista
   no se entiende", "que arranque apagado"*.
2. Ve una **vista previa en lenguaje claro** (antes / después), sin jerga.
3. El chat le dice el desenlace en simple:
   - **"Listo, apliqué el cambio — ahora es la v1.1"** (ruta auto), o
   - **"Esto lo tiene que revisar Virtualware, se lo mandé"**, y luego el estado
     (*en revisión → te preguntan algo → aprobado y aplicado / rechazado*).
4. Si Virtualware tiene dudas, al formador **le llega una pregunta en el mismo
   chat**; responde y sigue.
5. Cuando el cambio se aplica, **se re-publica la nueva versión a VIROO**
   (CONTEXTO §4.1 Bucle 2: *Probar → Confirmar*). Esa es la "entrega" de vuelta.

El formador **nunca** ve: `editable_por`, ids de piezas, pasos críticos, esquemas
ni estados internos.

## Capa del harness (lo que pasa debajo)

```
texto del formador
   │
   ▼
[peticion]  ← traduce a objetivos estructurados, CLASIFICA por editable_por,
   │          escribe peticion.md. NO toca el escenario.
   │
   ├─ ruta auto ─────────────▶ [aplicar] → v1.0→v1.1 + ajustes.md + verificar
   │                               └─ si verificar falla → se reclasifica como vw
   │
   └─ ruta vw ──▶ en_revision ──▶ Virtualware decide (humano; ve la peticion.md
                     │  ▲                │                 clasificada)
            (dudas)  ▼  │ (responde)     ├─ rechaza → rechazada (queda registrada)
                info_solicitada ◀formador│
                                          └─ aprueba → "crear" dispara [aplicar]:
                                               · parámetro  → version bump
                                               · componente → Bucle 1 (fichas →
                                                 mapear → ensamblar → verificar)
                                             → aplicada
```

Clasificación (la hace el código, no el modelo):

| Lo que pide el formador | Ruta |
|---|---|
| Parámetro `editable_por: formador` (texto, tiempo, accesibilidad…) | **auto** |
| Parámetro `editable_por: virtualware` | **vw** |
| Crear un componente que no existe | **vw** |
| Tocar un paso crítico | **vw** |
| Cualquier objetivo desconocido | **vw** (conservador) |

La **ruta global** de la petición es `vw` si *algún* cambio es `vw`; si no, `auto`.

## Invariante: el validador es la puerta

En **ambas** rutas, el validador comprueba la salida antes de escribir o avanzar.
Ni la aprobación de Virtualware salta `verificar`: VW aporta la **intención
humana**; el validador confirma que el resultado es **seguro** (pasos críticos
intactos, privacidad, esquema). No se sustituyen.

## Por qué `peticion.md` es la pieza central

Es el **lenguaje común** entre los tres actores, cada uno a su nivel:

- **Formador** → ve el antes / después legible y el estado.
- **Virtualware** → ve la clasificación y decide (es su bandeja de revisión).
- **Harness** → ve los objetivos estructurados y enruta.

Así el formador piensa en "versiones de mi escenario", no en estados internos;
Virtualware tiene control sobre lo que de verdad le toca; y el código no inventa
nada: traduce, clasifica y espera a quien decide.

## Estado de implementación

- **Hecho:** capturar + clasificar la petición (`forge/agentes/peticion.py`).
  No muta el escenario.
- **Hecho:** gate de Virtualware (`aprobar` / `rechazar` / `solicitar_info` /
  `responder_formador`) y el bucle de aclaración.
- **Hecho:** aplicar la **ruta auto** y los cambios de nivel escenario (duración,
  niveles, accesibilidad): bump de versión (1.0.0→1.1.0), `ajustes.md` y
  re-verificación todo-o-nada. Ver `forge/peticiones.py`.
- **Hecho:** los ajustes de parámetros se guardan en el escenario, no en la
  ficha compartida. Al publicar, cada paso de esa pieza recibe sus parámetros.
- **Hecho:** aprobar y aplicar una petición de componente nuevo crea una ficha
  en borrador para el Bucle 1. No inserta un paso ni publica la pieza: su
  implementación y aprobación siguen pendientes.
