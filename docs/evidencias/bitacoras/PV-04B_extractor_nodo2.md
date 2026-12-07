# Bitácora PV-04B — Nodo 2: extractor por CO/temperatura (local OR remota + histéresis)

**Requerimientos:** RF-04, RF-05
**Fecha y hora:** ______________________
**Commit probado:** `b510f94` (o `37abc93`; verificar en el Nodo 2)
**Montaje:** Nodo 2 (MQ-7 + BMP180 + relé + ventilador) en el PC por USB; **cable de alimentación del extractor conectado**; central y Nodos 1/3 en la malla.
**Implementó (ejecuta):** ______________________
**Verificó (persona DISTINTA):** ______________________
**Instrumento:** monitor serie 115200, panel web, observación del ventilador, cronómetro.

## Procedimiento y datos

| Paso | Qué hacer | Qué observar | Dato obtenido (anotar) | OK/Falla |
|---|---|---|---|---|
| 1 | Energizar el Nodo 2 | Reposo: `extractor=OFF`, `falla=0` | CO = ____ % | |
| 2 | Acercar gas al MQ-7 | El índice de CO sube | CO máx = ____ % | |
| 3 | Al cruzar 18 % | Monitor: `Salida extractor=ON`; el **ventilador gira** | hora ON = ______ | |
| 4 | Mantener gas un rato | El extractor sigue ON, **sin parpadeo** | | |
| 5 | Ventilar | El extractor apaga cuando el CO baja de 12 % (histéresis), no antes | CO al apagar = ____ % | |
| 6 | (Opcional) elevar temp del BMP180 > 60 °C | Extractor ON por temperatura + alarma al Nodo 3 | temp = ____ °C | |

## Criterio de aceptación (matriz)
Activación/desactivación por demanda local u orden remota; sin chatter; registrar el tiempo encendido.

## Resultado
`APROB` / `FALLÓ` / `OBS-P` (marcar): ______________________

## Evidencia
- Log del monitor del Nodo 2: `docs/evidencias/PV04B_nodo2_<fecha>.log`
- Video corto del ventilador girando: ______________________
- Captura del panel (estado extractor): ______________________

## Observaciones
_(ej.: tiempo que estuvo encendido, si giró firme, nivel de CO alcanzado)_
