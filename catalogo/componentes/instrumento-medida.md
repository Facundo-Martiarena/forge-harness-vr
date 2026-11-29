---
id: instrumento-medida
nivel: N1
version: 1.0.0
estado: estable
implementacion:
  unity: HiTwoMate.Adaptive.Comprobador
  viroo: AT_PortOnTarget_Compatible
depende_de: [punto-interaccion]
parametros:
  # Pieza genérica: magnitud y valor_objetivo NO llevan por_defecto de dominio.
  # Cada escenario los fija (eléctrico: tension / "0 V"; carpintería: longitud / "250 mm").
  - {nombre: magnitud, tipo: texto, editable_por: virtualware}
  - {nombre: valor_objetivo, tipo: texto, editable_por: virtualware}
  - {nombre: etiqueta_visible, tipo: texto, editable_por: formador}
accesibilidad: [una_mano, modo_sentado, subtitulos]
datos_que_registra: [lectura]
---
# Instrumento de medida
Leer una magnitud y comprobar un valor objetivo (ausencia de tension, cota, guia).
