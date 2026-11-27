// CourseModels.cs — clases que mapean el contrato que emite el harness.
//
// CODIGO DE REFERENCIA, NO VERIFICADO. Se escribe fuera de un proyecto Unity
// (no hay tipos de Unity ni de VIROO disponibles), por lo que NO esta compilado.
// Es un punto de partida para el equipo de Unity/VIROO; ajustar a su API real.
//
// Mapea 1:1 esquemas/course.schema.json y esquemas/rules.schema.json del harness.
// Usa Newtonsoft.Json (en Unity: paquete com.unity.nuget.newtonsoft-json), porque
// el campo `valor` de un parametro es de tipo libre (texto, numero o lista) y se
// representa como JToken.

using System.Collections.Generic;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace HiTwoMate.Carga
{
    public class CourseSpec
    {
        [JsonProperty("id")] public string Id;
        [JsonProperty("version")] public string Version;
        [JsonProperty("duracion_objetivo_min")] public int? DuracionObjetivoMin;
        [JsonProperty("niveles")] public List<string> Niveles = new();
        [JsonProperty("accesibilidad")] public List<string> Accesibilidad = new();
        [JsonProperty("reglas")] public string Reglas;          // nombre de fichero: "rules.json"
        [JsonProperty("pasos")] public List<Paso> Pasos = new();
    }

    public class Paso
    {
        [JsonProperty("orden")] public int Orden;
        [JsonProperty("paso")] public string Texto;
        // Un paso puede tener VARIAS piezas (compuesto): cada una es un componente.
        [JsonProperty("componentes")] public List<Componente> Componentes = new();
    }

    public class Componente
    {
        [JsonProperty("componente")] public string Id;   // id de pieza del catalogo
        [JsonProperty("critico")] public bool Critico;
        [JsonProperty("parametros")] public List<Parametro> Parametros = new();
        [JsonProperty("implementacion")] public Implementacion Implementacion;
    }

    public class Parametro
    {
        [JsonProperty("nombre")] public string Nombre;
        [JsonProperty("valor")] public JToken Valor;   // texto, numero o lista
    }

    public class Implementacion
    {
        [JsonProperty("unity")] public string Unity;   // clase C# de HiTwoMate.Adaptive
        [JsonProperty("viroo")] public string Viroo;   // step(s) de VIROO a instanciar
    }

    public class Rules
    {
        [JsonProperty("version")] public string Version;
        [JsonProperty("umbrales")] public Umbrales Umbrales;
        [JsonProperty("accesibilidad")] public List<string> Accesibilidad = new();
    }

    public class Umbrales
    {
        [JsonProperty("errores_hasta_pista_1")] public int ErroresHastaPista1;
        [JsonProperty("errores_hasta_pista_2")] public int ErroresHastaPista2;
        [JsonProperty("factor_tiempo_experto")] public float FactorTiempoExperto;
        [JsonProperty("reintentos_maximos")] public int ReintentosMaximos;
    }
}
