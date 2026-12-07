# Matriz de verificación — Seguridad de Combustión Industrial (TunnelSafe Mesh)

**Versión documental:** 04/12/2026. **Corte:** reconciliación en `main` (extractor `local OR remota`, válvula N1 con rearme manual por web, aviso al pasillo por cierre con causa). La presente tabla incorpora ensayos **reportados** y no sustituye la firma del verificador independiente. Evidencias físicas: [integración 03/12](evidencias/INTEGRACION_NODOS_2026-12-03.md), [integración malla 04/12](evidencias/INTEGRACION_MALLA_3NODOS_2026-12-04.md), [monitor N1 04/12](evidencias/NODO1_MONITOR_SERIAL_2026-12-04.md).

> **Cómo ejecutar y sustentar cada prueba:** ver
> [PROTOCOLO_DE_PRUEBAS.md](PROTOCOLO_DE_PRUEBAS.md) — procedimiento paso a paso, evidencia a
> capturar y guion de sustentación para el profesor.

## 0. Resumen de estado: qué está probado y qué falta

Lectura rápida del avance. El detalle y las limitaciones están en cada fila de §2.

**Verificadas en placa con verificador cruzado (OBS-P; falta solo la firma física para APROB):**

Implementa **David Henao**; verifica una persona distinta (RNF-07).

| PV | Prueba | Verifica | Sesión |
|----|--------|----------|--------|
| PV-04A | Nodo 1: válvula arranca cerrada, calibrada a 0 %, rearme web, corte por gas | Daniela Barragán | 07/12 |
| PV-04B | Nodo 2: extractor por CO/temperatura (`local OR remota`, histéresis); ventilador gira | Daniela Barragán | 07/12 |
| PV-11 | Nodo 3: alarma local por sonda inválida y recuperación (autonomía) | Daniela Barragán | 07/12 |
| PV-16 | Rearme de válvula del Nodo 1 (apertura y rechazo con peligro) | Daniela Barragán | 07/12 |
| PV-07 | Autonomía con central apagada **+ coordinación P2P entre nodos** (malla) | Juan Camilo Giraldo | 07/12 |
| PV-12 | Captura CoAP/CBOR central↔nodos (`tcpdump`, 278 paquetes) | Juan Camilo Giraldo | 07/12 |
| PV-01 | Bring-up por portal web (parcial; falta cronometraje) | Juan Camilo Giraldo | 03/12 |
| PV-02 | Factory reset por botón USR (parcial; falta ciclo completo) | Juan Camilo Giraldo | 03/12 |
| PV-05 | Frescura/timeout: pérdida de nodo detectada en ≈22 s | Juan Camilo Giraldo | 07/12 |
| PV-06 | Malla Thread: 3 nodos + central; reconvergencia de ruta con 0.12 % de pérdida (≪8 s) | Juan Camilo Giraldo | 07/12 |
| PV-08 | 5 LEDs + panel web coherentes (falta carcasa) | Juan Camilo Giraldo | 02–07/12 |
| PV-13 | Banco Nodo 1: alimentaciones, relé, divisor (parcial) | [pend. cruzado] | 30/11 |

**Pendientes de ejecutar (PEND):**

| PV | Prueba | Qué falta |
|----|--------|-----------|
| PV-03 | Test unitario CBOR + PUT duplicados | Automatizar/ejecutar (en PC) |
| PV-10 | Rechazo de mensaje CoAP no autenticado | Cliente ajeno a la malla |
| PV-14 | Inspección mecánica final | Checklist + fotos del encapsulado |
| PV-15 | Auditoría documental y firmas | Cierre (RNF-07) |

> **Nota:** "observado en placa" NO es "aprobado". Para marcar **APROB** falta la verificación
> cruzada (firma de un integrante distinto del que implementó/ejecutó), según RNF-07.

## 1. Convenciones y responsabilidades

- **OBS-P**: resultado observado/referido con soporte en conversación, registro serial o medición, **pendiente de repetición cruzada**.
- **PEND**: requisito, código o procedimiento descrito, pero **prueba de aceptación no ejecutada o no entregada**.
- **APROB**: reservar exclusivamente para evidencia fechada y validación por un integrante distinto del implementador.
- **N/A**: ensayo fuera del alcance real de la maqueta; conservar trazabilidad con alternativa simulada.
- **I1**: Linux/BeaglePlay; **I2**: ESP32-C6 y protocolos; **I3**: hardware, interfaz y QA. Son **roles del repositorio, no nombres verificados**. Completar asignación real en [ROLES_Y_APORTES.md](ROLES_Y_APORTES.md).

