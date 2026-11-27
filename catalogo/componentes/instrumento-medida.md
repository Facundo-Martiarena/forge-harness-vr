---
id: instrumento-medida
nivel: N1
version: 1.0.0
estado: estable
implementacion:
  unity: HiTwoMate.Adaptive.Comprobador
  viroo: WaitForObjectInteractionStep
depende_de: [punto-interaccion]
parametros:
  - {nombre: magnitud, tipo: texto, por_defecto: tension, editable_por: virtualware}
  - {nombre: valor_objetivo, tipo: texto, por_defecto: "0 V", editable_por: virtualware}
  - {nombre: etiqueta_visible, tipo: texto, editable_por: formador}
accesibilidad: [una_mano, modo_sentado, subtitulos]
datos_que_registra: [lectura]
---
# Instrumento de medida
Leer una magnitud y comprobar un valor objetivo (ausencia de tension, cota, guia).
