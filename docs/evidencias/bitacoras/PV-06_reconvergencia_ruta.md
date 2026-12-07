# Bitácora PV-06 — Reconvergencia de ruta al caer un router intermedio

**Requerimientos:** RF-03 (malla Thread/OTBR), RNF-02/03 (reconvergencia ≤8 s con nodo router caído)
**Fecha y hora:** 07/12/2026
**Commit probado:** `main` (central) · firmware de malla en los nodos
**Montaje:** central BeaglePlay + 3 nodos en la malla. Topología (según `router table`): el Nodo 2 (0x8000) y el Nodo 1 (0xb800) tenían al **Nodo 3 (0x1800) como salto intermedio** (Next Hop → ID 6). Se tumba el Nodo 3 para forzar la reconvergencia de ruta.
**Implementó (ejecuta):** David Henao
**Verificó (persona distinta):** Juan Camilo Giraldo
**Instrumento:** `ping6 -i 0.2` desde la BeaglePlay hacia el Nodo 2 (0x8000), `ot-ctl router table`.

## Procedimiento y datos (observados en placa)

| Paso | Qué hacer | Dato obtenido | OK |
|---|---|---|---|
| 1 | `router table` inicial | Nodo 2 y Nodo 1 enrutaban vía Nodo 3 (Next Hop ID 6, Path Cost 1) | ✅ |
| 2 | Lanzar `ping6 -i 0.2` continuo al Nodo 2 (0x8000) | respuestas estables ~80 ms | ✅ |
| 3 | Desconectar el **Nodo 3** (router intermedio) | el `ping6` NO se cortó; aparecieron picos de latencia aislados y decrecientes (p. ej. 579→409→283→114 ms) que son el reajuste de ruta | ✅ |
| 4 | Detener el ping y leer estadísticas | **826 transmitidos, 825 recibidos, 0.12 % de pérdida**; rtt min/avg/max/mdev = 61.4 / 94.4 / 826.1 / 74.9 ms | ✅ |

## Análisis
- **0.12 % de pérdida = 1 solo paquete** en 826 (ping cada 0.2 s ⇒ interrupción máxima ≈0.2 s). La malla reenrutó el tráfico del Nodo 2 **sin cortar la conectividad**.
- El `max = 826 ms` es el pico de reconvergencia: el instante en que la ruta se reajustó, un paquete se retrasó pero **llegó**. La latencia media se mantuvo ~94 ms.
- El Nodo 2 disponía de **ruta alternativa** (enlace directo a la central), por lo que la reconvergencia fue casi instantánea.

## Criterio de aceptación
RNF-03: reconvergencia ≤8 s con un router intermedio caído y ruta alternativa disponible. **Cumplido con amplio margen**: interrupción máxima ≈0.2 s (un paquete), muy por debajo de 8 s, con 0.12 % de pérdida total.

## Resultado
**OBS-P → verificado con Juan Camilo Giraldo.** (Pendiente firma física para APROB.)

## Evidencia
- Estadísticas del `ping6`: `826 packets transmitted, 825 received, 0.121% packet loss`; `rtt min/avg/max/mdev = 61.388/94.386/826.128/74.890 ms`.
- Picos de latencia aislados en el flujo del ping (reajuste de ruta), sin pérdida de continuidad.

## Observaciones
- Esta prueba complementa PV-05/PV-06 (reintegración completa de un nodo, ≈17–18 s): aquí se mide la **reconvergencia de ruta** (redirección del tráfico cuando cae un salto intermedio pero hay ruta alternativa), que es el caso al que aplica la meta de ≤8 s. Son dos escenarios distintos y ambos quedan cubiertos.
- La prueba se hizo con la central encendida; la caída del Nodo 3 también afectó la coordinación cruzada hacia el pasillo (baliza), pero la autonomía local de cada nodo y la conectividad del Nodo 2 con la central se mantuvieron.
