# Bitácora PV-12 — Captura del tráfico CoAP/CBOR central ↔ nodos sobre la malla

**Requerimientos:** RF-02, RF-06, RF-08 (transporte CoAP sobre OpenThread, carga CBOR, órdenes remotas)
**Fecha y hora:** 07/12/2026
**Commit probado:** `c8abf85`/`main` (central) · firmware Nodo1 `b510f94`, Nodo2 `609ab76`, Nodo3 `37abc93`
**Montaje:** central BeaglePlay (RLOC `fda6:...:b555`) + los 3 nodos en la malla OpenThread; captura tomada en la interfaz `wpan0` de la BeaglePlay.
**Implementó (ejecuta):** David Henao
**Verificó (persona distinta):** Juan Camilo Giraldo
**Instrumento:** `tcpdump` sobre `wpan0`, filtrando `udp port 5683` (CoAP).

## Procedimiento y datos (observados en placa)

| Paso | Qué hacer | Dato obtenido | OK |
|---|---|---|---|
| 1 | Instalar/ejecutar captura en la central | `sudo tcpdump -i wpan0 -w docs/evidencias/PV12_coap_$(date +%F).pcap udp port 5683` → `listening on wpan0` | ✅ |
| 2 | Generar tráfico real: inyectar gas al Nodo 1 hasta provocar emergencia | Se cortó la electroválvula y sonó el buzzer del Nodo 3; la central siguió sondeando y ordenando | ✅ |
| 3 | Detener captura | **278 paquetes** capturados | ✅ |
| 4 | Leer el pcap (`tcpdump -r ... -c 30 -n`) | GET `/env/air` (len 14) de la central a los 3 RLOCs; respuestas CBOR (len 42/47/36); PUT de órdenes (len 22/18) con ACK (len 6/8) | ✅ |

## Criterio de aceptación
Se observa el ciclo CoAP completo sobre la malla: sondeo periódico (GET confirmable), respuesta con carga CBOR del estado del nodo, y órdenes remotas (PUT) con su ACK. **Cumplido.**

## Resultado
**OBS-P → verificado con Juan Camilo Giraldo.** (Pendiente firma física para elevar a APROB.)

## Evidencia
- Archivo de captura en la BeaglePlay: `docs/evidencias/PV12_coap_2026-12-07.pcap` (278 paquetes). *No versionado en GitHub por decisión del equipo; se conserva en la central y se muestra en la sustentación.*
- Lectura de muestra (`tcpdump -r`): GET `/env/air` a los tres nodos, respuestas CBOR y PUT/ACK de órdenes durante la emergencia.

## Observaciones
La captura se tomó durante una emergencia real (gas en el Nodo 1), por lo que contiene tanto el sondeo normal como el intercambio de órdenes en condición de alarma. Confirma que el transporte es CoAP sobre UDP/6LoWPAN (puerto 5683) y que la carga aplicativa es CBOR, tal como especifican RF-02/RF-06/RF-08.
