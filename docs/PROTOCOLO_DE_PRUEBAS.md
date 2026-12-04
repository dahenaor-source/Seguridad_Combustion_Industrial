# Protocolo de pruebas — cómo ejecutar y sustentar la verificación

Este documento explica **cómo ejecutar cada prueba** de la
[matriz de verificación](MATRIZ_DE_VERIFICACION.md), qué **evidencia** capturar y
cómo **sustentarla** ante el profesor. Está atado a los
[requerimientos](REQUERIMIENTOS.md) (RF/RNF) y a la rúbrica.

> **Regla de oro (RNF-07):** cada prueba la **ejecuta un integrante** y la **firma un
> verificador distinto**. Sin esa firma cruzada, el caso queda en **OBS-P** (observado),
> no en **APROB**. El profesor ha preguntado justamente por esto: la credibilidad de la
> verificación está en la trazabilidad (quién, cuándo, con qué, qué dato), no en afirmar
> que "funciona".

## 0. Cómo presentar cada prueba (plantilla de bitácora)

Para cada caso PV, llenar esta ficha (copiar al registrar). Es lo que se le muestra al
profesor como evidencia de que la prueba se hizo de verdad:

```text
ID de prueba:        PV-XX
Requerimiento(s):    RF-XX / RNF-XX
Fecha y hora:
Commit probado:      (git log --oneline -1  ->  ej. b510f94)
Montaje:             nodo(s), central, fuente, conexión (USB/jack)
Implementó:          (nombre)
Verificó (distinto): (nombre)
Instrumento:         (monitor serie 115200, navegador, multímetro, cronómetro...)
Procedimiento:       (pasos exactos ejecutados)
Dato obtenido:       (valores medidos / líneas de log / captura)
Criterio aplicado:   (el criterio cuantificable de la matriz)
Resultado:           APROB / FALLÓ / OBS-P / PEND
Evidencia:           docs/evidencias/<archivo>  (log, foto, video)
Observaciones:
```

**Cómo capturar evidencia del monitor serie** (para pegar en el registro):
```bash
. ~/esp/esp-idf/export.sh
cd firmware/<nodoX>
idf.py -p /dev/ttyACMx monitor | tee docs/evidencias/PVxx_<nodo>_$(date +%F).log
```
El `| tee` guarda el log en un archivo **mientras** lo ves. Ese archivo es la evidencia.

Para el panel web y mediciones: foto o captura de pantalla con fecha visible, y el valor
del multímetro fotografiado junto al punto medido.

---

## 1. Pruebas de los nodos (sensado y actuación)

### PV-04A — Nodo 1: válvula arranca cerrada, cierra por gas, rearme manual (RF-04/05/12)

**Qué demuestra:** la cadena sensor→índice→umbral→actuador del Nodo 1, el arranque seguro y
el rearme manual por web (sin reapertura automática).

**Procedimiento:**
1. Energizar el Nodo 1. En el monitor, confirmar al arranque:
   `Valvula CERRADA (CORTE DE SEGURIDAD de gas)` y `arranque CERRADA`.
2. En aire limpio, confirmar `gas=0.0%` estable y `falla=0` (calibración de offset OK).
3. Desde el panel web, sección **Control del operador**, pulsar
   **"Rearmar / Abrir válvula del Nodo 1"**. Observar en el monitor
   `Valvula ABIERTA` y el LED **verde** encendido.
4. Inyectar gas (encendedor sin llama) acercándolo al MQ-6. Observar el índice subir en el
   monitor/panel hasta cruzar **28 %** (alerta) y **35 %** (corte).
5. Al cruzar 35 %: el monitor debe mostrar `Gas XX% >= corte 35% -> CIERRE electrovalvula`,
   el LED pasa a **rojo** y el buzzer del Nodo 3 suena (aviso al pasillo).
6. Ventilar. Con el gas por debajo del corte, pulsar de nuevo el botón de rearme → la válvula
   abre (verde).
7. Caso fail-safe: con gas aún alto, pulsar rearme → el nodo **rechaza** (en el monitor
   `Rechazada reapertura: condicion de peligro vigente`); la válvula sigue cerrada.

**Criterio (matriz):** estado "cerrado" = LED rojo; apertura solo por rearme manual; no se
enciende extractor. Fail-safe rechaza rearme con peligro vigente.

**Evidencia:** log del monitor con las líneas de los pasos 2, 5 y 7; foto de los LEDs verde y
rojo; captura del panel con el historial "Rearme de válvula solicitado/enviado".

**Cómo sustentarlo:** "La válvula arranca cerrada por seguridad; solo abre por acción
deliberada del operador desde el panel, y el nodo rechaza abrir si aún detecta gas. Lo
verificamos observando el índice cruzar 35 % y la conmutación del relé/LED, y el rechazo 4.03
con gas vigente."

### PV-04B — Nodo 2: extractor por CO/temperatura con histéresis (RF-04/05)

**Qué demuestra:** el control del extractor `salida = local OR remota` sin parpadeo, y la
histéresis 18 %/12 %.

