# Registro de funcionamiento de los nodos — 03/12/2026

**Fuente:** capturas de monitor serie compartidas por el equipo en la conversación y confirmaciones del operador. **Tipo de evidencia:** OBS-P, observación reportada; pendiente de firma independiente y conservación del log original como archivo adjunto del proyecto. El registro no convierte el índice de los MQ en ppm ni acredita calibración.

## Nodo 1 — tren de gas

Durante esta revisión, el equipo informó que al mover el jack de alimentación los pilotos de la válvula simulada cambian entre rojo y verde. También informó que el Nodo 3 no activa la alarma cuando el nodo parece cerrar. No se aportó en este registro una captura del Nodo 1 durante ese evento, una medición del jack o una prueba de continuidad. Por tanto, el comportamiento está **reportado, pendiente de diagnóstico eléctrico y repetición**.

El firmware de la central actualizado en el commit `99568f699fab2a6728442fc5664d5414c43b4019` solicita la alarma del Nodo 3 mientras el Nodo 1 reporte `v=1`. Esta revisión de código se verificó con una simulación CoAP sobre IPv6 local y un nodo de pasillo simulado. No es una prueba física de los tres nodos. La actualización y la respuesta de la alarma en el montaje real quedan pendientes.

Los registros históricos del monitor del Nodo 1 del 03/12, antes del cambio de arranque/histéresis, mostraron `gas=2.4–11.4%`, `valvula=CERRADA` y `falla=0`. No corresponden a la reproducción del fallo del jack descrito aquí.

## Nodo 2 — horno y extractor

La captura del monitor, iniciada con `idf.py -p /dev/ttyACM0 monitor` a 115200 baudios, muestra el ESP32-C6 arrancando y uniéndose a Thread como `router`. El BMP180 se inicializó y el MQ-7 reportó `falla=0`.

### Fragmento relevante del monitor

```text
I (402) nodo2_horno: Extractor APAGADO (aire en rango seguro)
I (422) nodo2_horno: BMP180 (GY-68) inicializado correctamente
I (562) nodo2_horno: CO=1.8% temp=22.9C hum=0% extractor=OFF falla=0
I (215602) nodo2_horno: CO=4.0% temp=23.7C hum=0% extractor=OFF falla=0
I (216602) nodo2_horno: CO=6.3% temp=23.7C hum=0% extractor=OFF falla=0
I (217602) nodo2_horno: CO=8.5% temp=23.7C hum=0% extractor=OFF falla=0
I (219602) nodo2_horno: CO=11.8% temp=23.7C hum=0% extractor=OFF falla=0
I (221602) nodo2_horno: CO=14.9% temp=23.7C hum=0% extractor=OFF falla=0
I (225602) nodo2_horno: CO=12.9% temp=23.8C hum=0% extractor=OFF falla=0
I (300602) nodo2_horno: CO=2.3% temp=24.4C hum=0% extractor=OFF falla=0
I (301602) nodo2_horno: CO=4.9% temp=24.4C hum=0% extractor=OFF falla=0
I (302602) nodo2_horno: CO=8.1% temp=24.5C hum=0% extractor=OFF falla=0
I (303602) nodo2_horno: CO=11.4% temp=24.5C hum=0% extractor=OFF falla=0
I (304602) nodo2_horno: CO=14.2% temp=24.4C hum=0% extractor=OFF falla=0
W (305602) nodo2_horno: CO=21.4% temp=24.4C -> ENCENDER extractor
W (305602) nodo2_horno: Extractor ENCENDIDO (purga de aire al 100%)
I (305602) nodo2_horno: CO=21.4% temp=24.4C hum=0% extractor=ON falla=0
I (306612) nodo2_horno: CO=26.4% temp=24.4C hum=0% extractor=ON falla=0
I (307612) nodo2_horno: CO=30.6% temp=24.5C hum=0% extractor=ON falla=0
I (308612) nodo2_horno: CO=37.9% temp=24.5C hum=0% extractor=ON falla=0
I (309612) nodo2_horno: CO=41.7% temp=24.5C hum=0% extractor=ON falla=0
I (311612) nodo2_horno: CO=37.4% temp=24.4C hum=0% extractor=ON falla=0
I (312612) nodo2_horno: CO=35.1% temp=24.4C hum=0% extractor=ON falla=0
I (313612) nodo2_horno: CO=28.4% temp=24.4C hum=0% extractor=ON falla=0
I (314612) nodo2_horno: CO=23.7% temp=24.4C hum=0% extractor=ON falla=0
I (315612) nodo2_horno: CO=19.9% temp=24.5C hum=0% extractor=ON falla=0
I (316612) nodo2_horno: CO=12.3% temp=24.4C hum=0% extractor=ON falla=0
I (317612) nodo2_horno: Extractor APAGADO (aire en rango seguro)
I (317612) nodo2_horno: CO=6.0% temp=24.5C hum=0% extractor=OFF falla=0
I (320612) nodo2_horno: CO=4.0% temp=24.5C hum=0% extractor=OFF falla=0
```

### Resultado observado

