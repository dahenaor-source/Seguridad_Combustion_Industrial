# Nodo 1 — Tren de gas: sensor y simulación de corte (ESP32-C6)

> **Compilación r2:** requiere `main/secret_dataset.h` generado con el dataset
> privado de la central, CLI activada y reconstrucción con ESP-IDF. Ver
> [integración de la malla](../../docs/INTEGRACION_RAMA_THREAD.md). Los binarios
> compilados desde `4422537` contienen el dataset anterior y no son la entrega r2.


**Proyecto:** [Seguridad de Combustión Industrial](../../README.md). **Actualización diagnóstica:** 03/12/2026. **Código:** [`main/nodo1_tren_gas.c`](main/nodo1_tren_gas.c).

> **Alcance real:** en esta maqueta **NO se instaló electroválvula**. Se simulan dos estados con **LED verde (apertura lógica)** y **LED rojo (cierre lógico)** a través de un relé. No demostrar control mecánico de gas ni seguridad industrial certificada.

## 1. Función y lugar en el sistema

Este nodo representa el punto de vigilancia del tren de gas y sus quemadores. El firmware ESP-IDF del ESP32-C6 adquiere un índice relativo de la señal de gas (sensor definido en código como **MQ-6**), y expone recursos CoAP para indicar una condición de corte. Si detecta señal crítica o falla, su lógica busca la condición de «válvula cerrada», representada en la maqueta por el LED rojo.

**Referencia confirmada por el equipo el 03/12:** **MQ-6** y válvula aún simulada por LEDs. La BOM inicial mencionaba MQ-4; ese antecedente no identifica el sensor instalado. MQ-6 corresponde a gas combustible, no a una medición de CO.

## 2. Mapa de pines y alimentación

| Señal | ESP32-C6 | Componente | Observación |
|---|---|---|---|
| Señal analógica AO | **GPIO2 / ADC1_CH2** | MQ-6 según software | Divisor 10k/15k imprescindible entre AO 5V y ADC 3,3V |
| Orden de relé | **GPIO4** | `IN` relé 5V | Código asume relé activo con nivel LOW; compatibilidad real con 3,3V aún no verificada |
| GND | GND | Relé `DC−`, MQ, retorno LEDs | Referencia compartida; evitar doble alimentación accidental |
| Fuente periféricos | fuente +5V | MQ `VCC`, relé `DC+`, `COM` | Obtenida localmente por **L7805ACV** 12→5 V (lineal) |
| ESP32-C6 | USB en pruebas | Placa | No conectar 5V del L7805 al pin 3V3 |

**Regulador local:** L7805ACV, vista frontal texto hacia ti: 1=IN (+12V), 2=GND, 3=OUT (+5V). Un condensador de entrada ≥25 V y uno de salida de 100 µF ≥25 V fueron inspeccionados; confirmar desacoplo recomendado y calentamiento bajo carga antes de energizar.

## 3. Conexiones y cableado

| # | Origen | Destino | Estado/nota |
|---|---|---|---|
| 1 | L7805 `OUT` +5V | MQ `VCC` | Fuente nominal; tensión real bajo carga pendiente |
| 2 | L7805 `OUT` +5V | Relé `DC+` | Continuidad reportada |
| 3 | GND común | MQ `GND`, relé `DC−`, ESP32 GND y cátodos LEDs | Continuidad en varios puntos reportada |
| 4 | MQ `AO` | R1=10 kΩ | Parte alta del divisor ADC |
| 5 | Unión R1–R2 | GPIO2 | No aplicar salida AO de 5 V directamente |
| 6 | Unión R1–R2 | R2=15 kΩ a GND | Razón nominal: salida ADC ≈0,6× AO |
| 7 | GPIO4 | Relé `IN` | **Pendiente** probar umbral de entrada, nivel LOW/HIGH y arranque |
| 8 | +5 V | Relé **COM** | **NO +12 V**, porque solo se alimentan LEDs indicadores |
| 9 | Relé **NO** | R=330 Ω → ánodo LED **verde** | «Abierta» cuando el relé está energizado |
| 10 | Relé **NC** | R=330 Ω → ánodo LED **rojo** | «Cerrada» con relé en reposo y energía de 5 V |
| 11 | Cátodos LED verde y rojo | GND común | Evitar conexiones invertidas y puentes de estaño |

