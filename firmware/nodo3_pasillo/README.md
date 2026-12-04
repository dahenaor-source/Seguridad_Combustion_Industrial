# Nodo 3 — Pasillo de operarios: MQ-7 y baliza audible/visual (ESP32-C6)

> **Compilación r2:** requiere `main/secret_dataset.h` generado con el dataset
> privado de la central, CLI activada y reconstrucción con ESP-IDF. Ver
> [integración de la malla](../../docs/INTEGRACION_RAMA_THREAD.md). Los binarios
> compilados desde `4422537` contienen el dataset anterior y no son la entrega r2.


**Proyecto:** [Seguridad de Combustión Industrial](../../README.md). **Actualización diagnóstica:** 03/12/2026. **Código:** [`main/nodo3_pasillo.c`](main/nodo3_pasillo.c).

> **Resultado central:** el 30/11 se observó por serial y físicamente una prueba local: sensor MQ-7 desconectado → `falla=1` + `baliza=ON` → LED convencional parpadea y buzzer suena; reconectado posteriormente por el equipo → `falla=0` + `baliza=OFF`. **No implica integración todavía con la BeaglePlay** ni sensor calibrado.

## 1. Función y lugar en el sistema

Vigilar la atmósfera del pasillo de operarios con MQ-7 y alertar con buzzer y LED convencional. La baliza puede activarse localmente por índice alto de CO/falla de sensor, o por una orden remota `PUT /act/alarm`. La radio ESP32-C6 usa ESP-IDF y OpenThread; la participación real como router del sistema completo queda por probar con más dispositivos.

**Montaje actualizado:** LED **normal** con resistencia de 330 Ω; no LED estrella de potencia. El MOSFET IRFZ44Z ya no es necesario para el LED normal. Si permanece físicamente soldado, revisarlo antes de energizar.

## 2. Mapa de pines y alimentación

| Señal | ESP32-C6 | Componente | Observación |
|---|---|---|---|
| ADC CO | **GPIO3 / ADC1_CH3** | MQ-7 AO | Divisor resistivo 10 kΩ + 15 kΩ |
| Control buzzer | **GPIO10** | buzzer activo de 5 V | El código pone HIGH para sonar; **verificar corriente y usar driver si es necesario** |
| LED baliza | **GPIO11** | LED convencional | Resist. 330 Ω serie, HIGH = encendido |
| GND | GND | sensor/LED y referencia control | GND compartida, sin aplicar 5V a GPIO |
| +5 V | regulador local (p. ej. L7805ACV) | calefactor MQ-7 y alimentación del buzzer si su etapa lo requiere | 12V→5V; medir bajo carga antes de conectar |
| USB de desarrollo | interfaz USB-serie | alimentación del microcontrolador durante ensayos aislados | En GNU/Linux comprobar el puerto en `/dev/serial/by-id/`; el puerto de la sesión histórica se conserva en evidencias |

## 3. Conexiones y cableado

| # | Origen | Destino | Comprobación |
|---|---|---|---|
| 1 | riel +5 V | MQ-7 `VCC` | 5V regulados, no pin 3V3 |
| 2 | GND | MQ-7 `GND`, ESP32 GND, cátodo del LED | retorno común |
| 3 | MQ-7 AO | R1=10 kΩ | ADC nunca directo a señal 5V |
| 4 | unión R1/R2 | GPIO3 y R2=15 kΩ→GND | tensión ADC ≤3,3 V medida antes de conectar |
| 5 | GPIO11 | R=330 Ω→ánodo LED convencional | visual de alarma |
| 6 | cátodo LED | GND | orientación directa |
| 7 | GPIO10 | **entrada de control** de buzzer/driver | Actualmente el README original indicaba conexión directa a positivo del buzzer: **no repetir sin verificar consumo real** |
| 8 | buzzer 5 V | +5V y retorno a través del driver adecuado | **Topología exacta de etapa por confirmar en el montaje real**, antes de darla como especificación cerrada |