- El índice subió por encima del umbral local de encendido de 18 y el firmware ordenó encender el extractor a 21.4. La temperatura durante el evento fue de aproximadamente 24.4–24.5 °C, así que el disparo registrado corresponde a CO, no a sobretemperatura.
- El extractor permaneció en `ON` durante el descenso. A 12.3 aún seguía encendido y se apagó en la siguiente muestra, a 6.0. El tiempo entre los mensajes ON y OFF fue de unos 12 segundos.
- El operador confirmó en la conversación que el ventilador giró durante el intervalo `extractor=ON`. Esto documenta una confirmación física reportada por el operador, sin video o medición independiente adjunta.
- En esta secuencia no se observa chatter alrededor del umbral: la lectura ascendió de forma continua hasta el pico y luego descendió. El extractor no se apagó al bajar de 18, sino al cruzar el umbral de apagado de 12.
- La lectura es un índice normalizado del firmware, no concentración de CO en ppm. El log no permite atribuir el estímulo a CO real ni validar la calibración del MQ-7.

## Nodo 3 — pasillo y alarma

El monitor serie del Nodo 3 (`/dev/ttyACM1`, 115200 baudios) muestra que el nodo restauró su dataset persistente y se incorporó a Thread como `router`; intercambió mensajes MLE con el líder. Inició con `CO=1.8%`, `baliza=OFF`, `rem=0`, `loc=0`, `falla=0`.

Durante el registro aparecieron dos lecturas del MQ-7 implausiblemente bajas: `49 mV` a los 37.7 s y `31 mV` a los 83.7 s desde el arranque. En ambas el log indicó `BALIZA ACTIVADA (remota=0 local=1)`, `falla=1`; aproximadamente un segundo después informó `Baliza apagada (sin condicion de alarma)`. Los siguientes latidos volvieron a `baliza=OFF`, `falla=0`. El disparo observado fue **local por lectura ADC inválida**, no una orden remota: no aparece `rem=1` ni un evento CoAP de alarma en esta captura. La causa eléctrica del valor bajo (sonda, conexión, alimentación, acondicionamiento o transitorio de arranque) no queda aislada por el log.

El binario reportó `App version: c1646a8-dirty`, anterior al cambio de código `213976c` que requiere tres lecturas implausibles consecutivas; el mensaje de falla tampoco contiene el contador `x3` que emite el código nuevo. Por ello este ensayo no valida el filtro nuevo y confirma que ese firmware nuevo todavía debe flashearse y probarse físicamente. El log no reporta explícitamente si el operador oyó/observó la baliza durante estos dos pulsos.

Se conservó el texto del monitor en [`NODO3_MONITOR_SERIAL_2026-12-03.txt`](NODO3_MONITOR_SERIAL_2026-12-03.txt). El encabezado identifica el puerto `/dev/ttyACM1`, ESP-IDF Monitor 1.11.0 y 115200 baudios.

El registro del Nodo 2 mientras esperaba mostró condiciones de reposo (`CO=1.4–1.5%`, extractor `OFF`, `falla=0`), por lo que no se produjo el estímulo de CO necesario para probar la alarma remota. La secuencia histórica del 30/11 documenta otra prueba local donde una lectura implausible activó la baliza y reconectar el sensor la despejó; véase [NODO3_PRUEBA_SERIAL_2026-11-30.md](NODO3_PRUEBA_SERIAL_2026-11-30.md).

## Central y enlace entre nodos

Los logs de Nodo 2 y Nodo 3 muestran que ambos participan en la misma partición Thread y que el Nodo 3 quedó como `router`. Eso confirma enlace Thread, pero no una orden de aplicación: no se registra GET CoAP de la central, orden a `/act/alarm` ni salida física del Nodo 3 asociada a Nodo 2. La actuación física de alarma coordinada sigue pendiente.

## Anomalías de arranque observadas

En la captura completa se vio un aviso `Checksum mismatch between flashed and built applications` y el bootloader detectó un chip flash de 16 MB, usando el tamaño de 2 MB especificado en la imagen. El nodo arrancó y funcionó durante la prueba descrita, pero la diferencia requiere revisar qué binario local se está comparando antes del siguiente flasheo. El mensaje no demuestra por sí mismo pérdida del dataset Thread; el log muestra `Saved ActiveDataset` y el nodo se incorporó a la red.

## Datos de trazabilidad

| Campo | Registro |
|---|---|
| Fecha | 03/12/2026, hora local no anotada |
| Nodo conectado por USB | Nodo 2, `/dev/ttyACM0` |
| Herramienta | ESP-IDF Monitor 1.11.0, ESP-IDF 5.4.1, 115200 baudios |
| Firmware indicado por el bootloader | `5cb2ffd` |
| Operador | Ismael, según el prompt de la terminal y la confirmación en el chat |
| Verificador independiente | Pendiente de registrar |
| Evidencia original del monitor | Texto pegado del chat; log exportado como archivo de proyecto pendiente |
| Video o multímetro | No aportados para este ensayo |

## Alcance

Este registro documenta el comportamiento del índice y la transición del actuador en el prototipo. No acredita un detector certificado, medición de CO en ppm, seguridad industrial ni control de una instalación real de gas. No se documenta en esta captura una prueba nueva del Nodo 1 o de la alarma coordinada del Nodo 3.
