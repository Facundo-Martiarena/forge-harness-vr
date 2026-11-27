// CourseLoader.cs — carga un escenario del harness y arma la escena en VIROO.
//
// CODIGO DE REFERENCIA, NO VERIFICADO. No esta compilado (fuera de un proyecto
// Unity, sin tipos de Unity ni de VIROO). Es el punto de partida que el equipo de
// Unity/VIROO adapta a su API real. Los puntos de integracion con VIROO estan
// marcados con TODO.
//
// Flujo (CONTEXTO: el contrato harness->Unity son ficheros):
//   1. Lee course.spec.json + rules.json desde StreamingAssets/<escenario>/.
//   2. Por cada paso, segun implementacion, instancia la pieza de HiTwoMate.Adaptive
//      y la encadena en el StepRunner de VIROO.
//   3. Aplica parametros (incluidos los overrides del formador que ya vienen en el
//      spec) y pasa rules.json al AdaptiveSessionManager.
//
// Nota de plataforma: en Android (Quest y similares) StreamingAssets vive dentro
// del APK y NO es una ruta de fichero normal; por eso se lee con UnityWebRequest,
// que funciona en todas las plataformas.

using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using Newtonsoft.Json;
using UnityEngine;
using UnityEngine.Networking;

namespace HiTwoMate.Carga
{
    /// <summary>Instancia la pieza de VIROO/HiTwoMate de un componente de un paso.</summary>
    public interface IPiezaFactory
    {
        // TODO(VIROO): devolver/registrar el step real (ProcessStep, WaitForObjectInteractionStep, etc.).
        void Instanciar(Componente componente, IEscenaBuilder escena);
    }

    /// <summary>Seam sobre el StepRunner de VIROO para encadenar pasos y fijar textos.</summary>
    public interface IEscenaBuilder
    {
        void AnadirPaso(Paso paso);                 // TODO(VIROO): enganchar al StepRunner
        void FijarTexto(string clave, string valor); // TODO(VIROO): UpdateHelpScreenStep
    }

    public class CourseLoader : MonoBehaviour
    {
        // Registro pieza -> factory. Se llena una vez con las piezas del catalogo.
        // La clave es el id de componente del harness (p.ej. "selector-estado").
        private readonly Dictionary<string, IPiezaFactory> _registro = new();

        public void Registrar(string componente, IPiezaFactory factory) => _registro[componente] = factory;

        /// <summary>Carga y arma un escenario. Corutina porque la lectura es asincrona.</summary>
        public IEnumerator CargarEscenario(string escenarioId, IEscenaBuilder escena,
                                           Action<CourseSpec, Rules> alTerminar = null)
        {
            CourseSpec curso = null;
            Rules reglas = null;

            yield return LeerJson<CourseSpec>(RutaSpec(escenarioId, "course.spec.json"), r => curso = r);
            if (curso == null)
            {
                Debug.LogError($"[CourseLoader] no se pudo leer course.spec.json de '{escenarioId}'");
                yield break;
            }
            yield return LeerJson<Rules>(RutaSpec(escenarioId, curso.Reglas ?? "rules.json"), r => reglas = r);

            ConstruirEscena(curso, reglas, escena);
            alTerminar?.Invoke(curso, reglas);
        }

        private void ConstruirEscena(CourseSpec curso, Rules reglas, IEscenaBuilder escena)
        {
            foreach (var paso in curso.Pasos)
            {
                foreach (var comp in paso.Componentes)
                {
                    if (!_registro.TryGetValue(comp.Id, out var factory))
                    {
                        // Puerta en runtime: si falta el mapeo, no inventamos la escena.
                        Debug.LogError($"[CourseLoader] paso {paso.Orden}: sin factory para la pieza '{comp.Id}'. " +
                                       $"Esperada implementacion unity='{comp.Implementacion?.Unity}'.");
                        continue;
                    }
                    factory.Instanciar(comp, escena);   // la factory aplica comp.Parametros
                }
                escena.AnadirPaso(paso);
            }

            // TODO(VIROO): pasar los umbrales al AdaptiveSessionManager de la escena.
            // Ej.: sessionManager.Configurar(reglas.Umbrales, curso.Accesibilidad, curso.Niveles);
            Debug.Log($"[CourseLoader] escenario '{curso.Id}' v{curso.Version} armado " +
                      $"({curso.Pasos.Count} pasos; reglas v{reglas?.Version}).");
        }

        private static string RutaSpec(string escenarioId, string fichero) =>
            Path.Combine(Application.streamingAssetsPath, escenarioId, fichero);

        /// <summary>Lee un JSON de StreamingAssets de forma portable (incluye Android).</summary>
        private IEnumerator LeerJson<T>(string ruta, Action<T> alLeer) where T : class
        {
            string texto = null;
            if (ruta.Contains("://"))   // Android: StreamingAssets va dentro del APK
            {
                using var peticion = UnityWebRequest.Get(ruta);
                yield return peticion.SendWebRequest();
                if (peticion.result == UnityWebRequest.Result.Success)
                    texto = peticion.downloadHandler.text;
                else
                    Debug.LogError($"[CourseLoader] error leyendo {ruta}: {peticion.error}");
            }
            else                         // Editor / standalone: fichero normal
            {
                if (File.Exists(ruta)) texto = File.ReadAllText(ruta);
                else Debug.LogError($"[CourseLoader] no existe {ruta}");
            }

            alLeer(texto != null ? JsonConvert.DeserializeObject<T>(texto) : null);
        }
    }
}