El responsable de verificación debe ser distinto del de implementación. En pruebas colaborativas, identificar a la persona que realmente ejecutó y firmó cada caso; las parejas propuestas abajo **no constituyen firmas**.

## 2. Matriz principal

| ID | Requisitos | Tipo y procedimiento | Criterio cuantificable | Herramienta / evidencia | Implementa | Verifica | Estado al corte |
|---|---|---|---|---|---|---|---|
| PV-01 | RF-01, RNF-04 | Integración: BeaglePlay sin configuración; asistente de primer arranque, zona y red, primer dato sin consola | AP disponible <20 s y proceso <3 min (objetivos a medir) | navegador, cronómetro, `systemctl`, `iw`, capturas | David Henao | Juan Camilo Giraldo | **OBS-P** 03/12, verificado por Juan Camilo Giraldo: portal web de bring-up operativo (config WiFi + zonas + umbrales → `config.json`, aplica WiFi con iwctl). SoftAP fuera de alcance por decisión del equipo. Falta cronometraje <3 min con usuario externo y firma física |
| PV-02 | RF-02 | Integración: mantener USR ≥5 s y comprobar borrado y retorno al asistente | LEDs de confirmación, configuración limpia y nuevo bring-up | `gpiomon`, `journalctl`, `ls`, video | David Henao | Juan Camilo Giraldo | **OBS-P parcial** 03/12, verificado por Juan Camilo Giraldo: `factory-reset.service` detecta el botón USR (pulsación medida en log); borrado de WiFi+dataset+config implementado. Falta probar el ciclo completo con consola serie y firma física |
| PV-03 | RF-04/05 | Unitaria: CBOR y 3 `PUT CON` duplicados en actuadores | Trama <52 B; actuador sin conmutación errática, código 2.04 si procede | Unity/CMock o test nativo, Wireshark, `tcpdump` | I2 | I1 | **PEND** test automatizado |
| PV-04A | RF-04/05, RF-12 | Integración Nodo 1: la válvula arranca CERRADA (estado seguro), cierra ante gas/falla y **no reabre sola**; observar relé y pilotos | Estado «cerrado» = **LED rojo**; apertura solo tras rearme manual (ver PV-16); **no** extractor | simulación de entrada/orden, multímetro, video, log | David Henao | Daniela Barragán | ✅ **OBS-P 07/12** (verificado con Daniela Barragán presente): secuencia completa en placa — arranque CERRADA (LED rojo), rearme web → ABIERTA (verde), gas 0→36.9 % → `CIERRE electrovalvula` (rojo) + buzzer del Nodo 3; rearme rechazado con gas alto (hasta 81 %). Ver [bitácora](evidencias/bitacoras/PV-04A_valvula_nodo1.md). Pendiente firma física para APROB |
| PV-04B | RF-04/05 | Integración Nodo 2: condición de CO/temperatura con extractor `salida = local OR remota` + histéresis | Activación/desactivación por demanda local u orden remota; sin parpadeo; registrar tiempo | monitor serie, multímetro, cronómetro, video; pruebas unitarias | David Henao | Daniela Barragán | ✅ **OBS-P 07/12** (verificado con Daniela Barragán presente): CO 2→53.4 %; `Salida extractor=ON` a 18 % (local=1), luego la central también ordena (rem=1) → `local OR remota`; **ventilador giró físicamente** (cable de alimentación reconectado) y se detuvo al cesar; histéresis sin parpadeo. Ver [bitácora](evidencias/bitacoras/PV-04B_extractor_nodo2.md). Pendiente firma física para APROB |
| PV-05 | RF-06/11 | Integración de fallas: sensor inválido, pérdida de nodo y tiempo de frescura central | Sensor inválido alarma local; contrato 60 s/93 s central a demostrar por separado | log serial y luego OTBR/pcap + cronómetro | David Henao | Juan Camilo Giraldo | ✅ **OBS-P 07/12** (verificado por Juan Camilo Giraldo): además del sensor inválido del N3 (ver PV-11), se cronometró la **pérdida de nodo**: al desconectar el Nodo 1, la central lo marcó caído en **≈22 s** (coherente con `NODO_TIMEOUT_SEG=15 s` + sondeo `POLL_SEG=3 s`), reflejado en el panel. Ver [bitácora](evidencias/bitacoras/PV-05_PV-06_desconexion_reintegracion.md). Pendiente firma física para APROB |
| PV-06 | RF-03, RNF-02/03 | Integración Thread/OTBR; derribar router intermedio con ruta alternativa | Comunicación real SBC–ESP32, reconvergencia ≤8 s solo si topología lo permite | `ot-ctl`, CoAP, tcpdump, Wireshark, cronómetro | David Henao | Juan Camilo Giraldo | ✅ **OBS-P 07/12**, verificado por Juan Camilo Giraldo: 3 nodos en la malla con la central (canal 25, RCP ESP32-C6). Se derribó el **router intermedio** (Nodo 3, por el que enrutaban N1 y N2) con `ping6` continuo al Nodo 2: **826 tx / 825 rx = 0.12 % de pérdida** (un solo paquete, ≈0.2 s de interrupción), reconvergencia **muy por debajo de 8 s** gracias a la ruta alternativa directa a la central. También reintegración completa de un nodo en ≈17–18 s (PV-05). Ver [bitácora](evidencias/bitacoras/PV-06_reconvergencia_ruta.md). Pendiente firma física para APROB |
| PV-07 | RF-07 | Integración: sin central, forzar condición de riesgo y comprobar salida local y mensajería a otro nodo | Acción local independiente; mensaje entre nodos si diseño lo requiere | puerto serie, monitor físico, captura paquetes | David Henao | Juan Camilo Giraldo | ✅ **OBS-P 07/12** (verificado por Juan Camilo Giraldo): con la **central apagada** (BeaglePlay `poweroff`), la malla reeligió líder entre los nodos y cada nodo actuó de forma autónoma (extractor N2 por CO local; válvula N1 por gas/falla; baliza N3 local). Además se implementó y validó la **coordinación P2P entre nodos** por multicast realm-local (`ff03::1`, CoAP NON/CBOR cifrado): el Nodo 2 (CO) y el Nodo 1 (gas) anuncian emergencia y el Nodo 3 enciende la baliza sin central (`BALIZA ACTIVADA remota=0 local=0 malla=1`), con cese por frescura (TTL 8 s). Ver [bitácora](evidencias/bitacoras/PV-07_malla_p2p_sin_central.md) y [diseño](DISENO_MALLA_P2P.md). Pendiente firma física para APROB |
| PV-08 | RF-08, RNF-05 | Sistema: 5 LEDs de BeaglePlay + web y carcasas; comparar estados | Estado coherente; caja estable; interfaz accesible sin terminal | navegador, DevTools, fotografía, checklist | David Henao | Juan Camilo Giraldo | **OBS-P parcial** 02–07/12, verificado por Juan Camilo Giraldo: panel web operativo y 5 LEDs USR coherentes con los estados (se vio en las pruebas del 07/12 el LED ALARMA/FALLO encender con el Nodo 3 en falla y apagar al recuperar). Falta carcasa final |
| PV-10 | RF-10 | Integración: orden CoAP no autorizada o alterada | Rechazo sin alterar salida; registro en bitácora | cliente CoAP de prueba, Wireshark, logs | I2 | I3 | **PEND** autenticación |
| PV-11 | RF-11, RF-07 | **Banco N3:** observar consola serial USB; sin lectura válida MQ-7 activar alarma local; reconectar con fuente desconectada y observar recuperación | Mensajes `falla=1` + `baliza=ON`, LED/buzzer activos; retorno `falla=0` + `baliza=OFF` | monitor serial 115200, registro de consola aportado, observación física | David Henao | Daniela Barragán | ✅ **OBS-P 07/12** (verificado con Daniela Barragán presente): 3 estados en el panel — reposo `Alarma OFF` (sin falsa alarma), MQ-7 fuera → `FALLA REPORTADA` + `Alarma ON (local=1)` + LEDs ALARMA/FALLO + baliza/buzzer, MQ-7 reconectado → `LECTURA VALIDA` + `Alarma OFF`. Alarma `local=1 remota=0` = autonomía (RF-07). Ver [bitácora](evidencias/bitacoras/PV-11_alarma_nodo3.md). Pendiente firma física para APROB |
| PV-12 | RF-03 | Integración SBC–MCU: BeaglePlay intercambia telemetría y comandos CoAP con los 3 ESP32 | petición/respuesta capturada y salida física sincronizada | `tcpdump`, `ot-ctl`, `coap-client`, logs central | David Henao | Juan Camilo Giraldo | ✅ **OBS-P 07/12** (verificado por Juan Camilo Giraldo): captura `tcpdump` en `wpan0` (**278 paquetes**) durante una emergencia real por gas: GET `/env/air` a los 3 nodos, respuestas CBOR (len 42/47/36) y PUT de órdenes (len 22/18) con ACK. `.pcap` conservado en la BeaglePlay (no versionado por decisión del equipo). Ver [bitácora](evidencias/bitacoras/PV-12_captura_coap.md). Pendiente firma física para APROB |
| PV-13 | RF-12, RNF-06 | **Banco N1:** revisión alimentaciones, relé en reposo, LED rojo, L7805ACV | Contactos COM–NC cerrados, COM–NO abiertos, resistores nominales, ausencia de conexión 5V→3V3; confirmar OUT≈5 V **antes** de conectar cargas | multímetro, inspección y foto | I3 | I2 | **OBS-P parcial**, **sin autorización de energización**; ver [registro](evidencias/NODO1_DIAGNOSTICO_2026-11-30.md) |
| PV-14 | RNF-05/06 | Inspección mecánica y eléctrica final de 3 nodos; verificar estabilidad y encapsulado | sin contactos sueltos, caja, fijaciones, ventilación, acceso USB/reset, tolerancias eléctricas | multímetro, foto, inspección cruzada | I3 | I1 | **PEND** |
| PV-15 | RNF-07 | Auditoría documental: comprobar responsables, versiones, resultados, fotos, reporte IA y video | Todos los casos trazables, autor/verificador distintos, estado sincero | Git log, README, lista de evidencias | I3 | I2 | **PEND** cierre |
| PV-16 | RF-12 | Rearme manual de la válvula del Nodo 1 desde el panel web: pulsar el botón con y sin condición de peligro vigente | Con zona segura: la central envía `/act/cutoff 0` y la válvula abre (telemetría `v=0`). Con peligro: el nodo rechaza (4.03) y la válvula sigue cerrada. Nunca hay reapertura automática | navegador, monitor serie, log de la central, pruebas unitarias | David Henao | Daniela Barragán | ✅ **OBS-P 07/12** (verificado con Daniela Barragán presente): las **dos ramas** en placa — apertura con gas bajo (`Valvula ABIERTA`, LED verde) y rechazo con gas alto (hasta 81 %, la válvula siguió CERRADA). Ver [bitácora](evidencias/bitacoras/PV-16_rearme_valvula.md). Pendiente firma física para APROB |

