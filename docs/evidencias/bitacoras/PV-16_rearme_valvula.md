# Bitácora PV-16 — Rearme manual de la válvula del Nodo 1 desde el panel web

**Requerimientos:** RF-12
**Fecha y hora:** 07/12/2026
**Commit probado:** `b510f94` (Nodo 1) + central en `main`
**Montaje:** Nodo 1 en el PC (`/dev/ttyACM0`); central BeaglePlay en WiFi (panel http://192.168.0.152:8080/).
**Implementó (ejecuta):** David Henao
**Verificó (persona distinta):** Daniela Barragán (presenció y corroboró en GitHub)
**Instrumento:** panel web, monitor serie del Nodo 1.

## Procedimiento y datos (observados en placa)

| Caso | Qué hacer | Dato obtenido | OK |
|---|---|---|---|
| Apertura (zona segura) | Con gas bajo, pulsar "Rearmar / Abrir válvula del Nodo 1" | `Valvula ABIERTA`; LED verde | ✅ |
| Rechazo (peligro vigente) | Con gas alto (hasta 81 %), pulsar el botón | La válvula **siguió CERRADA**; no abrió | ✅ |

## Criterio de aceptación
Con zona segura la central envía `/act/cutoff 0` y la válvula abre; con peligro el nodo rechaza (4.03) y la válvula sigue cerrada; nunca hay reapertura automática. **Cumplido.**

## Resultado
**OBS-P → verificado con Daniela Barragán presente.**

## Evidencia
- Log del monitor del Nodo 1 (07/12): se observa `Valvula ABIERTA` tras el botón con gas bajo, y la válvula se mantiene `CERRADA` con gas alto.
- Historial de acciones del panel web ("Rearme de válvula solicitado / enviado").

## Observaciones
Las dos ramas del rearme quedaron demostradas: apertura con zona segura y rechazo con condición de peligro. Coincide con las pruebas unitarias de la central (rearme con/sin gas).
