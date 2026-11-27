# unity/ — loader de referencia para VIROO

> **Código de referencia, NO verificado.** Estos `.cs` se escribieron fuera de un
> proyecto Unity (sin los tipos de Unity ni de VIROO), así que **no están
> compilados ni probados**. Son el punto de partida para el equipo de
> Unity/VIROO, que los adapta a su API real (`StepRunner`, `AdaptiveSessionManager`,
> piezas de `HiTwoMate.Adaptive`, etc.). Contexto: [`../docs/integracion-unity.md`](../docs/integracion-unity.md).

## Qué hay aquí

| Fichero | Qué es |
|---|---|
| `CourseModels.cs` | Clases que mapean 1:1 el contrato: `esquemas/course.schema.json` y `esquemas/rules.schema.json`. |
| `CourseLoader.cs` | Lee `course.spec.json` + `rules.json` desde `StreamingAssets/<escenario>/` y arma la escena vía un registro pieza→factory. |

Dependencia: **Newtonsoft.Json** (paquete de Unity `com.unity.nuget.newtonsoft-json`).
Se usa porque el campo `valor` de un parámetro es de tipo libre (texto, número o
lista) y se representa como `JToken`.

## Cómo llegan los ficheros del harness

El harness (Python) publica un escenario y emite `course.spec.json` + `rules.json`.
Se copian a una carpeta legible en runtime:

```
Assets/StreamingAssets/<escenario>/course.spec.json
Assets/StreamingAssets/<escenario>/rules.json
```

`StreamingAssets` es la carpeta de Unity que se lee **en ejecución sin recompilar**:
una nueva versión del escenario (p. ej. un ajuste del formador, v1.0 → v1.1) se
carga reemplazando el fichero. **Dependencia crítica pendiente** con el técnico de
VIROO: confirmar que un escenario publicado se puede reconfigurar leyendo un
fichero sin recompilar (CONTEXTO §7, pregunta 5). Si no fuera posible, el enfoque
cambia (recompilar por escenario).

## Cómo cablearlo (una vez)

Por cada pieza del catálogo se registra una factory que sabe instanciar su step de
VIROO y aplicar los parámetros del paso:

```csharp
// Ejemplo: factory para 'selector-estado' (implementacion.unity = HiTwoMate.Adaptive.LotoMachineState)
public class SelectorEstadoFactory : IPiezaFactory
{
    public void Instanciar(Componente comp, IEscenaBuilder escena)
    {
        // TODO(VIROO): instanciar WaitForObjectInteractionStep + XRSimpleInteractable
        // y aplicar los parametros que vienen en el spec:
        foreach (var p in comp.Parametros)
        {
            // p.Nombre, p.Valor (JToken). Ej.: if (p.Nombre == "estado_inicial") ...
        }
    }
}

// En el arranque:
var loader = gameObject.AddComponent<CourseLoader>();
loader.Registrar("selector-estado",     new SelectorEstadoFactory());
loader.Registrar("colocar-en-objetivo", new ColocarEnObjetivoFactory());
loader.Registrar("instrumento-medida",  new InstrumentoMedidaFactory());
// ... una por pieza del catalogo

StartCoroutine(loader.CargarEscenario("aerogenerador-escobillas", miEscenaBuilder));
```

El `CourseLoader` recorre los pasos en orden, busca la factory por el id de
componente, la instancia y encadena el paso en el `StepRunner`. Si falta una
factory, **no inventa la escena**: registra un error (mismo espíritu que la puerta
del validador en el harness).

## Lo que falta del lado Unity

- Implementar una `IPiezaFactory` por pieza del catálogo (el mapeo real a steps de
  VIROO; el harness solo entrega el nombre en `implementacion`).
- Implementar `IEscenaBuilder` sobre el `StepRunner` real y la `Help Screen`.
- Pasar `rules.json` al `AdaptiveSessionManager` para la adaptación en vivo.
- Confirmar con VIROO lo de leer sin recompilar.
