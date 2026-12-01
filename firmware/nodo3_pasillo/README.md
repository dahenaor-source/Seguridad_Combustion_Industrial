# Nodo 3 — Pasillo de operarios: MQ-7 y baliza audible/visual (ESP32-C6)

**Proyecto:** [Seguridad de Combustión Industrial](../../README.md). **Estado documental:** 30/11/2026. **Código existente:** [`main/nodo3_pasillo.c`](main/nodo3_pasillo.c), **sin modificaciones aquí**.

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
| USB PC | puerto de placa | alimentación de microcontrolador durante ensayo | La conexión Windows identificada fue **CH343 COM9** |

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
| `/env/air` | GET | CBOR `{t,c,a,f}` | tipo de nodo, índice de CO, alarma, falla de sonda |
| `/act/alarm` | PUT confirmable | CBOR entero `1`/`0` | alarma remota idempotente según código |

El receptor de comandos existe en firmware, pero **no hay todavía evidencia de activación desde BeaglePlay**. Los mensajes OpenThread `Send Advertisement`, `Sent IPv6 UDP msg` no prueban la conexión de malla con otros nodos.

## 5. Lógica y umbrales en firmware

```c
#define UMBRAL_CO_ALARMA       45.0f
#define UMBRAL_CO_APAGADO      30.0f
#define BALIZA_PARPADEO_MS     150
#define BUZZER_GPIO           10
#define BALIZA_LED_GPIO       11
```

Alarma = condición local (índice de CO alto o ADC inválido) **O** comando remoto. Se apaga cuando no existe ninguna condición activa. La cadencia de 150 ms se usa en la tarea de parpadeo. Los índices 45/30 son proporciones de escala ADC, **NO porcentaje de CO en la atmósfera ni ppm**. El MQ-7 necesita precalentamiento/calibración y validación de su secuencia de calefactor.

## 6. Prueba observada: consola serial Windows + salida física (30/11)

**Evidencia detallada:** [NODO3_PRUEBA_SERIAL_2026-11-30.md](../../docs/evidencias/NODO3_PRUEBA_SERIAL_2026-11-30.md).

- PC Windows, Python 3.11, `pyserial` 3.5; Windows reconoció interfaz **CH343 (COM9)**.
- **Monitor ejecutado:** `py -m serial.tools.miniterm COM9 115200`. `idf.py` no estaba disponible: **no se hizo flash desde Windows** en esta prueba.
- Mensajes normales reportados: `CO=7.0% baliza=OFF ... falla=0` y luego `CO=6.8% baliza=OFF ... falla=0`.
- Al retirar sensor, `MQ-7 implausible (0 mV)` y `BALIZA ACTIVADA (remota=0 local=1)`; LED parpadeó y buzzer sonó.
- Al volver a conectar sensor, `Baliza apagada` y `CO=9.6% baliza=OFF ... falla=0`. El equipo **confirmó que la reconexión causó la recuperación**, no una falla temporal inexplicada.
- OpenThread produjo tramas/anuncios UDP/IPv6. No hay captura real del recurso `/act/alarm` enviado por la BeaglePlay ni valor de CO calibrado.

![Foto disponible de Nodo 3 conectado por USB](../../docs/evidencias/fotos/N3_montaje_USB_previo_2026-11-30.webp)

*Fotografía de montaje de una sesión previa; no sustituye el video de disparo de alarma. Las fotos nuevas del usuario se deben colocar con los nombres sugeridos en el [índice fotográfico](../../docs/evidencias/INDICE_FOTOGRAFIAS.md).*

## 7. Pruebas y criterios pendientes

| ID | Prueba | Estado al corte |
|---|---|---|
| **PV-11** | Desconexión/reconexión MQ-7 → alarma y recuperación local | **OBS-P**, reproducir con verificador independiente y sin conexión en caliente |
| PV-03 | Payload CBOR, repetición idempotente de 3 órdenes | Pendiente |
| PV-05 | Max-Age 60 s, timeout 93 s desde central | **No cubierto** por la desconexión local |
| PV-06 | Malla Thread multihop/ruta alternativa | Pendiente |
| PV-12 | Orden de baliza desde SBC | Pendiente |
| PV-14 | Corriente buzzer, GPIO10, LED y carcasa | Pendiente |

**Herramientas:** Windows PowerShell, pyserial/miniterm, ESP-IDF, multímetro, captura de paquetes OTBR/CoAP cuando se integre, video y fotogramas. Implementa I2 / verifica I1 según matriz, confirmar nombres/firmas.

## 8. Compilación / monitor

```powershell
# Solo monitor (firmware ya grabado, COM9 observado):
py -m serial.tools.miniterm COM9 115200
```

```bash
# Compilar en una terminal con ESP-IDF activado y hardware eléctricamente verificado:
cd firmware/nodo3_pasillo
idf.py set-target esp32c6
idf.py build
idf.py -p /dev/ttyACM0 flash monitor  # Ubuntu; cambiar puerto real
```

En Windows ESP-IDF usa COM detectado. Consultar [GUIA_COMPILACION.md](../../docs/GUIA_COMPILACION.md). **Nunca hacer flash mientras miniterm tiene abierto el mismo COM**.

## 9. Seguridad y documentos relacionados

No manipular físicamente sensor ni alimentaciones con el circuito energizado. Los sensores MOX no sustituyen detectores certificados; las balizas de la maqueta no sustituyen sistemas de evacuación reales. Links: [arquitectura](../../docs/ARQUITECTURA.md), [requisitos](../../docs/REQUERIMIENTOS.md), [matriz](../../docs/MATRIZ_DE_VERIFICACION.md), [uso IA](../../docs/USO_IA.md), [fotos](../../docs/evidencias/INDICE_FOTOGRAFIAS.md).