**Estados esperados (condicionales al modo de disparo realmente verificado):**

| GPIO4 según firmware | Relé | LED verde (NO) | LED rojo (NC) | Significado simulado |
|---|---|---|---|---|
| LOW | energizado | encendido | apagado | válvula simulada abierta |
| HIGH | desenergizado | apagado | encendido | válvula simulada cerrada |
| **Sin 5 V** | desenergizado | apagado | apagado | **no hay señalización de corte real**, ambos apagados |

No usar 3V3 para alimentar módulo relé 5V ni compartir directamente su alimentación con salida GPIO. El módulo serigrafiado HIGH/LOW debe caracterizarse **antes** de conectar una carga real.

## 4. Recursos de red y contrato de datos

| Recurso | Método | Contenido | Propósito |
|---|---|---|---|
| `/env/air` | GET | CBOR `{t,g,v,f,m,r,q}` | Índice de gas, corte lógico, falla y diagnóstico ADC |
| `/act/cutoff` | PUT confirmable | entero CBOR `1` cerrar, `0` abrir | Solicitar estado; requiere validación de red real |

`g` es índice derivado de tensión, **no CH₄ ppm ni %vol**. El código conserva lógica de rechazo de reapertura si continúa la condición de peligro; **no probado todavía** desde BeaglePlay.

## 5. Lógica y umbrales en firmware

**Revisión `SCI_DIAG_ADC_R2_THREAD`:** `m` es la muestra en mV después del divisor,
`r` las cuentas ADC y `q` su calidad. No se usan cuentas crudas como si fueran mV.
Con una muestra inválida `g` puede conservar el valor anterior. El arranque sigue
cerrado y no se incorpora apertura automática ni selección de política USB/jack.
Consultar [diagnóstico y mediciones](../../docs/DIAGNOSTICO_NODOS_Y_PANEL.md).

```c
#define UMBRAL_GAS_ALERTA 28.0f
#define UMBRAL_GAS_CORTE  35.0f
#define RELE_ON_ABRIR_GAS   0   // LOW
#define RELE_OFF_CORTAR_GAS 1   // HIGH
```

Los umbrales son índices experimentales del firmware y se deben ajustar al **sensor físico identificado**; no equivalen a un límite normativo de concentración. El código filtra muestras, puede declarar falla de plausibilidad y cuenta varias lecturas implausibles seguidas. **No extrapolar el ensayo de GPIO a un sistema de gas real.**

## 6. Pruebas y resultados realmente reportados

Consultar [diagnóstico eléctrico de N1](../../docs/evidencias/NODO1_DIAGNOSTICO_2026-11-30.md) y [matriz](../../docs/MATRIZ_DE_VERIFICACION.md).

- **Continuidades observadas:** GND entre ESP32/MQ/relé; +5V–DC+; L7805 IN/GND/OUT a su respectivo riel; condensadores de entrada y salida a rieles correspondientes.
- **Relé en reposo:** COM–NC pita; COM–NO OL **con contactos aislados de la carga**.
- **LED rojo:** resistencia ≈330–335 Ω, cátodo a GND con continuidad, caída en modo diodo de 1,6–2,2 V; una dificultad de encendido se investigó, sin reporte de prueba final bajo energía.
- **Riel +5V–GND / MQ VCC–GND:** ~35 Ω en circuito soldado; se desconoce reparto real de cargas. Se revisó el uso del L7805, pero **no** se midió tensión regulada bajo carga ni temperatura.
- **Alerta:** se reportó brevemente 0 Ω de 5V a pin 3V3, luego lectura variable; falta revisión física de aislamiento. **No interpretar como certificado de ausencia de corto.**

