# Diagnóstico de los nodos y del panel central

> **Actualización del 04/12:** este diagnóstico se preparó sobre `main`. Después
> se identificó que la BeaglePlay ejecutaba `integra/thread-mesh-central` en
> `1bf46a8`. La revisión r2 añade compatibilidad con su dataset privado y CLI;
> seguir [INTEGRACION_RAMA_THREAD.md](INTEGRACION_RAMA_THREAD.md) antes de desplegar.


**Sesión:** 3 de diciembre de 2026, hora de Colombia. **Base revisada:** `ee581b51d4192af5847f4e126a4098cde5c31483`.
**Alcance:** revisión del repositorio, captura y observaciones del equipo; propuesta de corrección y aceptación en banco. Las pruebas físicas de esta revisión están pendientes.

- [Nodo 1](../firmware/nodo1_tren_gas/README.md) · [Nodo 2](../firmware/nodo2_horno/README.md) · [Nodo 3](../firmware/nodo3_pasillo/README.md)
- [Central BeaglePlay](../beagleplay/central/README.md) · [Matriz de verificación](MATRIZ_DE_VERIFICACION.md) · [Compilación en Ubuntu](GUIA_COMPILACION.md)

## 1. Evidencia y diagnóstico

| Elemento | Confirmado | Lo que todavía requiere comprobación |
|---|---|---|
| Central | El equipo accede por USB a `http://192.168.7.2:8080/` y ha observado los tres nodos | Versión exacta de los procesos y del firmware cargado |
| Nodo 1 | El equipo confirmó **MQ-6** y válvula **simulada con LEDs** | Tensiones con jack/USB, señal AO y correspondencia física del relé |
| Nodo 2 | Con umbral web 6, el ventilador llegó a arrancar al observar índice 29 | Cronología del índice, orden remota y salida; 29 no es un umbral codificado en la base revisada |
| Nodo 3 | La captura muestra `c=2,a=1,f=1` | Tensión ADC durante el fallo y posible caída de alimentación |
| Hora | El equipo confirmó zona del sistema UTC y sincronización NTP activa | El panel anterior no identificaba zona ni fecha del evento |
| Servicio | Se observó el proceso PID 678 y la ruta de trabajo esperada | Ese PID es histórico; que la ruta coincida no demuestra identidad del código cargado |

En la captura, Nodo 1 estaba desconectado deliberadamente: `CAIDO` era coherente. Sus valores retenidos no describían una medición actual. Nodo 2 mostraba `c=1,T=24,x=0,f=0`, compatible con ausencia de demanda en ese instante. Nodo 3 respondía a la red, pero reportaba fallo de sensor: comunicación y calidad de medida son estados diferentes.

### Nodo 1: MQ-6 y simulación de válvula

MQ-6 está orientado a gases combustibles como LPG, butano/propano y metano; no convierte este montaje en un medidor de CO [1]. El índice `g` es una normalización eléctrica de 0 a 100, sin equivalencia demostrada a ppm o porcentaje de gas.

El firmware arranca con corte solicitado y no abre automáticamente al conectar USB. `v=1` significa corte lógico solicitado, no un contacto físicamente verificado. Los LEDs necesitan su alimentación y conexión COM/NO/NC: ambos apagados no demuestran un cierre.

No existe una rama del programa que cambie la política según USB o jack. La diferencia observada hace necesario revisar qué recibe alimentación en cada caso. Falta de 5 V en periféricos, ESP sin 3V3 con jack, conexiones del relé y caída térmica del regulador siguen siendo hipótesis.

### Nodo 2: umbral web y control local

La base tiene límites locales ON=18 y OFF=12 para el índice de CO; la configuración web gobierna la decisión de la central y no reprograma esas constantes. El código anterior permitía que una orden remota ON fuera anulada por el siguiente ciclo local con índice bajo.

Con web=6 y lectura entre 6 y 12, esa contradicción puede explicar órdenes que no se mantienen. El arranque observado a 29 confirma una actuación en ese ensayo, pero no demuestra que 29 sea el umbral ni determina por sí solo todos los retardos. La lectura es filtrada y la central trabaja por sondeos.

El par **6/4** propuesto para aceptación es una configuración de demostración funcional, no un umbral seguro de exposición a CO. Tampoco acredita calibración del sensor.

### Nodo 3: fallo local e índice retenido

El firmware marca fallo si el ADC mide menos de 50 mV o más de 3150 mV. Cuando la muestra falla, conserva el índice anterior: `c=2,f=1` no significa que la lectura actual sea válida. La alarma local por fallo puede mantener `a=1` aunque la central libere su petición remota.

