# Nodo 2 — Horno/chimenea: CO, temperatura y extractor (ESP32-C6)

> **Compilación r2:** requiere `main/secret_dataset.h` generado con el dataset
> privado de la central, CLI activada y reconstrucción con ESP-IDF. Ver
> [integración de la malla](../../docs/INTEGRACION_RAMA_THREAD.md). Los binarios
> compilados desde `4422537` contienen el dataset anterior y no son la entrega r2.


**Proyecto:** [Seguridad de Combustión Industrial](../../README.md). **Actualización diagnóstica:** 03/12/2026. **Código:** [`main/nodo2_horno.c`](main/nodo2_horno.c).

> **Alcance real:** este nodo monitorea un índice experimental de CO y temperatura del recinto; acciona un extractor de maqueta. Es una demostración educativa, no un controlador industrial de ventilación segura. La evidencia real de prueba física del Nodo 2 la aportará el integrante responsable.

## 1. Función y lugar en el sistema

Se ubica conceptualmente cerca del horno/chimenea: sensor MQ-7 (CO) y sensor digital **BMP180 GY-68** (temperatura y presión), con relé de extractor. En el proyecto original se citó BME680, pero un commit del **27/11/2026 (`0254ff6`) lo reemplazó por BMP180**. Por tanto, no declarar medición real de humedad ni VOC del BMP180.

El firmware acciona el extractor por CO, temperatura o falla local, además de una
petición remota. **No está implementado un enclavamiento global** que bloquee esta
salida ante gas combustible en otro nodo; esa función requiere diseño y validación.

## 2. Mapa de pines y alimentación

| Señal | ESP32-C6 | Componente | Observaciones |
|---|---|---|---|
| ADC gas | **GPIO3 / ADC1_CH3** | MQ-7 AO | Divisor R1 10kΩ / R2 15kΩ reduce 5V a máx. 3V nominales |
| I²C SDA | **GPIO6** | BMP180 SDA | 3,3 V; módulo GY-68, dirección 0x77 |
| I²C SCL | **GPIO7** | BMP180 SCL | 3,3 V |
| Control relé | **GPIO5** | `IN` de relé 5 V | Código supone activo LOW; comprobar entrada de 3,3 V |
| Alimentación periféricos | +5 V | MQ-7 VCC, relé DC+ | Regulación local desde 12 V, confirmar topología real |
| Alimentación BMP180 | 3V3 | BMP180 VIN | Solo tensión validada con el módulo concreto |
| Tierra común | GND | sensor, relé, SBC | Verificar continuidad y corriente |

## 3. Conexiones y cableado

| # | Origen | Destino | Comprobación |
|---|---|---|---|
| 1 | +5 V | MQ-7 `VCC`, relé `DC+` | Voltaje y corriente admisibles |
| 2 | GND común | MQ-7 GND, relé DC−, ESP32 GND, retorno extractor | Continuidad compartida |
| 3 | MQ-7 AO | R1 10 kΩ → unión con R2/GPIO3 | No aplicar 5 V directo a GPIO3 |
| 4 | Unión del divisor | R2 15 kΩ→GND y GPIO3 | Vin×15/(10+15) ≈0,6 Vin |
| 5 | GPIO6 / GPIO7 | BMP180 SDA / SCL | Buses hardware I²C |
| 6 | 3V3 y GND | BMP180 VIN y GND | BMP180 no mide humedad |
| 7 | GPIO5 | `IN` relé | Comprobar trigger LOW/3,3V antes de activar |
| 8 | +12 V | Relé COM | **Solo para maqueta con motor adecuado**, no instalaciones reales |
| 9 | Relé NO | Extractor positivo | Motor y fuente compatibles; aislamiento y supresión de transitorios |
| 10 | Extractor negativo | retorno 12 V | Comprobar fijaciones/protección |

Si el módulo relé tiene contactos COM/NO/NC, la denominación **NC** del relé no es una característica de la carga. Verificar cableado físico con multímetro antes de conectar fuente.

## 4. Recursos de red y contrato de datos

| Recurso | Método | Payload | Propósito |
|---|---|---|---|
| `/env/air` | GET | CBOR `{t,c,T,h,x,f,m,r,q,l,R}` | índice, temperatura, salida lógica, falla, ADC y demandas local/remota |
| `/act/extractor` | PUT confirmable | CBOR 1 solicitar / 0 liberar demanda remota | La protección local puede mantener `x=1` después de liberar `R` |

`c` es **índice normalizado 0–100**, NO ppm. `T` representa temperatura; `h=0` no significa humedad real igual a cero. El BMP180 proporciona también presión si el firmware decide exponerla en el futuro.

## 5. Lógica y umbrales presentes en el código

```c
#define UMBRAL_CO_ALERTA      15.0f
#define UMBRAL_CO_EXTRACCION  18.0f
#define UMBRAL_CO_APAGADO     12.0f
#define UMBRAL_TEMP_ALERTA    60.0f
#define RELE_ON_EXTRACTOR      0  // LOW
#define RELE_OFF_EXTRACTOR     1  // HIGH
```

