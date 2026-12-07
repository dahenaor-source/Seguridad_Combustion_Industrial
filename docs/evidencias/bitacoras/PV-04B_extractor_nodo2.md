# Bitácora PV-04B — Nodo 2: extractor por CO/temperatura (local OR remota + histéresis)

**Requerimientos:** RF-04, RF-05
**Fecha y hora:** 07/12/2026
**Commit probado:** `609ab76`/`main` (Nodo 2, App version en el monitor)
**Montaje:** Nodo 2 (MQ-7 + BMP180 + relé + ventilador) en el PC (`/dev/ttyACM1`), con el **cable de alimentación del extractor conectado**; central y Nodos 1/3 en la malla.
**Implementó (ejecuta):** David Henao
**Verificó (persona distinta):** Daniela Barragán (presenció y corroboró en GitHub)
**Instrumento:** monitor serie 115200, panel web, observación del ventilador.

## Procedimiento y datos (observados en placa)

| Paso | Qué hacer | Dato obtenido | OK |
|---|---|---|---|
| 1 | Reposo | `CO=2.4% temp=25.2C extractor=OFF falla=0`; ventilador quieto | ✅ |
| 2 | Inyectar gas al MQ-7 | CO subió: 2 → 11.7 → 19.8 → 36.5 → 53.4 % | ✅ |
| 3 | Al cruzar 18 % | `Salida extractor=ON (local=1 remota=0 GPIO5=0)`; el **ventilador giró físicamente** | ✅ |
| 4 | Con CO alto | `extractor=ON (rem=1 loc=1)` — la central también lo ordenó (lógica local OR remota); sin parpadeo | ✅ |
| 5 | Ventilar | A CO=6.7 % seguía `ON (rem=1 loc=0)` (histéresis); apagó con `Salida extractor=OFF (local=0 remota=0 GPIO5=1)`; el ventilador **se detuvo** | ✅ |

## Criterio de aceptación
Activación/desactivación por demanda local u orden remota; sin chatter; salida física confirmada. **Cumplido.**

## Resultado
**OBS-P → verificado con Daniela Barragán presente.**

## Evidencia
- Log del monitor del Nodo 2 (07/12): `Salida extractor=ON/OFF` con los valores de CO y el estado `local`/`remota`.
- Observación física: el ventilador giró al encender y se detuvo al apagar.

## Observaciones
Se observó en vivo la lógica `local OR remota`: el extractor encendió primero por demanda local (CO del nodo ≥18 %) y después la central también lo ordenó. La histéresis mantuvo el extractor encendido mientras una de las dos demandas siguió activa, y apagó sin parpadeo cuando ambas cesaron.