**Procedimiento:**
1. Energizar el Nodo 2 (confirmar que el **extractor tiene su alimentación**: el cable de
   potencia del ventilador debe estar conectado — fue causa de falla previa).
2. En reposo: `extractor=OFF`, `falla=0`.
3. Inyectar gas al MQ-7. Observar el índice de CO subir. Al cruzar **18 %**:
   `Salida extractor=ON` y el ventilador debe **girar físicamente**.
4. Mantener: el extractor sigue ON mientras el CO esté alto (sin parpadeo).
5. Ventilar. El extractor apaga cuando el CO baja de **12 %** (histéresis), no antes.
6. Caso temperatura: si se puede elevar la temperatura del BMP180 sobre 60 °C, el extractor
   también enciende y se propaga alarma al Nodo 3.

**Criterio (matriz):** activación/desactivación por demanda local u orden remota; sin chatter;
registrar el tiempo encendido.

**Evidencia:** log con `Salida extractor=ON/OFF` y los valores de CO; video corto del
ventilador girando; cronometraje del tiempo encendido.

**Cómo sustentarlo:** "El extractor responde a la lógica local del nodo O a la orden de la
central (OR), con histéresis para que no parpadee. El firmware reporta la salida y el nivel
del GPIO; la actuación física la confirmamos viendo girar el ventilador."

### PV-11 — Nodo 3: alarma local por sonda inválida y recuperación (RF-06/11)

**Qué demuestra:** autonomía local del Nodo 3 y fail-safe de sensor.

**Procedimiento (sin energía al manipular el sensor):**
1. Energizar el Nodo 3. En reposo: `baliza=OFF (rem=0 loc=0) falla=0`.
2. **Apagar el nodo**, desconectar el MQ-7, volver a energizar.
3. Observar: tras 3 lecturas implausibles seguidas, `MQ-7 implausible ... falla=1` y
   `baliza=ON`; LED y buzzer activos.
4. **Apagar**, reconectar el MQ-7, energizar. Al recuperar lectura válida: `falla=0` y
   `baliza=OFF` (si no hay condición remota).

**Criterio (matriz):** `falla=1` + `baliza=ON` sin señal; retorno `falla=0` + `baliza=OFF`
al recuperar.

**Evidencia:** log con la secuencia falla→recuperación; video del LED/buzzer.

**Cómo sustentarlo:** "El nodo detecta sonda desconectada por plausibilidad del ADC (umbral
30 mV, con antirrebote de 3 lecturas) y alarma localmente, sin depender de la central. Al
reconectar, se normaliza solo."

---

## 2. Pruebas de red y central (SBC–MCU)

### PV-06 / PV-12 — Malla Thread y telemetría/comandos CoAP (RF-03)

**Qué demuestra:** la central (BeaglePlay) y los 3 nodos forman la malla y se intercambian
telemetría y órdenes reales (no solo anuncios).

**Procedimiento:**
1. En la BeaglePlay: `sudo ot-ctl state` → debe ser `leader` (o `router`/`child`).
2. `sudo ot-ctl router table` → deben verse los routers de los 3 nodos.
3. En el panel web, los 3 nodos aparecen como `RESPONDE` con telemetría.
4. **Captura de red (cierre cruzado):** en la BeaglePlay, mientras ocurre una emergencia:
   ```bash
   sudo tcpdump -i wpan0 -w docs/evidencias/PV12_coap_$(date +%F).pcap
   ```
   Luego abrir el `.pcap` en Wireshark y mostrar las tramas CoAP `GET /env/air` (telemetría)
   y `PUT /act/...` (órdenes).

**Criterio (matriz):** petición/respuesta capturada y salida física sincronizada
(emergencia en un nodo → actuación en otro vía central).

**Evidencia:** salida de `ot-ctl state`/`router table`, captura del panel con los 3 nodos, y
el `.pcap`/captura de Wireshark con las tramas CoAP.

**Cómo sustentarlo:** "No basta el anuncio Thread; mostramos el intercambio CoAP real con
tcpdump/Wireshark: la central pide `/env/air` y los nodos responden; y las órdenes
`/act/cutoff`, `/act/extractor`, `/act/alarm` salen de la central a los nodos."

### PV-07 — Autonomía local sin central (RF-07)

**Procedimiento:**
1. Con todo funcionando, **apagar la BeaglePlay** (o detener el servicio `central-sci`).
2. Forzar una condición de riesgo en un nodo (gas en N1, CO en N2, sonda fuera en N3).
3. Observar que el nodo **actúa por sí mismo** (N1 corta, N2 extrae, N3 alarma) sin la central.

**Criterio:** acción local independiente de la central.

**Evidencia:** log del nodo actuando con la central apagada; captura de que el servicio está
detenido (`systemctl status central-sci`).

### PV-16 — Rearme de válvula desde el panel (RF-12)

Ya descrito en PV-04A pasos 3, 6 y 7. Es el caso específico del botón web. Documentar las dos
ramas: **apertura exitosa** (zona segura) y **rechazo** (peligro vigente, respuesta 4.03).

