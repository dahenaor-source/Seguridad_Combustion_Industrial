# Documentación — Seguridad de Combustión Industrial (TunnelSafe Mesh)

**Documento consolidado del proyecto.** Reúne en un solo lugar la descripción del sistema,
los tres nodos, la arquitectura, los requerimientos, la matriz de verificación, el estado de
la central BeaglePlay y las observaciones de banco del equipo.

**Equipo:** David Henao · Juan Camilo Giraldo
**Corte:** 03/12/2026 · **Repositorio:** `Seguridad_Combustion_Industrial` (rama `main`)

> **Avance al corte:** los 3 nodos están validados en banco y la **unidad central
> BeaglePlay** ya está montada por completo a nivel de software: malla Thread (OpenThread +
> RCP), demonio con lógica diferenciada, panel web, 5 LEDs, factory reset por botón (RF-02) y
> configuración por web (RF-01), todo como servicios systemd permanentes. La persistencia se
> verificó reiniciando la placa (los servicios y la malla vuelven solos). Queda la
> **integración end-to-end** con los 3 nodos conectados (y la verificación cruzada).

> **Alcance:** prototipo académico de Linux embebido / IoT para monitoreo atmosférico y
> respuesta diferenciada en recintos con hornos y calderas a gas natural o GLP. No es un
> detector industrial certificado. Los índices de los sensores MQ son valores experimentales
> 0–100, **no ppm calibradas**.

---

## 1. Idea del sistema

En salas de hornos (cerámica, vidrio, metales) y cuartos de calderas a gas, los riesgos
atmosféricos dependen de la química de la combustión. El sistema aplica **mitigación
diferenciada** según el gas detectado:

| Riesgo | Gas | Acción de seguridad |
|--------|-----|---------------------|
| **Combustión incompleta** | CO (monóxido de carbono) | **Extracción forzada** + alarma |
| **Fuga de combustible sin quemar** | CH₄ / GLP | **Cortar el gas** (electroválvula NC) + evacuación. **NO** encender extractores (riesgo de chispa) |

**Fail-safe inverso:** si un nodo pierde comunicación o falla una sonda, el sistema pasa a
**estado seguro** (corte de gas o extracción según la zona) en vez de quedarse esperando.

Arquitectura distribuida: unidad central **BeaglePlay** (Linux embebido) + malla
**Thread (IEEE 802.15.4)** con nodos **ESP32-C6** que hablan **CoAP sobre UDP/IPv6** con
payloads **CBOR**. Canal de desarrollo: **25 (2475 MHz)**.

---

## 2. Topología de nodos

| Nodo | Zona | Sensores | Actuador | Recurso CoAP |
|------|------|----------|----------|--------------|
| **Central** | Caseta / tablero | — | 5 LEDs de estado + panel web | — |
| **Nodo 1** | Tren de gas / quemadores | MQ-6 (CH₄/GLP) | Relé → electroválvula NC (simulada con LEDs verde/rojo) | `/act/cutoff` |
| **Nodo 2** | Cuerpo del horno / chimenea | MQ-7 (CO) + BMP180 GY-68 (I²C, temperatura) | Relé → extractor | `/act/extractor` |
| **Nodo 3** | Pasillo de operarios | MQ-7 (CO) | Buzzer + baliza LED | `/act/alarm` |

---

## 3. Nodo 1 — Tren de gas (corte de suministro)

- **Hardware:** ESP32-C6 + **MQ-6** (ADC GPIO2) + relé (GPIO4, disparo en LOW) + pilotos
  LED verde/rojo que **simulan** la electroválvula NC (no hay solenoide físico).
- **Umbrales (firmware):** alerta de gas 28 %, corte 35 %; filtro antifallas de 3 lecturas;
  plausibilidad ADC 50–3250 mV.
- **Lógica:** ante fuga o pérdida de energía, el relé desenergiza y la válvula NC cierra el
  gas. Este nodo **nunca** enciende extractores (evita chispa en atmósfera explosiva).