**Importante:** El firmware contiene manejadores CoAP; su presencia en código no equivale a probar el intercambio real. En las sesiones del 03–04/12 **sí** se observó la central sondeando por CoAP y la mensajería de emergencia end-to-end (emergencia N2 → buzzer N3 vía central); queda pendiente la captura de red (`tcpdump`/Wireshark) para el cierre cruzado. El botón de rearme (PV-16) está implementado y probado en unitarias, pero su efecto físico sobre el relé del Nodo 1 está **pendiente de validación en placa**.

## 3. Registro de mediciones disponible

### Nodo 1 — ensayo eléctrico, sin alimentación

| Punto/caso | Observación reportada | Interpretación |
|---|---|---|
| Línea +5 V–GND en continuidad | Inicialmente OL | No mostró corto franco en esa modalidad; más tarde sí se midió carga resistiva |
| GND del ESP32 / sensor MQ / DC− del relé | continuidad en los tres | Retorno común comprobado |
| +5 V–DC+ del relé | continuidad | Positivo del relé conectado a riel |
| COM–NC y COM–NO, contactos aislados | pita / OL | Normal para relé sin energizar |
| Resistencia LED rojo | 0,335 kΩ (≈335 Ω) | Compatible con nominal 330 Ω |
| NC → resistencia → ánodo rojo | ≈330 Ω | Hay resistor en el camino observado |
| Cátodo rojo → GND | continuidad | Retorno del LED conectado |
| L7805ACV IN/GND/OUT | continuidad a 12V/GND/5V | Cableado correspondientemente identificado |
| Electrolítico de entrada | 25 V o más; + a IN, − a GND | Compatible con entrada de 12 V; revisar calidad de soldaduras |
| Electrolítico de salida 100 µF | 25 V o más; + a OUT, − a GND | Compatible con salida de 5 V |
| OUT +5 V–GND / MQ VCC–GND | ≈35 Ω en ambos | Carga/conducción compartida; **sin aislar no se identifica origen** |
| IN +12 V–GND | OL o alta resistencia | Sin cortocircuito franco detectado |
| OUT +5 V–pin 3V3 | lecturas inconsistentes (0 Ω inicial, luego variables) | **No descarta cableado accidental**; revisar físicamente |