---

## 3. Pruebas de interfaz, bring-up y reset (central)

### PV-01 — Bring-up sin consola (RF-01, RNF-04)

**Procedimiento:**
1. Con la central **sin configurar** (sin `config.json`), conectar el PC por USB-C
   (`http://192.168.7.2:8080/`).
2. Cronometrar desde que se abre el portal hasta que se guarda la configuración (zonas,
   umbrales, WiFi). Objetivo RNF-04: **< 3 min** sin terminal.
3. Confirmar que el panel pasa a modo tablero.

**Evidencia:** video con cronómetro, captura del formulario y del tablero tras guardar.

### PV-02 — Factory reset por botón USR (RF-02)

**Procedimiento:**
1. Mantener el **botón USR ≥ 5 s**.
2. Observar los LEDs de confirmación y, en `journalctl`, el borrado de WiFi + dataset +
   `config.json`.
3. Confirmar que al volver, la central está en bring-up (muestra el formulario).

**Evidencia:** `journalctl -u factory-reset`, video del botón y los LEDs.

### PV-08 — 5 LEDs + panel web (RF-08, RNF-05)

Comparar los 5 LEDs USR de la BeaglePlay con lo que muestra el panel en distintos estados
(normal, alerta gas, CO, alarma, fallo). Foto de cada estado.

---

## 4. Pruebas eléctricas y de instrumentación

### PV-13 — Banco Nodo 1: alimentaciones, relé, LEDs, L7805 (RF-12, RNF-06)

Con multímetro (nodo apagado para resistencias/continuidad, encendido para voltajes):
- Salida del L7805 ≈ 5,0 V antes de conectar cargas.
- Ningún GPIO por encima de 3,3 V.
- COM–NC cerrado / COM–NO abierto en reposo; resistencias de LED ≈ 330 Ω.
- Divisor del MQ-6: confirmar continuidad firme AO→10k→GPIO2→15k→GND (una conexión floja
  aquí causó fallas intermitentes; **resoldar**, no reacomodar).

**Evidencia:** tabla de mediciones con valores, foto de las conexiones.

### PV-09 — Instrumentación del demonio Linux (RF-09, RNF-01)

En la BeaglePlay, con el demonio corriendo 30 min:
```bash
ps -o rss,pcpu,cmd -C python3        # RSS (<15 MB objetivo) y CPU (<10%)
ss -lun                              # puertos UDP6 (CoAP 5683)
ip -s link show wpan0                # RX/TX de la interfaz Thread
cat /proc/<pid>/status               # VmRSS, VmSize
```
**Evidencia:** salidas de estos comandos con el PID del demonio, repetidas al inicio y a los
30 min.

### PV-10 — Rechazo de mensajes no autenticados (RF-10)

Enviar una orden CoAP `PUT /act/...` desde un cliente ajeno a la malla (sin la clave) y
confirmar que el nodo la rechaza / no actúa. Registrar el intento.

### PV-14 — Inspección mecánica final (RNF-05/06)

Checklist: baquelitas estables, cableado protegido, acceso USB/reset, ventilación de
sensores, sin contactos sueltos. Foto de cada nodo y del conjunto.

---

## 5. Estado sugerido para la sustentación

Lo que a la fecha está **observado en placa** (OBS-P, elevar a APROB con firma del verificador):
- PV-04A (Nodo 1: arranque cerrado, calibración 0 % en reposo, rearme web, corte por gas).
- PV-04B (Nodo 2: extractor por CO con histéresis; confirmar giro físico tras reconectar su
  alimentación).
- PV-11 (Nodo 3: alarma local por sonda y recuperación).
- PV-06/PV-12 (malla y sondeo CoAP; falta la captura `.pcap` para cierre cruzado).
- PV-16 (rearme web: apertura y rechazo).

**Pendientes para completar la matriz:**
- Captura `tcpdump`/Wireshark del CoAP (PV-12).
- PV-07 con la central apagada.
- PV-09 instrumentación 30 min.
- PV-10 mensaje no autenticado.
- PV-01/02 cronometrados con usuario externo.
- Verificación cruzada firmada en todos (RNF-07).

## 6. Qué decir si el profesor pregunta "¿cómo verificaron?"

1. "Tenemos una **matriz** que liga cada requerimiento (RF/RNF) a una prueba (PV) con criterio
   cuantificable, implementador, verificador y evidencia."
2. "Distinguimos **observado (OBS-P)** de **aprobado (APROB)**: solo marcamos APROB con
   evidencia fechada y **firma de un verificador distinto** del que implementó."
3. "Para cada prueba guardamos el **dato real**: log del monitor, captura del panel, medición
   de multímetro o captura de red, no solo 'funciona'."
4. "Somos explícitos con los **límites**: los índices no son ppm, la válvula es simulada con
   LEDs, y lo que aún no probamos cruzado está en OBS-P/PEND, no inflado a APROB."