Nodo 2 permite desde 12 mV y Nodo 3 desde 50 mV. Esto exige medir y explicar el reposo real de cada montaje; no justifica bajar los límites a ciegas. El parche conserva los límites y la respuesta local de Nodo 3 para obtener evidencia eléctrica antes de cambiarlos.

### ADC y calefactores

La base trataba las cuentas ADC como milivoltios si faltaba calibración. Son magnitudes distintas. El parche exige conversión calibrada correcta y reporta explícitamente el fallo en caso contrario [4].

Los módulos MQ contienen calefactor. Winsen especifica para MQ-7B fases de 5 V/60 s y 1,5 V/90 s, además de precalentamiento inicial de al menos 48 h [2]. La variante MQ-7 exacta debe identificarse: existen especificaciones de 1,4 V en la fase baja. Estos programas no implementan un control de esas fases. No aplicar ese ciclo al VCC completo de un módulo sin revisar su circuito.

## 2. Cambios incluidos y límites

| Archivo o área | Cambio | Límite que se mantiene |
|---|---|---|
| Firmware de los tres nodos | Diagnóstico ADC y comprobación del resultado de calibración/conversión | No calibra concentración ni corrige soldaduras/alimentación |
| Nodo 1 | Publica diagnóstico y banner identificable | Sin apertura automática; conserva protección de corte |
| Nodo 2 | Salida = demanda local **OR** demanda remota; conserva histéresis local | OFF remoto libera solo la petición remota; no vence un fallo o riesgo local |
| Nodo 3 | Publica causa eléctrica y origen local/remoto de alarma | No se alteran umbrales de plausibilidad ni se silencian fallos |
| `central.py` | Valida respuestas CoAP/CBOR, gestiona histéresis, confirma/reintenta órdenes y distingue fallos | ACK confirma aceptación del firmware, no movimiento físico |
| `central.py` | Usa tiempo monótono para frescura; gestiona direcciones antiguas y duplicados | Una IPv6 RLOC puede cambiar; no equivale a identidad permanente |
| `config.py` | Valida ON/OFF y muestra adaptación de configuración anterior | Cambiar la web no cambia los límites locales del firmware |
| `web.py` | Separa enlace, sensor, índice retenido, demanda y salida lógica; muestra revisión | Los diagnósticos nuevos requieren flashear los nodos |
| `web.py` | Fechas completas con zona `America/Bogota` por defecto (`SCI_TIMEZONE`) | No cambia el instante almacenado ni sustituye NTP |

La central conserva una demanda activa cuando falta evidencia válida de recuperación. No envía reapertura automática al Nodo 1. Una orden OFF inicial de alarma/extractor puede quedar pendiente hasta conocer los tres nodos sanos; debe verse el motivo en el panel.

Para configuraciones anteriores sin límite de apagado, ON=6 conserva su valor y aplica
provisionalmente OFF=4, con aviso visible hasta guardar. Un OFF explícito incoherente
se rechaza. El panel muestra los **umbrales efectivos** que está utilizando el control,
además del aviso cuando debe conservar la última configuración válida.

La revisión no implementa un enclavamiento global entre fuga de combustible y extracción. Ante demandas simultáneas el panel advierte esa limitación; no se autoriza utilizar la maqueta como sistema de protección industrial.

### Telemetría de diagnóstico

| Campo | Significado |
|---|---|
| `m` | Milivoltios en GPIO ADC, **después** del divisor; `-1` si no están disponibles |
| `r` | Cuentas ADC de la muestra; `-1` si no están disponibles |
| `q` | 0 válida; 1 error de lectura; 2 sin conversión calibrada; 3 tensión baja; 4 tensión alta; 5 sin primera muestra |
| `f` | Fallo local declarado; puede esperar varias muestras en Nodos 1 y 2 |
| `l` / `R` | Demanda local / remota en Nodos 2 y 3 |
| `x` / `a` / `v` | Salida lógica de extractor / alarma / corte; sin realimentación física |

Si `q!=0`, el índice retenido no debe interpretarse como concentración actual, incluso antes de que `f` termine de calificar el fallo.

## 3. Horarios y versión realmente ejecutada

UTC y Colombia difieren cinco horas. Por ejemplo, 01:04 del 4 de diciembre UTC corresponde a 20:04 del 3 de diciembre en Bogotá. No hay que atrasar manualmente el reloj sincronizado para corregir la presentación del panel.

