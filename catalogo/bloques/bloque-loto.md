---
id: bloque-loto
nivel: N3
version: 1.0.0
estado: estable
normativa: [RD 614/2001, Anexo II.A.1]
pasos:
  - {id: desconectar, componente: selector-estado, critico: true}
  - {id: bloquear_senalizar, componente: colocar-en-objetivo, critico: true}
  - {id: verificar_ausencia, componente: instrumento-medida, critico: true}
  - {id: tierra_cortocircuito, componente: colocar-en-objetivo, critico: true}
  - {id: proteger_delimitar, componente: colocar-en-objetivo, critico: true}
modos: [normal, reposicion]
pedagogia_por_defecto: [pista-dos-niveles, error-con-rebobinado, gemelo-experto]
---
# Bloque LOTO (5 reglas de oro)
Las cinco operaciones del RD 614/2001 para trabajar sin tension. Los cinco pasos
son criticos: nadie puede quitarlos ni reordenarlos desde el chat del formador.
