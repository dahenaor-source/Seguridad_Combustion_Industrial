# Manual de usuario y procedimientos — TunnelSafe Mesh

**Versión documental 03/12/2026.** **Estado:** la central (BeaglePlay) tiene el **portal web de
configuración (RF-01)** y el **factory reset por botón USR (RF-02)** implementados y observados
en banco; la **integración con los 3 nodos** (telemetría y actuación end-to-end) y la
verificación cruzada quedan pendientes. Los procedimientos de las §3 y §5 describen el
funcionamiento real; el estado por caso está en la matriz de verificación.

## 1. Público y seguridad

Dirigido a operador no experto que instala una **maqueta académica** en una mesa de demostración. Nunca conectarla a hornos, tuberías o válvulas reales de combustible. No crear atmósferas inflamables ni producir CO para demostración. Los indicadores de gas son índices de señal, no ppm certificados. Mantener fuentes desconectadas antes de modificar conexiones.

## 2. Partes principales

| Equipo | Función visible | Comprobación necesaria |
|---|---|---|
| BeaglePlay | Unidad central Linux: 5 LEDs USR de estado, panel web (puerto 8080), botón USR de reset | acceso por WiFi o USB-C (`192.168.7.2`); RCP ESP32-C6 por USB |
| N1 | Sensor de gas combustible + relé con **dos LEDs que simulan válvula** | los LEDs no prueban seguridad de gas real |
| N2 | Sensor de CO, temperatura BMP180 y extractor demostrativo | coherencia de umbral y extractor físico |
| N3 | Sensor de CO, LED convencional + buzzer | en banco se observó alarma local y recuperación |

## 3. Bring-up: configuración desde la web (RF-01)

La central se configura desde un **portal web** servido por la BeaglePlay en el puerto
**8080**. Al primer arranque (o tras un factory reset) no hay configuración guardada y el
portal muestra un **formulario** para definir la red WiFi, los nombres de zona y los umbrales
de cada nodo. Al guardar, la BeaglePlay se conecta a la WiFi indicada y pasa a modo panel.

### 3.1 Cómo llegar al portal en un sitio nuevo (sin WiFi configurado)

Como la central aún no conoce la WiFi del sitio nuevo, se accede al portal por el **cable
USB-C** (no requiere WiFi ni consola de comandos):

1. Conectar el **USB-C de la BeaglePlay a un PC** con un cable de datos y alimentar la central.
2. El PC reconoce la BeaglePlay como un adaptador de red USB (la central queda en la IP fija
   **`192.168.7.2`**).
3. Abrir en el navegador del PC:  **`http://192.168.7.2:8080/`**
4. En el formulario, escribir el **nombre (SSID) y la contraseña de la WiFi** del sitio, los
   nombres de zona y, si se desea, ajustar los umbrales.
5. Pulsar **«Guardar y aplicar»**. La central guardará la configuración y se conectará a esa WiFi.
6. A partir de ahí, el panel queda accesible por WiFi en `http://<IP_de_la_central>:8080/`
   (la IP que el router le asigne; también se puede seguir viendo por USB en `192.168.7.2`).

### 3.2 Reconfigurar cuando ya está en una red

Si la central ya está en una WiFi y el PC está en la misma red, se entra directo a
`http://<IP_de_la_central>:8080/` y se usa el enlace **«Reconfigurar»** del panel (o
`http://<IP>:8080/config`) para cambiar WiFi, zonas o umbrales.

> **Nota de alcance:** la central **no crea su propia red WiFi** (no hay SoftAP), por eso la
> primera configuración en un sitio nuevo se hace por **USB-C** (vía §3.1) o, alternativamente,
> por consola serie. Es una decisión de diseño del equipo; no afecta la operación una vez
> configurada. Las redes institucionales pueden tener *aislamiento de clientes* que impida
> ver el panel por WiFi entre dos equipos; en ese caso usar la vía USB-C.

## 4. Operación normal