## 7. Pruebas pendientes / criterios

| ID | Ensayo | Criterio | Situación |
|---|---|---|---|
| PV-13 | Verificación eléctrica completa sin fuentes | Aislamiento 5V/3V3, riel 5V medido, niveles GPIO dentro de especificación | **parcial** |
| PV-04A | Simular lógica de cierre con relé y pilotos | Rojo ON verde OFF ante corte, verdes/rojos mutuamente excluyentes, prueba de arranque | **pendiente** |
| PV-03 | CoAP / CBOR y repetición idempotente | Respuesta 2.04 y estado estable | **pendiente** |
| PV-07 | Operación sin central y activación del Nodo 3 | Registro de acción y confirmación red | **pendiente** |
| PV-14 | Caja/baquelita/fuente | Termometría, cableado fijo, pruebas cruzadas | **pendiente** |

**Herramientas:** multímetro, monitor serial, ESP-IDF, test unitario C, logs CoAP/Thread, video; implementar I2 y verificar I3 salvo reparto firmado diferente. Repetir pruebas eléctricas con fuente desconectada antes de energizar; no usar gas real.

## 8. Compilación / monitor

```bash
cd firmware/nodo1_tren_gas
idf.py set-target esp32c6
idf.py build
# Solo si el montaje está aprobado eléctricamente:
idf.py -p /dev/ttyACM0 flash monitor
```

En GNU/Linux usar el entorno ESP-IDF configurado y el puerto real `/dev/ttyUSB*` o `/dev/ttyACM*`; ver [GUIA_COMPILACION.md](../../docs/GUIA_COMPILACION.md). **`git pull` no programa la placa**.

## 9. Seguridad, limitaciones y documentación

Prototipo docente **sin certificación**; no instalar válvula real ni liberar gas combustible en la demostración. Evitar GPIO sobre 3,3V; usar protección y medición de corriente de cargas; revisar disipación del L7805ACV. El LED rojo **no permanece encendido si se pierde alimentación**, por lo que no representa por sí mismo un diseño industrial fail-safe.

Links: [arquitectura](../../docs/ARQUITECTURA.md), [requisitos](../../docs/REQUERIMIENTOS.md), [matriz](../../docs/MATRIZ_DE_VERIFICACION.md), [evidencias fotográficas](../../docs/evidencias/README.md).

## 10. Evidencia fotográfica del Nodo 1

**Fotografías aportadas por el equipo el 30/11/2026.** Corresponden al montaje de ESP32-C6, sensor de gas, relé y dos pilotos indicadores. **No se observa ninguna electroválvula física**; la indicación de válvula abierta/cerrada se simula con LEDs.

![F-01. Nodo 1: vista diagonal con sensor, relé y pilotos](../../docs/evidencias/fotos/nodo1/N1_detalle_lateral_rele_sensor_pilotos_2026-11-30.jpeg)

*F-01. Vista diagonal del Nodo 1: baquelita, placa ESP32-C6, módulo de gas, relé y LEDs verde/rojo. No verifica estado eléctrico del relé ni mediciones del sensor.*

![F-02. Nodo 1: vista superior del módulo](../../docs/evidencias/fotos/nodo1/N1_vista_superior_sensor_rele_leds_2026-11-30.webp)

*F-02. Vista superior de la distribución de componentes y simulación de válvula por dos LEDs. La identificación exacta MQ-4/MQ-6 debe confirmarse leyendo la referencia del sensor; esta imagen no permite certificarla.*

**Evidencia complementaria:** [mediciones eléctricas parciales del Nodo 1](../../docs/evidencias/NODO1_DIAGNOSTICO_2026-11-30.md). Las fotos no sustituyen mediciones de voltaje, aislamiento, corriente ni validación del relé energizado. Ver [índice completo](../../docs/evidencias/README.md).
