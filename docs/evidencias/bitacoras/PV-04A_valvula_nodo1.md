# Bitácora PV-04A — Nodo 1: válvula (arranque cerrado, corte por gas, rearme web)

**Requerimientos:** RF-04, RF-05, RF-12
**Fecha y hora:** ______________________
**Commit probado:** `b510f94` (verificar con `git log --oneline -1` en el Nodo 1)
**Montaje:** Nodo 1 (MQ-6 + relé + LEDs verde/rojo) en el PC por USB; central BeaglePlay en WiFi (panel en http://192.168.0.152:8080/); Nodo 2 y Nodo 3 en la malla.
**Implementó (ejecuta):** ______________________
**Verificó (persona DISTINTA):** ______________________
**Instrumento:** monitor serie 115200 (`idf.py monitor`), panel web, observación de LEDs.

## Procedimiento y datos

| Paso | Qué hacer | Qué observar | Dato obtenido (anotar) | OK/Falla |
|---|---|---|---|---|
| 1 | Energizar / resetear el Nodo 1 | Al arranque: `Valvula CERRADA (CORTE DE SEGURIDAD)` y `arranque CERRADA` | | |
| 2 | Dejar en aire limpio ~1 min | `gas=0.0%` estable, `falla=0` (calibración OK) | gas = ____ % | |
| 3 | En el panel, pulsar **"Rearmar / Abrir válvula del Nodo 1"** | Monitor: `Valvula ABIERTA`; LED **verde** encendido | | |
| 4 | Acercar gas (encendedor sin llama) al MQ-6 | El índice sube; cruza 28 % (alerta) y 35 % (corte) | gas máx = ____ % | |
| 5 | Al cruzar 35 % | Monitor: `Gas XX% >= corte 35% -> CIERRE`; LED **rojo**; buzzer del Nodo 3 suena | | |
| 6 | Ventilar hasta gas bajo; pulsar rearme de nuevo | La válvula abre (verde) | | |
| 7 | Con gas aún alto, pulsar rearme | Monitor: `Rechazada reapertura: condicion de peligro vigente`; válvula sigue cerrada | | |

## Criterio de aceptación (matriz)
Estado "cerrado" = LED rojo; apertura solo por rearme manual; no enciende extractor; el nodo rechaza el rearme con peligro vigente (4.03).

## Resultado
`APROB` / `FALLÓ` / `OBS-P` (marcar): ______________________

## Evidencia (rutas de archivos)
- Log del monitor del Nodo 1: `docs/evidencias/PV04A_nodo1_<fecha>.log`
- Capturas del panel (rearme, estado válvula): ______________________
- Foto/video de LEDs verde y rojo: ______________________

## Observaciones
_(ej.: a cuánto llegó el gas, si hubo contacto intermitente, etc.)_