- El panel muestra la condición de cada nodo y marca errores de sonda, telemetría atrasada o pérdida de comunicación.
- N1: verde = contacto del relé que **simula** válvula abierta; rojo = contacto que simula cerrada **mientras haya 5V**. Si se pierde alimentación ambos estarán apagados. La válvula **arranca cerrada** (estado seguro) y **no se reabre sola** (ver §4.1).
- N2: controla un extractor de maqueta ante una condición lógica de CO/temperatura. El extractor responde a la **lógica local del nodo O a una orden remota** de la central (`salida = local OR remota`). No representa ventilación segura en instalación real.
- N3: LED convencional y buzzer señalan alarma por orden o condición local; prueba local completada parcialmente. La central también dispara la alarma cuando la válvula del Nodo 1 cierra **por una causa** (gas o falla de sonda).
- Si ocurre falla o comportamiento inesperado, detener demostración y solicitar inspección; no modificar soldaduras mientras haya energía.

### 4.1 Rearmar / abrir la válvula del Nodo 1 (RF-12)

La válvula del Nodo 1 arranca **cerrada** y, una vez que cierra (por gas o por falla de sonda),
**no se reabre automáticamente**: abrir el gas es un **acto deliberado del operador**. Desde el
panel web:

1. En el panel (`http://<IP>:8080/`), localizar la sección **«Control del operador»**.
2. Verificar en la fila del Nodo 1 que la condición de riesgo ya cesó (sin falla de sonda y gas
   por debajo del corte). El panel avisa si hay peligro vigente.
3. Pulsar **«Rearmar / Abrir válvula del Nodo 1»**.
4. La central envía la orden de apertura (`/act/cutoff 0`) al nodo. **El nodo puede rechazarla**
   (respuesta 4.03) si aún detecta peligro; en ese caso la válvula sigue cerrada por seguridad.
5. El resultado se refleja en la telemetría del Nodo 1 (válvula ABIERTA) y en el historial de
   «Últimas órdenes».

> La reapertura nunca es automática ni la ordena la central por su cuenta: solo ocurre tras
> pulsar este botón. Es un requisito de seguridad del equipo.

## 5. Factory reset por botón USR (RF-02)

La central tiene un servicio (`factory-reset.service`) que vigila el **botón USR** de la
BeaglePlay. Para restablecer la central a "de fábrica" (por ejemplo, al llevarla a un sitio
nuevo o reasignar zonas):

1. Con la central encendida, **mantener pulsado el botón USR durante al menos 5 segundos**.
2. Los **5 LEDs USR parpadean** como confirmación de que el reset se está ejecutando.
3. La central borra la **WiFi guardada**, el **dataset de la malla Thread** y su
   **configuración** (`config.json`), y reinicia sus servicios.
4. Al volver, la central queda **sin configurar**: el portal mostrará de nuevo el formulario
   de bring-up (§3). Reconfigurar siguiendo §3.1 (por USB-C).

**Qué borra y qué no:** elimina únicamente la configuración de red, el dataset Thread y los
ajustes de la central; **no** toca el sistema operativo ni los programas. Si se suelta el
botón antes de 5 s, el reset **se cancela** y no pasa nada.

> Tras el factory reset se pierde la conexión WiFi (es lo esperado). Para reconfigurar,
> usar la vía **USB-C** del apartado §3.1.

## 6. Mantenimiento y solución de problemas

| Síntoma | Comprobación sin peligros |
|---|---|
| Linux no detecta el puerto de Nodo 3 | Revisar `/dev/serial/by-id/`, `dmesg`, el cable USB, los permisos y la alimentación aislada |
| `idf.py` no encontrado | Activar el entorno con `. "$HOME/esp/esp-idf/export.sh"`; el monitor solo observa el firmware grabado |
| `MQ-7 implausible (0 mV)` | Revisar sensor y divisor con fuentes apagadas; no interpretar índice CO como ppm |
| LED N1 no enciende | Revisar 330 Ω, polaridad, continuidad del cátodo y COM/NC/NO con fuente apagada |
| Nodo sin telemetría en web | Revisar BeaglePlay/OTBR/CoAP al integrarlos; anuncios RF no equivalen a enlace operativo |
| L7805ACV muy caliente | Desconectar, revisar corriente y disipación; es regulador **lineal** de 12→5 V |

## 7. Evidencias de usabilidad por completar

- [ ] Fotografía de señalización de todos los controles.
- [ ] Video de un usuario no técnico realizando bring-up.
- [ ] Video de factory reset y nuevo bring-up.
- [ ] Capturas del panel web en estado normal, alarma y falla.
- [ ] Nombre, hora, duración, errores y responsable de verificación de PV-01/PV-02.
