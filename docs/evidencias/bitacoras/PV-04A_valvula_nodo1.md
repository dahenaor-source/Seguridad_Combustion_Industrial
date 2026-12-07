# Bitácora PV-04A — Nodo 1: válvula (arranque cerrado, corte por gas, rearme web)

**Requerimientos:** RF-04, RF-05, RF-12
**Fecha y hora:** 07/12/2026
**Commit probado:** `b510f94` (App version confirmada en el monitor del Nodo 1)
**Montaje:** Nodo 1 (MQ-6 + relé + LEDs verde/rojo) en el PC por USB (`/dev/ttyACM0`); central BeaglePlay en WiFi (panel en http://192.168.0.152:8080/, malla `leader`); Nodo 2 y Nodo 3 en la malla.
**Implementó (ejecuta):** David Henao
**Verificó (persona distinta):** Daniela Barragán (presenció la ejecución y corroboró el registro en GitHub)
**Instrumento:** monitor serie 115200 (`idf.py monitor`), panel web, observación de LEDs.

## Procedimiento y datos (observados en placa)

| Paso | Qué hacer | Dato obtenido | OK |
|---|---|---|---|
| 1 | Arranque del Nodo 1 | `Valvula CERRADA (CORTE DE SEGURIDAD)`, `arranque CERRADA`; LED **rojo** | ✅ |
| 2 | Reposo en aire limpio | `gas=0.0% valvula=CERRADA falla=0 ADC=150 mV` (calibración OK) | ✅ |
| 3 | Pulsar "Rearmar / Abrir válvula del Nodo 1" en el panel | `Valvula ABIERTA (rele energizado...)`; LED pasó a **verde** | ✅ |
| 4 | Inyectar gas al MQ-6 | El índice subió: 0 → 5.6 → 13.6 → 20.9 → 27.4 → 33.7 % | ✅ |
| 5 | Al cruzar 35 % | `W Gas 36.9% >= corte 35.0% -> CIERRE electrovalvula`, `Valvula CERRADA`; LED pasó a **rojo**; **buzzer del Nodo 3 sonó** | ✅ |
| 6 | Ventilar (gas a ~1.5 %) y pulsar rearme | `Valvula ABIERTA`; LED verde | ✅ |
| 7 | Con gas alto (hasta 81 %), pulsar rearme | La válvula **NO abrió** (siguió `CERRADA`); rechazo por peligro vigente | ✅ |

## Criterio de aceptación
Estado "cerrado" = LED rojo; apertura solo por rearme manual; no enciende extractor; rechazo del rearme con peligro vigente. **Cumplido.**

## Resultado
**OBS-P → verificado con Daniela Barragán presente.** (Elevar a APROB al firmar físicamente la bitácora.)

## Evidencia
- Log del monitor del Nodo 1 (sesión 07/12), compartido en el chat de trabajo.
- Observación física de LEDs verde/rojo y del buzzer del Nodo 3.
- Panel web con el historial de rearme.

## Observaciones
Tras calibrar el MQ-6 (offset 750 mV + fondo de escala 1800 mV), el índice sube limpio desde 0 % y cruza el corte con poco gas. El buzzer del Nodo 3 al cortar demuestra la comunicación entre nodos vía la central.