Son **valores experimentales internos**, no límites industriales de exposición a CO. La histéresis pretende evitar cambios repetitivos; calibración real y criterios de seguridad quedan pendientes. El firmware incluye driver I²C propio para BMP180 y deja `h=0` en telemetría.

**Revisión `SCI_DIAG_ADC_R2_THREAD`:** salida = **demanda local OR demanda remota**.
Corrige que el muestreo local anulara una orden remota ON cuando la lectura estaba
por debajo de 12. El caso web ON=6 / lectura=7 se verifica en una prueba C nativa;
falta repetirlo en la placa. Los valores locales 18/12 y GPIO5 activo LOW se conservan.
`m/r/q` diagnostican ADC; `l/R` identifican el origen de la demanda. Un `x=1` solo
representa la salida ordenada. Ver [diagnóstico](../../docs/DIAGNOSTICO_NODOS_Y_PANEL.md).

## 6. Pruebas y resultados con evidencia disponible

- En el repositorio hay firmware ESP-IDF para MQ-7, BMP180 y salida GPIO5, y commits que reportan ajuste de índices del sensor.
- **Actualización reportada el 03/12:** sensores y activación de alarma en N3 funcionaron; el ventilador arrancó al superar una lectura de 29 con umbral web 6. Es observación parcial; 29 no es una constante del código revisado. Falta log asociado al firmware grabado, medición eléctrica y repetición cruzada. No marcar APROB.
- El README antiguo mencionaba valores en aire limpio y gas; son afirmaciones anteriores del proyecto, pendientes de anexar junto con los datos originales del ensayo.

Consultar [matriz PV-04B, PV-03, PV-05, PV-06](../../docs/MATRIZ_DE_VERIFICACION.md). La evidencia física que aporten compañeros podrá adjuntarse bajo `docs/evidencias/` con fecha, commit, nombre de verificador y resultados.

## 7. Pruebas pendientes / criterios

| ID | Ensayo | Evidencia esperada |
|---|---|---|
| PV-04B | Acción local por condición lógica de CO, histéresis y extractor | video, log CO índice, medición salida y tiempo |
| PV-03 | CoAP CBOR y duplicados `PUT` | test unitario/repetición de comando, capturas |
| PV-05 | Falla de sensor y timeout en central | log + multímetro y ejecución cruzada |
| PV-06/PV-12 | Thread y BeaglePlay | conexión real, ruta, peticiones CoAP y recepción |
| PV-14 | Acabado y seguridad del recinto prototipo | foto carcasa, alimentación y bornes protegidos |

## 8. Compilación y monitor

```bash
cd firmware/nodo2_horno
idf.py set-target esp32c6
idf.py build
# Solo con hardware aprobado:
idf.py -p /dev/ttyACM0 flash monitor
```

Revisar [guía GNU/Linux](../../docs/GUIA_COMPILACION.md); identificar el puerto real. Conservar el archivo fuente `.c` y `CMakeLists` originales.

## 9. Seguridad y documentación

No generar CO ni humo peligroso para mostrar el prototipo, no utilizar extractores convencionales ante posible fuga de combustible, y no considerar MQ-7 como sensor de concentración certificada. Validar corriente y lógica del relé. Links: [arquitectura](../../docs/ARQUITECTURA.md), [requisitos](../../docs/REQUERIMIENTOS.md), [matriz](../../docs/MATRIZ_DE_VERIFICACION.md), [fotos](../../docs/evidencias/README.md).

## 10. Evidencia fotográfica del Nodo 2

**Fotografías aportadas por el equipo el 30/11/2026.** Se observa el nodo de horno/chimenea con ESP32-C6, módulo de relé, sensor de gas, módulo ambiental y ventilador de maqueta. El firmware actual utiliza **BMP180 (GY-68)**; una fotografía del módulo no prueba que las lecturas I²C sean correctas.

![F-03. Nodo 2: vista oblicua del conjunto y ventilador](../../docs/evidencias/fotos/nodo2/N2_vista_oblicua_sensores_ventilador_2026-11-30.jpeg)

*F-03. Conjunto Nodo 2 con ventilador y módulo de relé: evidencia física de ensamblaje.*

![F-04. Nodo 2: vista superior del cableado y sensores](../../docs/evidencias/fotos/nodo2/N2_vista_superior_montaje_ventilador_2026-11-30.jpeg)

*F-04. Vista superior de conexiones y distribución de sensores y actuador.*

![F-05. Nodo 2: vista lateral con ventilador](../../docs/evidencias/fotos/nodo2/N2_vista_lateral_conexion_ventilador_2026-11-30.jpeg)

*F-05. Vista lateral de la baquelita y el extractor. Las aspas inmóviles en una fotografía no confirman encendido, velocidad ni respuesta a umbrales.*

**Pendiente:** evidencia de monitor serial del Nodo 2, medición de temperatura BMP180, comando/estado del relé y ensayo funcional con tiempo registrado. Ver [índice](../../docs/evidencias/README.md) y [matriz](../../docs/MATRIZ_DE_VERIFICACION.md).