La captura incluye mensajes de alarma OFF que **no genera la base `ee581b51` revisada**. Observar el servicio en la ruta esperada no resuelve esa diferencia: hace falta comparar los archivos de BeaglePlay, cambios locales y hora de arranque del proceso. No atribuirla sin evidencia a una segunda instalación ni sobrescribir modificaciones ajenas.

En BeaglePlay, estas consultas no cambian configuración ni actuadores:

```bash
date --iso-8601=seconds
timedatectl status
systemctl show central-sci -p MainPID -p WorkingDirectory -p ExecStart
systemctl status central-sci --no-pager
PID_CENTRAL=$(systemctl show central-sci -p MainPID --value)
sudo readlink -f "/proc/$PID_CENTRAL/cwd"
journalctl -u central-sci -n 100 --no-pager
sudo ot-ctl state
sudo ot-ctl router table
```

Desde la copia del repositorio que realmente usa el servicio:

```bash
git rev-parse HEAD
git status --short
git diff --stat
sha256sum beagleplay/central/central.py beagleplay/central/web.py
```

No publicar `config.json` completo, credenciales Wi-Fi ni dataset Thread. Conservar copias de cambios locales antes de actualizar. Tras desplegar y reiniciar deliberadamente el servicio, comprobar revisión `diagnostico-nodos-r1`, fecha con `-0500` y estado del control; reiniciar un servicio no actualiza el firmware.

## 4. Mediciones en banco

Cerrar el suministro usado en ensayos y retirar la llama. Realizar la verificación sin liberar gas. Seleccionar **VDC**, conectar masa con alimentación apagada y evitar puentes entre patas. No medir resistencia/continuidad con tensión ni conectar la entrada de amperios entre positivo y GND.

Usar **una sola fuente por vez** hasta confirmar aislamiento. El esquema MuseLab nanoESP32-C6 une VBUS USB al riel 5V mediante fusible; no muestra aislamiento de fuentes en esa ruta [5]. Si el L7805 externo se une a ese riel, USB y jack simultáneos pueden retroalimentarse. Confirmar la revisión y el cableado reales.

| Medición | Qué registrar | Interpretación |
|---|---|---|
| Entrada y salida L7805 a GND | Con jack y por separado con USB; arranque y después de estabilizar | Entrada presente con salida que cae exige investigar carga, cableado o temperatura |
| MQ VCC–GND | Tensión real del módulo en cada modalidad | ESP encendido no demuestra calefactor alimentado |
| ESP 5V–GND y 3V3–GND | Tensión en ambos rieles | Jack con 3V3 ausente explica microcontrolador sin funcionar |
| MQ AO–GND y ADC–GND | Nodo 1 GPIO2; Nodos 2/3 GPIO3 | Comparar simultáneamente con `m` del firmware |
| Relé DC+–DC− y GPIO de mando–GND | Nodo 1 GPIO4; Nodo 2 GPIO5 | La configuración actual usa ON activo bajo; verificar jumper antes de invertir lógica |
| Bornes del ventilador | Tensión durante `x=1` y al cesar demanda | Comparar con la etiqueta real del ventilador, no asumir 12 V por su tamaño |

Con divisor de 10 kΩ desde AO y 15 kΩ a GND, se espera `V_ADC ≈ 0,6 × V_AO`: AO=5 V produciría aproximadamente 3 V en GPIO. Verificar valores, masa y relación reales; no aplicar 5 V al GPIO. `m` se compara con la medida del GPIO, no directamente con AO [4].

El L7805 disipa aproximadamente `(12−5)×I`: 0,2 A implicarían 1,4 W y 0,3 A, 2,1 W. Es una estimación, no una corriente medida. La protección térmica puede afectar la salida [3]; no afirmar sobretemperatura sin medir. Los 35 Ω medidos en un módulo apagado no determinan su consumo completo encendido.

Si `x=1` y GPIO5 conmuta, seguir DC+/DC−, contacto COM–NO y tensión del ventilador. Si `x=0`, revisar primero demanda y umbral. El arranque ya observado demuestra una actuación puntual, no certifica toda la alimentación. En Nodo 1 verificar rojo/verde y contactos como simulación; no interpretar ambos apagados como posición segura.

## 5. Verificación del software y actualización de nodos

Las pruebas Python usan respuestas simuladas de CoAP y tiempo; la prueba C ejecuta la lógica del extractor en el computador. Cubren regresiones de decisión, no radio, GPIO, alimentación ni desempeño de sensores. La compilación completa ESP-IDF y la validación en los tres equipos siguen pendientes en el entorno del equipo.

