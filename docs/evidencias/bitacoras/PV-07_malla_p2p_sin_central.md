# Bitácora PV-07 — Autonomía y coordinación entre nodos por la malla, sin central

**Requerimientos:** RF-07 (autonomía sin central) + requisito de coordinación distribuida (materia IoT)
**Fecha y hora:** 07/12/2026
**Commit probado:** `a8e4164` (rama `feat/malla-p2p-alerta-emergencia`) · App version `a8e4164` en Nodo 2 y Nodo 3
**Montaje:** Nodo 2 (horno/CO) y Nodo 3 (pasillo/baliza) en la malla OpenThread; **central BeaglePlay APAGADA**. Al caer la central, la malla reeligió líder entre los nodos (Nodo 2 = leader; route table con 0x1800, 0x8000, 0xb800).
**Implementó (ejecuta):** David Henao
**Verificó (persona distinta):** Juan Camilo Giraldo
**Instrumento:** monitores serie 115200 de Nodo 2 y Nodo 3 en paralelo; observación física de la baliza.

## Procedimiento y datos (observados en placa)

| Paso | Qué hacer | Dato obtenido | OK |
|---|---|---|---|
| 1 | Apagar la central y confirmar la malla | Nodo 2 pasó a `leader`; `Alerta P2P lista` y recurso `/alerta` registrados en ambos nodos | ✅ |
| 2 | Inyectar CO al Nodo 2 (sostenido) | CO subió 6 → 10.3 → 16.0 → 18.2 %; `Salida extractor=ON (local=1 remota=0)` — el extractor giró por demanda LOCAL, sin central | ✅ |
| 3 | El Nodo 2 anuncia por multicast | `Sent IPv6 HopOpts ... dst:[ff03::1]` (sec:yes): anuncio CoAP/CBOR por realm-local | ✅ |
| 4 | El Nodo 3 recibe y reacciona | `Alerta de malla recibida: zona=2 tipo=2 origen=nodo2` → `BALIZA ACTIVADA (remota=0 local=0 malla=1)`; la **baliza encendió físicamente** sin central y sin CO propio | ✅ |
| 5 | Ventilar el Nodo 2 | `Salida extractor=OFF`; el Nodo 2 dejó de emitir | ✅ |
| 6 | Cese por frescura en el Nodo 3 | `Baliza apagada (sin condicion de alarma)`: la fuente de malla expiró sola (TTL ~8 s), sin orden de "ya pasó" | ✅ |

## Criterio de aceptación
1. Cada nodo ejecuta su acción de seguridad local sin central (RF-07): el extractor del Nodo 2 encendió por CO local. **Cumplido.**
2. Los nodos coordinan entre zonas sin central (IoT): el CO del Nodo 2 encendió la baliza del Nodo 3 por la malla. **Cumplido.**

## Resultado
**OBS-P → verificado con Juan Camilo Giraldo.** (Pendiente firma física para elevar a APROB.)

## Evidencia
- Log del Nodo 2: subida de CO, `Salida extractor=ON (local=1 remota=0)`, y envío a `ff03::1`.
- Log del Nodo 3: `Alerta de malla recibida: zona=2 tipo=2 origen=nodo2` y `BALIZA ACTIVADA (remota=0 local=0 malla=1)`, seguido de `Baliza apagada` tras el TTL.
- Observación física: la baliza (buzzer + LED) del Nodo 3 encendió y se apagó sola.

## Ampliación (3 nodos en la malla) — commit `b447c9a`
Tras integrar también el Nodo 1 como emisor de gas, se verificó en placa:

| Paso | Dato obtenido | OK |
|---|---|---|
| Arranque Nodo 1 con P2P | `Alerta P2P lista (nodo1): escuchando /alerta en ff03::1` + `/env/air  /act/cutoff  /alerta(P2P)` | ✅ |
| Gas en Nodo 1 (sin central) | subió 0 → 24 → 37.6 → 45.5 %, cruzando el umbral de corte (35 %) | ✅ |
| Nodo 1 anuncia por multicast | `Sent IPv6 HopOpts ... dst:[ff03::1]` (sec:yes) al cruzar el umbral; reenviado por 0x8000/0x1800 | ✅ |

Con esto los tres nodos participan en la malla: el Nodo 1 (gas) y el Nodo 2 (CO/temp)
emiten; el Nodo 3 (baliza) evacúa el pasillo ante cualquiera de las dos emergencias
sin central. El Nodo 1, por diseño, no reacciona a alertas ajenas (su válvula solo la
cierra su propio gas/falla).

## Observaciones
- Con la central apagada, el campo `remota=0` confirma que la activación NO vino de la central: fue la malla (`malla=1`).
- El anuncio multicast se propagó multi-salto (reenviado por 0x8000/0xb800/0x1800) y viajó cifrado (`sec:yes`) con la clave de red Thread, de modo que solo nodos de la misma malla pueden emitir o recibir alertas.
- El apagado se produjo por frescura (expiración del TTL), no por una orden explícita, que es el diseño a prueba de pérdida de paquetes.
- Durante la sesión el Nodo 1 (0xb800) mostró `Failed to process Link Accept: Security` intermitente; conviene reiniciarlo para que reintegre limpio a la partición. No afectó la coordinación Nodo 2 ↔ Nodo 3.
