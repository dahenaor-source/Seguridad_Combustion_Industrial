# Bitácora PV-11 — Nodo 3: alarma local por sonda inválida y recuperación

**Requerimientos:** RF-06, RF-11
**Fecha y hora:** ______________________
**Commit probado:** `37abc93` o posterior (Nodo 3 con umbral 30 mV + antirrebote)
**Montaje:** Nodo 3 (MQ-7 + baliza + buzzer) alimentado por fuente de 5 V (sin PC); en la malla. Para ver el log, conectar temporalmente al PC por USB.
**Implementó (ejecuta):** ______________________
**Verificó (persona DISTINTA):** ______________________
**Instrumento:** monitor serie 115200 (si se conecta al PC) o panel web, observación de LED/buzzer.

> **Seguridad:** desconectar/reconectar el MQ-7 **solo con el nodo apagado**.

## Procedimiento y datos

| Paso | Qué hacer | Qué observar | Dato obtenido (anotar) | OK/Falla |
|---|---|---|---|---|
| 1 | Energizar el Nodo 3 en reposo | `baliza=OFF (rem=0 loc=0) falla=0`; **sin falsa alarma** (umbral 30 mV) | CO = ____ %, ADC = ____ mV | |
| 2 | Apagar el nodo, **desconectar el MQ-7**, energizar | Tras 3 lecturas malas: `MQ-7 implausible ... falla=1`; `baliza=ON`; LED + buzzer activos | | |
| 3 | Apagar, **reconectar el MQ-7**, energizar | Al recuperar lectura válida: `falla=0`; `baliza=OFF` (si no hay alarma remota) | | |

## Criterio de aceptación (matriz)
`falla=1` + `baliza=ON` sin señal válida; retorno `falla=0` + `baliza=OFF` al recuperar la señal.

## Resultado
`APROB` / `FALLÓ` / `OBS-P` (marcar): ______________________

## Evidencia
- Log del monitor del Nodo 3 (si se conectó al PC): `docs/evidencias/PV11_nodo3_<fecha>.log`
- Video del LED/buzzer activándose y apagándose: ______________________
- Captura del panel (Nodo 3 en FALLO y luego normal): ______________________

## Observaciones
_(ej.: el Nodo 3 ya no da falsa alarma en reposo tras el ajuste de umbral)_