**No consta:** salida de 5 V energizada y medida en esta secuencia, consumo, disipación, verificación de nivel de IN, activación del relé, LEDs verde/rojo simultáneos ni verificación cruzada.

**Observación de lectura del sensor MQ-6 (David Henao / Juan Camilo Giraldo, 30/11):** con el
nodo energizado y el MQ-6 conectado, la telemetría serial mostró en aire limpio ~5–7 % y, al
acercar un encendedor (fuga simulada, sin llama), el índice subió de forma progresiva hasta
~99 %, cruzando los umbrales de alerta (28 %) y corte (35 %); `falla=0` estable y arranque
`boot:0x6e`. Nivel **OBS-P**: confirma la cadena sensor→ADC→índice→umbrales del firmware; la
conmutación física del relé/válvula por orden de la central y la verificación cruzada quedan
pendientes.

### Nodo 3 — ensayo serial y desconexión (30/11)

- **115200 baudios por interfaz USB-serie CH343** en registro histórico; plataforma y puerto originales conservados en el archivo de evidencia. Repetición bajo Linux pendiente de registrar.
- Estado normal: `CO=7.0%`, luego `CO=6.8%`, `baliza=OFF (rem=0 loc=0) falla=0`.
- Con MQ-7 retirado: `MQ-7 implausible (0 mV)`, `BALIZA ACTIVADA (remota=0 local=1)`, `falla=1` y el equipo observó luz y sonido.
- Tras reconexión del MQ-7: `baliza=OFF`, `falla=0`; el usuario confirmó explícitamente que el apagado siguió a la reconexión.
- Los anuncios OpenThread se observaron, **sin evidencia aún de entrega de CoAP a la BeaglePlay**.
- El sensor NO está calibrado en ppm; el índice del firmware no es concentración porcentual.

