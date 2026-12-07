# Bitácora PV-11 — Nodo 3: alarma local por sonda inválida y recuperación

**Requerimientos:** RF-06, RF-11, RF-07 (autonomía)
**Fecha y hora:** 07/12/2026
**Commit probado:** `37abc93` o posterior (Nodo 3 con umbral 30 mV + antirrebote)
**Montaje:** Nodo 3 (MQ-7 + baliza + buzzer) alimentado por fuente de 5 V (sin PC); en la malla (RLOC 0x1800). Observación por panel web + físico.
**Implementó (ejecuta):** David Henao
**Verificó (persona distinta):** Daniela Barragán (presenció y corroboró en GitHub)
**Instrumento:** panel web (http://192.168.0.152:8080/), observación de baliza/buzzer.

> Seguridad: el MQ-7 se desconectó/reconectó con el Nodo 3 apagado.

## Procedimiento y datos (observados en el panel, 3 capturas)

| Paso | Qué hacer | Dato obtenido (panel) | OK |
|---|---|---|---|
| 1 | Reposo | Nodo 3 `LECTURA VALIDA`, `Indice CO: 1/100`, `Alarma: OFF (local=0, remota=0)`; sin falsa alarma | ✅ |
| 2 | Apagar, desconectar MQ-7, energizar | Nodo 3 `FALLA REPORTADA`, `ADC=0 mV; tension inferior al minimo`, `Alarma: ON (demanda local=1)`; LEDs ALARMA + FALLO; baliza + buzzer activos | ✅ |
| 3 | Apagar, reconectar MQ-7, energizar | Nodo 3 `LECTURA VALIDA`, `Alarma: OFF (local=0, remota=0)`; LEDs vuelven a normal (solo SISTEMA) | ✅ |

## Criterio de aceptación
`falla=1` + `Alarma ON` sin señal válida; retorno `falla=0` + `Alarma OFF` al recuperar. **Cumplido.**

## Resultado
**OBS-P → verificado con Daniela Barragán presente.**

## Evidencia
- 3 capturas del panel web (reposo / falla / recuperación), 07/12.
- Observación física de baliza + buzzer.

## Observaciones
La alarma fue `local=1, remota=0`: el Nodo 3 alarmó **por sí mismo** sin orden de la central, evidencia directa de autonomía (RF-07). Tras el ajuste del umbral de plausibilidad a 30 mV con antirrebote, el nodo ya no genera falsa alarma en reposo (índice CO 1 %, ADC ~36 mV, muestra válida).
