# Bitácora PV-05 / PV-06 — Detección de caída y reintegración de un nodo a la malla

**Requerimientos:** RF-06 (falla, frescura y timeout), RF-03 + RNF-02/03 (malla/reconvergencia)
**Fecha y hora:** 07/12/2026
**Commit probado:** `main` (central) · firmware Nodo 1 en la rama de malla (`b447c9a`)
**Montaje:** central BeaglePlay + 3 nodos en la malla; panel web accesible por USB-C (`http://192.168.7.2:8080/`). Se desconecta físicamente el Nodo 1.
**Implementó (ejecuta):** David Henao
**Verificó (persona distinta):** Juan Camilo Giraldo
**Instrumento:** cronómetro, panel web de la central, telemetría.

## Parámetros configurados (referencia)
- Central: `POLL_SEG = 3.0` s (sondeo), `NODO_TIMEOUT_SEG = 15.0` s (sin respuesta → nodo caído).

## Procedimiento y datos (observados en placa)

| Paso | Qué hacer | Dato obtenido | OK |
|---|---|---|---|
| 1 | Con la malla estable, desconectar físicamente el Nodo 1 y arrancar cronómetro | — | — |
| 2 | Esperar a que la central lo marque caído | **≈ 22 s** hasta que el panel notifica el Nodo 1 como desconectado/caído | ✅ |
| 3 | Reconectar el Nodo 1 y cronometrar su reintegración a la malla | **≈ 17–18 s** hasta volver a RESPONDE en el panel | ✅ |

## Análisis
- **Detección (PV-05): ≈22 s.** Consistente con el diseño: la central declara caído tras `NODO_TIMEOUT_SEG=15 s` sin respuesta, más el desfase del ciclo de sondeo (`POLL_SEG=3 s`) y el instante de la desconexión respecto al último sondeo exitoso (15 s + hasta ~3 s de sondeo + margen ≈ 18–22 s). El valor medido valida el contrato de frescura de la central.
- **Reintegración (PV-06): ≈17–18 s.** Tiempo de reasociación MLE de OpenThread (el Nodo 1 vuelve a adjuntarse a la malla) más el primer sondeo CoAP exitoso de la central. Dentro de lo razonable para Thread.

## Criterio de aceptación
- RF-06: la central detecta la pérdida de un nodo por frescura/timeout de forma acotada y la refleja en el panel. **Cumplido** (≈22 s, coherente con el timeout de 15 s).
- RF-03/RNF-03: el nodo se reincorpora a la malla sin intervención manual tras reconectarse. **Cumplido** (≈17–18 s).

## Resultado
**OBS-P → verificado con Juan Camilo Giraldo.** (Pendiente firma física para APROB.)

## Observaciones
- La meta de RNF-03 (reconvergencia ≤8 s) está definida para el caso de **derribar un router intermedio con ruta alternativa disponible**, no para la reasociación completa de un nodo desde cero (que incluye re-attach MLE y es naturalmente más lenta). El valor de 17–18 s corresponde a la reintegración total del nodo, no a una reconvergencia de ruta; conviene distinguir ambos casos ante el profesor.
- El contrato de 60 s (Max-Age) / 93 s (timeout de nodo) que menciona la especificación original difiere del `NODO_TIMEOUT_SEG=15 s` implementado: la central usa un timeout más agresivo (15 s) para detectar caídas antes. Esto es una decisión de diseño a sustentar.