### Central BeaglePlay — puesta en marcha (David Henao / Juan Camilo Giraldo, 02–03/12)

- **OpenThread POSIX** compilado en la BeaglePlay (Debian 13); binarios `ot-daemon` y
  `ot-ctl` en `~/openthread/build/posix/src/posix/`.
- **RCP:** 4.ª ESP32-C6 flasheada con `ot_rcp` (ESP-IDF), conectada por USB. `ot-daemon`
  reporta `RCP version: openthread-esp32/...; esp32c6` e interfaz `wpan0`.
- **Malla:** `ot-ctl state` → `leader`; dataset activo con canal 25, PAN ID `0x1234`, red
  `SCI-Combustion`, network key común; prefijo mesh-local `fda6:33e6:935e:c4df::/64`.
  Persistencia en `/var/lib/openthread/` verificada: tras reiniciar el servicio vuelve solo
  a `leader`.
- **Servicios systemd** `active (running)` y `enabled`: `ot-daemon`, `central-sci`,
  `factory-reset`.
- **Panel web** (FastAPI) accesible en `http://<IP>:8080/`: muestra malla `leader`, LEDs y
  "sin nodos todavía" (opera en vacío sin nodos). LED SISTEMA (usr0) encendido.
- **Factory reset (RF-02):** el servicio detecta el botón USR (`/dev/input/event1`,
  keycode 0x100); en el log se observó `presionado`/`cancelado` ante pulsaciones breves.
- **Bring-up (RF-01):** con `config.json` ausente, el panel muestra el formulario; al guardar
  (zonas + umbrales) se escribió `config.json` con `configurado: true` y el panel pasó a modo
  tablero. Umbral `co_alarma` editado de 45 a 40 desde la web y persistido.
- **Pendiente:** unir los 3 nodos reales (telemetría CoAP y actuación end-to-end), SoftAP para
  bring-up sin WiFi previo, y verificación cruzada. Nivel **OBS-P**.

## 4. Cómo aprobar cada fila antes de la sustentación

Para cada prueba, completar una bitácora mínima:

```text
ID de prueba:
Fecha/hora:
Commit probado (SHA):
Placa + fuente + conexión:
Persona que implementó:
Persona que verificó (distinta):
Instrumentos y rangos:
Paso a paso ejecutado:
Dato(s) obtenido(s):
Criterio aplicado:
Resultado: APROB / FALLÓ / PEND / OBS-P
Evidencia relativa: docs/evidencias/...
Observaciones o incidencias:
```

No marcar APROB sin esa evidencia; repetir cualquier prueba de hardware sin conectar o desconectar periféricos con el circuito energizado. Evitar generar o liberar gases peligrosos para la demostración académica.
