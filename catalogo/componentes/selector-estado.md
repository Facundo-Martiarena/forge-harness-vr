---
id: selector-estado
nivel: N1
version: 1.0.0
estado: estable
implementacion:
  unity: HiTwoMate.Adaptive.LotoMachineState
  viroo: WaitForObjectInteractionStep + XRSimpleInteractable
depende_de: [punto-interaccion]
parametros:
  - {nombre: estados, tipo: lista, por_defecto: ["ON", "OFF"], editable_por: virtualware}
  - {nombre: estado_inicial, tipo: texto, por_defecto: "ON", editable_por: virtualware}
  - {nombre: puede_averiarse, tipo: booleano, por_defecto: false, editable_por: formador}
  - {nombre: etiqueta_visible, tipo: texto, editable_por: formador}
accesibilidad: [una_mano, modo_sentado]
datos_que_registra: [cambio_estado, intento_bloqueado]
---
# Selector de estado
Alterna un elemento entre estados (ON/OFF), puede averiarse o bloquearse.
Util para seccionadores, interruptores y paradas de maquina.
