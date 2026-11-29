---
id: colocar-en-objetivo
nivel: N1
version: 1.0.0
estado: estable
implementacion:
  unity: HiTwoMate.Adaptive.PadlockPlacement
  viroo: AT_PortOnTarget_Compatible
depende_de: [punto-interaccion]
parametros:
  - {nombre: objetivo, tipo: texto, editable_por: virtualware}
  - {nombre: tolerancia_cm, tipo: numero, por_defecto: 5, editable_por: formador}
  - {nombre: etiqueta_visible, tipo: texto, editable_por: formador}
accesibilidad: [una_mano, modo_sentado, mas_tiempo]
datos_que_registra: [colocacion, intento_fallido]
---
# Colocar en objetivo
Llevar un objeto a una posicion diana (candado, EPI, pieza, sargento).
