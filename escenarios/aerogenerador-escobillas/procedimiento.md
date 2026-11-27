# Procedimiento · Cambio de escobillas del generador (aerogenerador)

> Requerimientos crudos recogidos con el cuestionario de diseño de formación VR.
> Este fichero es la entrada del flujo: `forge run escenarios/aerogenerador-escobillas`.
> El agente `entender` lo resume en `brief.md` y lo descompone en `pasos.md`.

## 1. Contexto

1. **Dirigida a / nivel:** alumnado del ciclo de Técnico Superior en Energías
   Renovables (RD 385/2011), que incluye operación y mantenimiento de parques
   eólicos. Nivel: **intermedio** (conocimientos prácticos parciales).
2. **Nº de alumnos y accesibilidad:** 6–15 personas. Necesidades declaradas:
   subtítulos, más tiempo, sin destellos (hay alumnado sensible a parpadeos).
3. **Espacio:** góndola del aerogenerador, espacio confinado y en altura. Zonas:
   puesto del controlador, freno y rotor, generador. Condiciones: ruido, poca luz,
   desplazamientos cortos pero con riesgo de caída.

## 2. Aprendizaje

4. **Qué debe ser capaz de hacer al terminar:** bloquear el rotor y dejar sin
   tensión el generador (procedimiento LOTO, 5 reglas de oro del RD 614/2001) para
   cambiar las escobillas de forma segura.
5. **Cómo se evalúa:** cumplimiento de pasos y procedimientos; cumplimiento de
   normas y protocolos de seguridad; número y gravedad de errores; tiempo de
   ejecución.
6. **Errores que no pueden ocurrir y consecuencias:** tocar el generador sin haber
   bloqueado el rotor o sin verificar la ausencia de tensión (electrocución);
   moverse por la góndola sin anclar el arnés (caída desde altura).

## 3. Calibración

7. **Experto:** técnico de mantenimiento de parques eólicos.
8. **Tiempos:** el experto ejecuta el proceso completo sin errores en ~8 min; un
   aprendiz tarda de media 15–20 min.
9. **Pasos críticos, errores habituales y recomendaciones:** críticos son las 5
   reglas de oro (desconectar; bloquear y señalizar; verificar ausencia de tensión;
   poner a tierra y en cortocircuito; proteger y delimitar). Error habitual:
   confiar solo en el freno sin colocar el pasador del rotor, y olvidar verificar la
   ausencia de tensión. Recomendación del experto: doble verificación antes de tocar.
10. **Panel del formador e intervenciones:** ver en qué paso falla más el grupo,
    tiempos por paso e intentos bloqueados. Intervenciones deseadas: activar o
    desactivar pistas y lanzar la sorpresa "el pasador no entra".

## 4. Diseño

11. **Proceso a transformar en VR:** cambio de las escobillas del generador en la
    góndola de un aerogenerador.
12. **Pasos, orden y acción del alumno:**
    1. Revisar la orden de trabajo y las condiciones de viento.
    2. Ponerse el EPI y anclar el arnés antes de moverse por la góndola.
    3. Parar la turbina desde el controlador (modo mantenimiento).
    4. Activar el freno y bloquear el rotor con el pasador.
    5. Desconectar el generador, bloquear y señalizar.
    6. Verificar la ausencia de tensión con el comprobador.
    7. Poner a tierra y proteger frente a partes próximas en tensión.
    8. Retirar las escobillas gastadas y colocar las nuevas.
    9. Reponer en orden inverso y liberar el rotor.
13. **Señal de que el paso está bien hecho:** p. ej. el comprobador marca 0 V; el
    candado queda colocado en el seccionador; el pasador entra por completo.
14. **Herramientas, máquinas y equipos:** controlador de la turbina, freno de disco,
    pasador de bloqueo del rotor, seccionador del generador, candado y etiqueta
    LOTO, comprobador de tensión, escobillas de repuesto, arnés.
15. **Nivel de dificultad:** progresivo (de guiado a autónomo, con modo examen).
16. **Situaciones y fallos a simular:** errores frecuentes (confiar solo en el
    freno); situaciones de riesgo (tocar el generador sin bloquear ni verificar);
    situación inesperada ("el pasador no entra").

## 5. Documentación y seguimiento

- **Entregables disponibles:** vídeo a 2 vistas del proceso, fotos de detalle de
  los elementos críticos, diagrama de flujo y la respuesta de este formulario.
- **Normativa de referencia:** RD 614/2001 (riesgo eléctrico) y NTP 1022–1024 del
  INSST (aerogeneradores). La formación VR prepara para la práctica real; no
  sustituye la formación obligatoria del sector (GWO).
