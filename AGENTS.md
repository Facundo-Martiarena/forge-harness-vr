# AGENTS.md · Reglas para cualquier agente que trabaje en el harness

Estas reglas valen tanto para una persona como para un agente de IA. Vienen de
`CONTEXTO.md` §5. Si una regla y el codigo chocan, gana el codigo; avisa del choque.

## Principios

1. **El codigo decide el flujo.** El orquestador lee el estado en disco
   (`escenarios/<id>/estado.txt`) y ejecuta el paso que toca. El modelo nunca
   decide el siguiente paso.
2. **Un agente, una tarea.** Cada agente (subagente de una sola tarea) recibe
   herramientas limitadas: leer el catalogo, escribir UN fichero concreto, llamar
   al modelo. Los agentes **no hablan entre si**.
3. **El validador es la puerta entre estados.** Nada avanza sin pasar sus
   comprobaciones (esquema JSON, pasos criticos, `editable_por`, accesibilidad,
   privacidad).
4. **El modelo de IA es intercambiable** (`forge/modelo.py`). No acoples ningun
   agente a un proveedor concreto.
5. **La memoria es un registro en git.** Un `.md` por tema en `memoria/`, con el
   formato Que / Por que / Donde / Aprendido. Sin servicios externos.
6. **Las personas deciden.** La IA propone; el validador comprueba; Virtualware o
   el formador aprueban.

## Limites que no se tocan

- **Privacidad (RGPD):** ni el repo ni los agentes escriben datos personales
  (correos, DNI/NIE, telefonos) ni terminos de diagnostico. La accesibilidad se
  guarda como necesidad declarada y contada, nunca como diagnostico.
- **Pasos criticos de seguridad:** no se quitan ni se reordenan desde ningun
  ajuste. Las 5 reglas de oro (RD 614/2001) siempre presentes y en orden.
- **La VR prepara, no certifica.**

## Transparencia y efectos

El harness es transparente por diseno, pero no es de huella cero. Quien lo instale
debe tener claro lo siguiente.

**Es transparente (no hay magia oculta):**

- El estado vive en disco (`escenarios/<id>/estado.txt`); siempre se ve en que
  paso esta el escenario.
- Todo lo que produce son ficheros legibles y versionables en git: `mapa.md`,
  `escenario.md`, `rules.json` y las fichas del catalogo. Nada binario ni oculto.
- Las skills son prompts versionados (`forge/prompts/*.md`) y la memoria es un
  registro en git (`memoria/`): se puede leer que decidio y por que.
- El flujo lo decide el codigo, no el modelo. El modelo propone; el codigo fija
  lo deterministico; el validador es la puerta.
- No hay demonio ni proceso en segundo plano: corre solo cuando se le invoca.

**Deja efectos (todos visibles y reversibles por git):**

1. Escribe ficheros en `escenarios/<id>/`, en `catalogo/componentes/` (fichas
   nuevas, siempre con `estado: borrador`) y en `memoria/`.
2. En una corrida con IA real (`ModeloAnthropic`) hay llamada de red, API key y
   coste, y se envia contenido al proveedor. El default es `ModeloFake` (offline,
   determinista). El validador rechaza datos personales ANTES de escribir o enviar.
3. El catalogo es compartido: `fichas` escribe en el catalogo global, asi que una
   corrida puede ampliar lo que ven futuros escenarios (es intencional: la
   cobertura sube con el tiempo).

**El humano solo entra cuando hace falta:**

- Cuando el validador bloquea (no escribe nada y no avanza).
- Cuando hay una decision: `editable_por` limita que toca el formador; la
  aprobacion final es de Virtualware o del formador. La IA propone, el validador
  comprueba, las personas deciden.

## Como anadir un agente

1. Hereda de `forge.agentes.base.Agente`, fija `nombre` y `tarea`.
2. Implementa `ejecutar(ctx) -> Resultado`. Lee solo lo que necesites; escribe UN
   fichero.
3. Declara el `tipo` de salida para que el validador use el esquema correcto.
4. Registra el agente en el orquestador para el estado que resuelve.
5. Anade su prompt versionado en `forge/prompts/<agente>.md` y sus tests.
