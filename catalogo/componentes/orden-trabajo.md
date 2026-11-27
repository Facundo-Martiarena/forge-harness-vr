---
id: orden-trabajo
nivel: N2
version: 1.0.0
estado: estable
implementacion:
  unity: HiTwoMate.Adaptive.OrdenTrabajo
  viroo: UpdateHelpScreenStep + WaitForTriggerStep
parametros:
  - {nombre: texto_orden, tipo: texto, editable_por: formador}
  - {nombre: condiciones, tipo: lista, editable_por: virtualware}
accesibilidad: [subtitulos, mas_tiempo]
datos_que_registra: [lectura_orden, condiciones_aceptadas]
---
# Orden de trabajo
Presenta objetivo, condiciones previas y lista de piezas antes de empezar.
Pedagogico: encuadra la tarea y exige confirmar condiciones de seguridad.