**Nota importante de seguridad:** se oyó buzzer y se vio LED; esto **no** certifica que la corriente del buzzer esté dentro del límite del GPIO. Un buzzer de 5V no debe recibir alimentación de 5V procedente directamente de GPIO10. Medir corriente y verificar/añadir transistor adecuado si corresponde. Mantener fuente de 12V desconectada al manipular sensores o cables.

## 4. Recursos de red y contrato de datos

| Recurso | Método | Payload | Función |
|---|---|---|---|
| `/env/air` | GET | CBOR `{t,c,a,f,m,r,q,l,R}` | tipo, índice, alarma, falla, ADC y demandas local/remota |
| `/act/alarm` | PUT confirmable | CBOR entero `1`/`0` | alarma remota idempotente según código |

El receptor de comandos existe en firmware, pero **no hay todavía evidencia de activación desde BeaglePlay**. Los mensajes OpenThread `Send Advertisement`, `Sent IPv6 UDP msg` no prueban la conexión de malla con otros nodos.

## 5. Lógica y umbrales en firmware

**Revisión `SCI_DIAG_ADC_R2_THREAD`:** se publican `m/r/q` para identificar la muestra ADC
actual y `l/R` para distinguir alarma local/remota. `c=2,f=1` puede ser el último
índice válido retenido durante un fallo; no acredita una lectura actual baja.
Se mantienen los límites originales 50..3150 mV y su reacción inmediata. No se
han reducido para ocultar la falla intermitente reportada el 03/12: primero medir
alimentación y señal. Ver [diagnóstico completo](../../docs/DIAGNOSTICO_NODOS_Y_PANEL.md).

```c
#define UMBRAL_CO_ALARMA       45.0f
#define UMBRAL_CO_APAGADO      30.0f
#define BALIZA_PARPADEO_MS     150
#define BUZZER_GPIO           10
#define BALIZA_LED_GPIO       11
```

Alarma = condición local (índice de CO alto o ADC inválido) **O** comando remoto. Se apaga cuando no existe ninguna condición activa. La cadencia de 150 ms se usa en la tarea de parpadeo. Los índices 45/30 son proporciones de escala ADC, **NO porcentaje de CO en la atmósfera ni ppm**. El MQ-7 necesita precalentamiento/calibración y validación de su secuencia de calefactor.

## 6. Prueba observada: monitor serial y salida física (30/11)

**Evidencia detallada:** [NODO3_PRUEBA_SERIAL_2026-11-30.md](../../docs/evidencias/NODO3_PRUEBA_SERIAL_2026-11-30.md).

- Se observó el firmware ya grabado mediante una interfaz USB-serie CH343 a **115200 baudios**. La identificación de puerto y plataforma original figuran en el [registro histórico](../../docs/evidencias/NODO3_PRUEBA_SERIAL_2026-11-30.md).
- **No se verificó compilación ni flasheo en Linux durante esta sesión**; la prueba respalda la ejecución del firmware ya instalado.
- Mensajes normales reportados: `CO=7.0% baliza=OFF ... falla=0` y luego `CO=6.8% baliza=OFF ... falla=0`.
- Al retirar sensor, `MQ-7 implausible (0 mV)` y `BALIZA ACTIVADA (remota=0 local=1)`; LED parpadeó y buzzer sonó.
- Al volver a conectar sensor, `Baliza apagada` y `CO=9.6% baliza=OFF ... falla=0`. El equipo **confirmó que la reconexión causó la recuperación**, no una falla temporal inexplicada.
- OpenThread produjo tramas/anuncios UDP/IPv6. No hay captura real del recurso `/act/alarm` enviado por la BeaglePlay ni valor de CO calibrado.

![Foto disponible de Nodo 3 conectado por USB](../../docs/evidencias/fotos/N3_montaje_USB_previo_2026-11-30.webp)