**Resultado de la revisión:** 35 pruebas Python aprobadas (22 de central y 13 de
web/configuración), prueba C aprobada y `git diff --check` sin errores. Incluyen
ON=6/OFF=4, persistencia de demanda remota, datos retenidos, recuperación válida,
reintento con ACK perdido, reloj monotónico y Bogotá. Dependencias del entorno
aislado: [`tests/requirements.txt`](../tests/requirements.txt). La advertencia de
deprecación de Starlette/httpx en las pruebas no afecta su resultado; no se cambian
las dependencias del Python de sistema de BeaglePlay.

Desde la raíz del repositorio, con las dependencias Python de la central disponibles:

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
cc -std=c11 -Wall -Wextra -Werror tests/test_extractor_control.c -o /tmp/tunnelsafe_test_extractor
/tmp/tunnelsafe_test_extractor
git diff --check
```

En Ubuntu, activar la instalación ESP-IDF del equipo y comprobar puertos:

```bash
. "$HOME/esp/esp-idf/export.sh"
idf.py --version
ls -l /dev/serial/by-id/
```

Elegir **un nodo** y el puerto confirmado para ese equipo. No usar el RCP de BeaglePlay como destino de un firmware de sensor. Desde la raíz, repetir este bloque cambiando las dos variables; las rutas posibles son `nodo1_tren_gas`, `nodo2_horno` y `nodo3_pasillo`:

```bash
NODO_A_COMPILAR=firmware/nodo2_horno
PUERTO_NODO=/dev/serial/by-id/REEMPLAZAR_POR_EL_NODO_CONFIRMADO
(
  cd "$NODO_A_COMPILAR" || exit 1
  idf.py build && idf.py size
  # Ejecutar la siguiente línea solo con puerto y nodo verificados:
  # idf.py -p "$PUERTO_NODO" flash monitor
)
```

Si el proyecto aún no está configurado para C6, seguir la guía de compilación y ejecutar `idf.py set-target esp32c6` después de preservar cualquier configuración local. El monitor debe mostrar el banner de revisión `SCI_DIAG_ADC_R1` y los campos nuevos. Cerrar otros monitores antes de grabar. Un `git pull` por sí solo no cambia el binario del ESP32.

## 6. Aceptación pendiente

| Caso | Resultado que debe comprobarse | Evidencia a conservar |
|---|---|---|
| N2, central ON=6/OFF=4, temperatura normal y muestra válida | A 7, `R=1` y `x=1` aunque `l=0`; a 5 conserva petición; a 4 libera `R` | Configuración, tiempos, `m/r/q/l/R/x`, log CoAP y observación del ventilador |
| N2, protección local activa | OFF remoto no anula `l=1`; cesa cuando la condición local lo permite | Prueba lógica controlada, sin gas/llama, y salida observada |
| N3, fallo intermitente | Relacionar `q`, `m`, VCC y AO; distinguir `l=1` de `R=1` | Log y medidas del mismo intervalo; no marcar éxito solo porque deja de sonar |
| N1, arranque y recuperación | Arranca con `v=1`; no reapertura automática; LEDs concuerdan con contactos alimentados | Foto/video y tensiones, indicando jack o USB |
| Nodo desconectado deliberadamente | Se distingue falta de respuesta de fallo de sensor; datos antiguos identificados | Captura y tiempo de desconexión/reconexión |
| Hora y versión | Fecha completa en Bogotá, revisión nueva y proceso de servicio identificado | Captura, commit, hash de archivos y versión de IDF |

Registrar implementador y verificador, fecha, commit, fuente usada y resultado real en la matriz. La demostración no valida una concentración de CO ni una aplicación industrial.

## 7. Referencias primarias

1. [Winsen MQ-6: gases objetivo y alimentación](https://www.winsen-sensor.com/product/mq-6.html).
2. [Winsen MQ-7B: ciclo térmico y precalentamiento](https://www.winsen-sensor.com/product/mq-7b.html); confirmar variante del componente instalado antes de adoptar sus valores.
3. [ST L78: regulación y protecciones](https://www.st.com/resource/en/datasheet/l78.pdf).
4. [Espressif ESP32-C6, características ADC](https://documentation.espressif.com/esp32-c6_datasheet_en.pdf), tabla 5-6; rango efectivo ATTEN3 hasta 3300 mV sujeto a condiciones y fecha de fabricación indicadas, distinto del máximo absoluto del GPIO.
5. [MuseLab nanoESP32-C6: esquema original](https://github.com/wuxx/nanoESP32-C6/blob/master/hardware/nanoESP32C6.pdf); comprobar revisión y cableado del montaje.