- **Arranque y rearme (sin reapertura automática):** la válvula **arranca CERRADA** (estado
  seguro) y, una vez cerrada por gas o por falla de sonda, **no se reabre sola**. La apertura
  es un **acto deliberado del operador**: un botón del panel web ("Rearmar / Abrir válvula del
  Nodo 1") hace que la central envíe `PUT /act/cutoff 0`. El nodo rechaza el rearme (4.03) si
  aún hay condición de peligro (sonda en falla o gas sobre el umbral de corte). Cuando la
  válvula cierra **por una causa** (gas o falla de sonda), la central además avisa al pasillo
  (Nodo 3) para evacuación; el estado cerrado inicial, sin causa, no dispara esa alarma.
- **Observación de banco (David Henao · Juan Camilo Giraldo, 30/11/2026):** con el MQ-6 real,
  en aire limpio la lectura queda en ~5–7 %, y con un encendedor (fuga simulada, sin llama)
  el índice sube de forma limpia hasta ~99 %, cruzando los umbrales de alerta (28 %) y corte
  (35 %). La radio Thread levanta en Canal 25, el nodo se vuelve `leader` y registra los
  recursos CoAP `/env/air` y `/act/cutoff`. `falla=0` estable. Arranque limpio
  `boot:0x6e`. La **conmutación física de la válvula/LEDs** depende de recibir la orden
  `/act/cutoff` desde la central (pendiente de integración).
- **Detalle de firmware y cableado:** [firmware/nodo1_tren_gas/README.md](../firmware/nodo1_tren_gas/README.md)
- **Diagnóstico eléctrico:** [docs/evidencias/NODO1_DIAGNOSTICO_2026-11-30.md](../docs/evidencias/NODO1_DIAGNOSTICO_2026-11-30.md)

---

## 4. Nodo 2 — Horno / Chimenea (extracción)

- **Hardware:** ESP32-C6 + **MQ-7** (CO, ADC GPIO3) + **BMP180 (GY-68)** por I²C
  (SDA GPIO6 / SCL GPIO7, dirección `0x77`) + relé (GPIO5) para el ventilador extractor.
- **Umbrales (firmware):** CO alerta 15 %, extractor ON 18 %, apagado 12 % (histéresis),
  alerta térmica 60 °C.
- **Control del extractor — `salida = local OR remota`:** el relé enciende si lo pide la
  **lógica local** del nodo (su propia histéresis de CO/temperatura) **o** una **orden remota**
  de la central. Las dos demandas se combinan con OR (`extractor_control.h`), de modo que la
  orden remota no se pierde ni se convierte en demanda local; esto evita el parpadeo sin
  sacrificar la autonomía del nodo. La central ordena el extractor según los umbrales editables
  por web. Cubierto por pruebas unitarias (Python y C) en `tests/`.
- **Driver BMP180 propio:** escrito a mano por I²C (chip id `0x55`, lee los 11 coeficientes
  de calibración de fábrica y aplica la fórmula de compensación de temperatura). El BMP180
  **no mide humedad**: la clave CBOR `h` queda en 0, reservada para compatibilidad con la
  central.
- **Observación de banco (David Henao · Juan Camilo Giraldo, 30/11/2026):** con MQ-7 y
  extractor reales, el ciclo completo se observó de forma repetida: el CO sube → el extractor
  enciende al cruzar 18 % → al disiparse el gas el índice baja → el extractor se apaga al bajar
  de 12 % (histéresis). El BMP180 inicializa correctamente (`BMP180 (GY-68) inicializado
  correctamente`) y entrega temperatura real. `falla=0` estable.
- **Historia:** el montaje esperaba originalmente un BME680; al confirmar que el sensor físico
  era un BMP180 (GY-68), se reemplazó el driver. Cambio commiteado en `main`.
- **Detalle de firmware y cableado:** [firmware/nodo2_horno/README.md](../firmware/nodo2_horno/README.md)

---

## 5. Nodo 3 — Pasillo / Baliza de evacuación

- **Hardware:** ESP32-C6 + **MQ-7** (CO, ADC GPIO3) + buzzer (GPIO10) + baliza LED (GPIO11,
  LED convencional como simulación del LED de potencia definitivo).
- **Umbrales (firmware):** alarma CO 45 %, apagado 30 % (histéresis); parpadeo de emergencia
  cada 150 ms.
- **Lógica:** la baliza (LED + buzzer) se activa por alarma **local** (CO alto en el pasillo)
  o **remota** (orden `/act/alarm` de la central). También opera como router Thread de
  respaldo de la malla.
- **Observación de banco (David Henao · Juan Camilo Giraldo, 30/11/2026):** con el MQ-7 real,
  en estado normal la lectura es baja (`baliza=OFF`, `falla=0`). Al retirar el sensor el nodo
  marca `MQ-7 implausible`, activa la alarma local (`falla=1`, `baliza=ON`) con LED y buzzer,
  y al reconectar el sensor la alarma se apaga (`falla=0`, `baliza=OFF`). El parpadeo de
  emergencia (150 ms) se observó en banco.
- **Incidencia resuelta:** una placa quedaba en `waiting for download` (`boot:0x74`). Se
  determinó que la causa era **física** (un cortocircuito intermitente 5V↔GND en el montaje
  que arrastraba el pin de strapping GPIO9 a nivel bajo), **no el firmware**. Con el montaje
  corregido, el nodo arranca y funciona.
- **Nota de montaje:** se usa un **LED convencional** como simulación del LED de potencia /
  baliza industrial. En la versión final se sustituiría por el LED de alto brillo con su
  resistencia (220–330 Ω).
- **Detalle de firmware y cableado:** [firmware/nodo3_pasillo/README.md](../firmware/nodo3_pasillo/README.md)
- **Registro serial:** [docs/evidencias/NODO3_PRUEBA_SERIAL_2026-11-30.md](../docs/evidencias/NODO3_PRUEBA_SERIAL_2026-11-30.md)

---

## 6. Central BeaglePlay — estado y plan

La unidad central corre **Debian 13 (trixie)**. Debe unirse a la malla Thread mediante un
**Radio Co-Processor (una 4.ª ESP32-C6 flasheada con `ot_rcp`)** y coordinar a los nodos
por CoAP, además de ofrecer panel web, 5 LEDs de estado e instrumentación.

La central corre **tres servicios systemd** permanentes (arrancan solos en cada boot):
`ot-daemon.service` (malla Thread), `central-sci.service` (demonio + panel web + LEDs) y
`factory-reset.service` (botón USR). El código está en
[`beagleplay/central/`](../beagleplay/central/README.md), en **Python 3**.

**Hecho y verificado en banco (David Henao · Juan Camilo Giraldo, 02–03/12/2026):**
- Acceso por consola serie (CP2102, 115200 8N1) y por **SSH** (WiFi con `iwd`).
- Desactivado el servicio del proyecto anterior (osciloscopio) para liberar recursos.
- **OpenThread POSIX compilado** (`ot-daemon` + `ot-ctl`) con CoAP, Border Router, SRP y
  Energy Scan.
- **4.ª ESP32-C6 flasheada como RCP** (`ot_rcp`), conectada por USB → `/dev/ttyACM0`.
  `ot-daemon` detecta el RCP y crea la interfaz `wpan0`.
- **Malla Thread creada:** BeaglePlay como `leader` en **Canal 25**, con dataset fijo
  (PAN ID `0x1234`, red `SCI-Combustion`, network key común), **persistido** en
  `/var/lib/openthread/` y restaurado automáticamente en cada arranque.
- Los **3 nodos** llevan ese mismo dataset fijo en su firmware, de modo que al encenderlos
  se unirán solos a la malla de la central.
- **Demonio Python** (`central.py`): descubre nodos por `ot-ctl`, sondea `/env/air` por CoAP,
  aplica la lógica diferenciada y envía `/act/cutoff` · `/act/extractor` · `/act/alarm`.
- **Panel web** (FastAPI) operativo: estado de malla, nodos, LEDs y acciones (auto-refresco).
- **5 LEDs de estado** usando los LEDs integrados **USR0–USR4** de la BeaglePlay (por sysfs).
- **Factory reset por botón USR (RF-02):** pulsación ≥5 s → borra WiFi + dataset + config,
  parpadea los 5 LEDs y reinicia los servicios. Ciclo completo verificado en banco (03/12,
  con evidencia en log).
- **Malla Thread automática (sin CLI):** la central usa un **dataset fijo** del sistema (el
  mismo que los nodos en firmware) y lo **recrea sola al arrancar** si falta. Tras un factory
  reset, la malla vuelve sola a la misma red; el usuario nunca usa `ot-ctl`.
- **Bring-up / configuración web (RF-01):** si no hay `config.json`, el panel muestra un
  formulario para definir **WiFi, nombres de zona y umbrales** de cada nodo; al guardar se
  aplica el WiFi (`iwctl`) y el demonio toma los umbrales sin reiniciar. Verificado en banco;
  se accede al portal por USB-C (`http://192.168.7.2:8080/`) o por WiFi.
- **Energy Scan** de canal **implementado** (`thread_mesh.energy_scan()`) pero **no usado para
  selección automática**: el canal es **fijo (25)** en el dataset. El canal dinámico real
  requería *joining* de los nodos (más complejo) y no se abordó **por tiempo**; el scan queda
  como herramienta de diagnóstico. Mejora futura.

**Pendiente:**
1. **Integración end-to-end** con los 3 nodos conectados: reflashear, verificar que se unen
   a la malla (`ot-ctl child/router table`), leer su telemetría real en el panel y comprobar
   que la lógica actúa (aquí se valida por fin la conmutación de válvula/LEDs del Nodo 1).
2. Verificación cruzada de todo lo anterior según la matriz.

**Fuera de alcance (decisión del equipo):** el **SoftAP** (que la BeaglePlay levante su
propia red WiFi para configurarse sin red previa) se descartó. El bring-up se hace por el
portal web con la BeaglePlay en una red conocida; el SoftAP exigía reconfigurar la red del
sistema con riesgo de dejar la placa incomunicada, y **no es un requisito del curso**. Queda
como posible mejora futura.

- **Detalle:** [beagleplay/README.md](../beagleplay/README.md) ·
  [beagleplay/central/README.md](../beagleplay/central/README.md)

---

## 7. Documentos del proyecto

Esta carpeta consolida y enlaza toda la documentación. Los documentos de referencia viven en
`docs/` (estructura de entregables académicos) y en los README de cada nodo:

| Documento | Contenido |
|-----------|-----------|
| [Arquitectura](../docs/ARQUITECTURA.md) | Visión general, bloques, hardware por nodo, lógica de mitigación, gestión del canal Thread |
| [Requerimientos](../docs/REQUERIMIENTOS.md) | Requerimientos funcionales (RF) y no funcionales (RNF), criterios de validación |
| [Matriz de verificación](../docs/MATRIZ_DE_VERIFICACION.md) | Plan de pruebas PV-01…PV-15, convenciones OBS-P/PEND/APROB, registro de mediciones |
| [Manual de usuario](../docs/MANUAL_USUARIO.md) | Bring-up, factory reset y operación (especificación por validar en BeaglePlay) |
| [Roles y aportes](../docs/ROLES_Y_APORTES.md) | Reparto de trabajo del equipo |
| [Uso de IA](../docs/USO_IA.md) | Declaración y verificación del contenido asistido por IA |
| [Guía de compilación](../docs/GUIA_COMPILACION.md) | Compilar y flashear los nodos (Ubuntu + ESP-IDF) |
| [Evidencias](../docs/evidencias/README.md) | Fotos, logs, video y guía del video demostrativo |
| [Central (demonio Python)](../beagleplay/central/README.md) | Demonio, panel web, 5 LEDs USR, factory reset (RF-02), bring-up web (RF-01) |
| [README del Nodo 1](../firmware/nodo1_tren_gas/README.md) | Pines, cableado, recursos CoAP, lógica, pruebas |
| [README del Nodo 2](../firmware/nodo2_horno/README.md) | Pines, cableado, recursos CoAP, lógica, pruebas |
| [README del Nodo 3](../firmware/nodo3_pasillo/README.md) | Pines, cableado, recursos CoAP, lógica, pruebas |
| [README de la BeaglePlay](../beagleplay/README.md) | Integración de la central, pendientes, instrumentación |

---

## 8. Criterio de evidencia

El proyecto distingue tres niveles para no sobredeclarar resultados:

- **OBS-P** — observado en banco por el equipo, **pendiente de repetición cruzada** por un
  verificador distinto del implementador.
- **PEND** — descrito o codificado, pero sin prueba de aceptación ejecutada.
- **APROB** — reservado para evidencia fechada y verificada por un integrante distinto de
  quien implementó.

Las observaciones de banco de este documento (nodos 1, 2 y 3) corresponden a pruebas
realizadas por **David Henao y Juan Camilo Giraldo** el 30/11/2026 y están en nivel **OBS-P**:
los nodos respondieron correctamente en las pruebas propias; la verificación cruzada y la
integración con la central quedan pendientes. El detalle y el estado por caso están en la
[matriz de verificación](../docs/MATRIZ_DE_VERIFICACION.md).

---

## 9. Estructura del repositorio

```text
README.md                         # portada del repositorio
documentacion/
  README.md                       # este documento consolidado (índice maestro)
firmware/
  nodo1_tren_gas/                 # Nodo 1 (ESP-IDF, ESP32-C6)
  nodo2_horno/                    # Nodo 2 (ESP-IDF, ESP32-C6)
  nodo3_pasillo/                  # Nodo 3 (ESP-IDF, ESP32-C6)
beagleplay/
  README.md                       # unidad central Linux (integración, pendientes)
  central/                        # demonio Python de la central
    central.py  web.py  config.py  thread_mesh.py  leds.py  factory_reset.py
    central-sci.service  factory-reset.service  README.md
docs/
  ARQUITECTURA.md  REQUERIMIENTOS.md  MATRIZ_DE_VERIFICACION.md
  MANUAL_USUARIO.md  ROLES_Y_APORTES.md  USO_IA.md  GUIA_COMPILACION.md
  evidencias/                     # fotos, logs, video
  ia/                             # resultados de chats
```