*Fotografía de montaje de una sesión previa; no sustituye el video de disparo de alarma. Las fotos recibidas el 30/11/2026 ahora están clasificadas y vinculadas en la sección 10 y en el [índice fotográfico](../../docs/evidencias/README.md).*

## 7. Pruebas y criterios pendientes

| ID | Prueba | Estado al corte |
|---|---|---|
| **PV-11** | Desconexión/reconexión MQ-7 → alarma y recuperación local | **OBS-P**, reproducir con verificador independiente y sin conexión en caliente |
| PV-03 | Payload CBOR, repetición idempotente de 3 órdenes | Pendiente |
| PV-05 | Max-Age 60 s, timeout 93 s desde central | **No cubierto** por la desconexión local |
| PV-06 | Malla Thread multihop/ruta alternativa | Pendiente |
| PV-12 | Orden de baliza desde SBC | Pendiente |
| PV-14 | Corriente buzzer, GPIO10, LED y carcasa | Pendiente |

**Herramientas:** monitor USB-serie a 115200 baudios y observación física; para futuras repeticiones bajo GNU/Linux: ESP-IDF, multímetro, captura OTBR/CoAP, video y fotogramas. Implementa I2 / verifica I1 según matriz, confirmar nombres/firmas.

## 8. Compilación / monitor

```bash
# Solo monitorizar firmware ya grabado en GNU/Linux:
. "$HOME/esp/esp-idf/export.sh"
idf.py -p /dev/ttyUSB0 monitor  # puerto ilustrativo; identificar puerto real
```

```bash
# Compilar en una terminal con ESP-IDF activado y hardware eléctricamente verificado:
cd firmware/nodo3_pasillo
idf.py set-target esp32c6
idf.py build
idf.py -p /dev/ttyACM0 flash monitor  # Ubuntu; cambiar puerto real
```

En GNU/Linux identificar el puerto por `/dev/serial/by-id/` o `dmesg`. Consultar [GUIA_COMPILACION.md](../../docs/GUIA_COMPILACION.md). **No ejecutar flash mientras otro monitor mantiene abierto el mismo puerto**.

## 9. Seguridad y documentos relacionados

No manipular físicamente sensor ni alimentaciones con el circuito energizado. Los sensores MOX no sustituyen detectores certificados; las balizas de la maqueta no sustituyen sistemas de evacuación reales. Links: [arquitectura](../../docs/ARQUITECTURA.md), [requisitos](../../docs/REQUERIMIENTOS.md), [matriz](../../docs/MATRIZ_DE_VERIFICACION.md), [uso IA](../../docs/USO_IA.md), [fotos](../../docs/evidencias/README.md).

## 10. Evidencia fotográfica y video del Nodo 3

**F-06. Montaje actual del Nodo 3 (30/11/2026):** el LED es **convencional transparente**, no el LED estrella que se consideró inicialmente. Se observan ESP32-C6, MQ-7, buzzer, regulador y cableado sobre baquelita.

![F-06. Nodo 3: sensor, buzzer y LED convencional](../../docs/evidencias/fotos/nodo3/N3_detalle_placa_mq7_buzzer_led_2026-11-30.jpeg)

**V-01. Video corto de demostración y monitor serial (30/11/2026):** [ver el archivo MP4](../../docs/evidencias/video/N3_demostracion_serie_y_baliza_2026-11-30.mp4). Se distinguen el Nodo 3 conectado por USB y segmentos de consola; es una evidencia audiovisual complementaria a los [registros seriales](../../docs/evidencias/NODO3_PRUEBA_SERIAL_2026-11-30.md). La prueba de desconexión/reconexión del MQ-7 fue reportada por el equipo y apoyada por los mensajes seriales aportados. No equivale a una prueba de CO calibrado ni a integración con BeaglePlay.

La [fotografía anterior F-00](../../docs/evidencias/fotos/N3_montaje_USB_previo_2026-11-30.webp) se conserva como evidencia histórica del montaje. El video V-01 **no es todavía el video final de entrega del sistema integrado**. Ver [índice general](../../docs/evidencias/README.md).
