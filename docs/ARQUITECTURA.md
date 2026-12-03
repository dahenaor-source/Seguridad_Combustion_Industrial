# Arquitectura — Seguridad de Combustión Industrial

**Versión documental: 30/11/2026.** Fuente técnica: implementación actual del repositorio `firmware/` y observaciones de banco del equipo. Diferenciar explícitamente **prototipo**, **diseño previsto** y **verificación**.

## 1. Alcance

El prototipo académico protege de forma conceptual un recinto con equipos de combustión a gas natural/GLP. Propone dos respuestas distintas: **CO / combustión incompleta → extracción y alarma**, **fuga de combustible → corte del suministro y alarma, sin activar extractor convencional**. No reemplaza los controladores o protecciones certificados de un horno ni funciona como instalación de seguridad real.

## 2. Bloques

```text
Supervisor (navegador) -- Wi-Fi / red local --> BeaglePlay (Linux, C/C++17) [PENDIENTE]
                                               |
                                         OTBR / RCP [PENDIENTE]
                                               |
                                    IEEE 802.15.4 / Thread
                           +-------------------+-------------------+
                           |                   |                   |
                      ESP32-C6 N1         ESP32-C6 N2         ESP32-C6 N3
                     MQ-6* / GPIO2        MQ-7 / GPIO3        MQ-7 / GPIO3
                     Relé / GPIO4         BMP180 / I2C        Buzzer / GPIO10
                     LEDs verde/rojo      Relé / GPIO5        LED / GPIO11
                     (simulación)         Extractor             (convencional)
```

\* MQ-6 es la referencia del firmware; el BOM original consignó MQ-4. Confirmar físicamente la referencia antes de finalizar la entrega.

El diseño usa IPv6/6LoWPAN, recursos CoAP con CBOR, y canal 25 durante desarrollo. Ver [CANALES.md](ARQUITECTURA.md#gestion-del-canal-thread). **Anuncios de red del Nodo 3 no demuestran todavía que los nodos hayan establecido una red malla entre sí ni integración con BeaglePlay.**

## 3. Hardware por nodo

| Unidad | Sensor | Actuador físico montado / esperado | Estado |
|---|---|---|---|
| N1, tren de gas | MQ-6 según firmware, ADC GPIO2 | Relé 5 V accionando indicadores **verde (válvula simulada abierta)** y **rojo (simulada cerrada)**. No hay solenoide real | Cableado y pruebas parciales; señal GPIO4→IN con nivel lógico pendiente de confirmar |
| N2, chimenea | MQ-7 ADC GPIO3; BMP180 I²C GPIO6/7 | Relé 5 V a extractor 12 V, **según README** | Evidencia de integración física por adjuntar |
| N3, pasillo | MQ-7 ADC GPIO3 | Buzzer activo 5 V y **LED indicador convencional** con resistencia 330 Ω; no LED estrella | Funcionamiento local observado en banco; revisar adecuación de corriente GPIO10 |
| Central | — | BeaglePlay, panel web, 5 LEDs, configuración, restauración e instrumentación **previstos** | A integrar cuando compañeros publiquen implementación y logs |

**Alimentación:** 12 V DC en los nodos y 5 V para periféricos mediante L7805ACV montado por el equipo (lineal, **no Buck conmutado**) donde corresponda. ESP32-C6 del ensayo N3 por USB. No alimentar el pin 3V3 con 5 V. Revisar disipación y cargas antes de energizar conjuntos completos.

## 4. Sensores y transmisión

| Unidad | Recurso | Variables previstas |
|---|---|---|
| N1 | `GET /env/air` | CBOR `{t,g,v,f}`; índice gas (0–100, no ppm), válvula lógica, falla |
| N2 | `GET /env/air` | `{t,c,T,h,x,f}`; CO índice, temperatura BMP180, `h=0` reservado porque BMP180 **no mide humedad**, extractor, falla |
| N3 | `GET /env/air` | `{t,c,a,f}`; CO índice, baliza, falla |

Actuación por `PUT /act/cutoff`, `/act/extractor` y `/act/alarm` respectivamente. El código implementa manejadores CoAP. La seguridad criptográfica extremo a extremo, el rol de la BeaglePlay y el control distribuido **aún necesitan prueba de integración**. No se deben utilizar para controlar instalaciones de gas real.

## 5. Lógica de mitigación

**N1:** el firmware supone relé activo con GPIO4 LOW (modo que debe medirse en el relé físico). La simulación LED verde/rojo indica contacto NO/NC de un relé alimentado; **no demuestra el cierre mecánico de una válvula**. Si se corta toda alimentación, los dos pilotos se apagan; por eso esta señalización no es fail-safe por sí misma.

**N2:** el código define alerta CO índice ≥15, extractor ON ≥18, apagado ≤12, alerta térmica a 60 °C; se deben comprobar físicamente umbrales e histéresis. Una falla de sensor debe forzar salida segura, según el diseño.

**N3:** el código define alarma índice CO ≥45, apagado ≤30, o falla ADC/plausibilidad; bit de alarma local se combina con comando remoto. LED y buzzer destellan cada 150 ms cuando el estado es ON. Se observó **falla al retirar sensor**, aviso audible/visual y recuperación al reconectarlo. El índice normalizado es una transformación de voltaje, no un dato calibrado de CO en ppm.

**Prioridad global:** un escenario de fuga combustible debe bloquear extractores no aptos. Si coexisten anomalías, se necesita diseño y ensayo de arbitraje central para evitar comandos inseguros. **No declarar esta prioridad como ya probada.**

## 6. Interfaces de usuarios no expertos (pendiente de integración)

El entregable prevé un primer arranque con portal local, identificación de zonas, umbrales, visualización de nodos/alertas y procedimiento físico de restauración. Se documenta el flujo de usuario en [MANUAL_USUARIO.md](MANUAL_USUARIO.md), señalado como **especificación para validación**, no funcionalidad completada.

## 7. Limitaciones y pruebas

- MQ-7 requiere procedimiento de calentamiento/calibración; MOX no es detector industrial certificado y reacciona a sustancias adicionales.
- No usar fuentes reales de gas combustible ni generar CO para demostrar el prototipo en un entorno no controlado. Preferir simulación de señal o banco supervisado sin gases peligrosos.
- Medir consumo real de buzzer y verificar que GPIO10 sea una **entrada de control**, no la fuente directa de 5 V si excede capacidad del GPIO.
- BeaglePlay/OTBR, C++17, instrumentación, web y carcasas se incorporarán con evidencias de compañeros.
- Consultar trazabilidad de [REQUERIMIENTOS.md](REQUERIMIENTOS.md) y [MATRIZ_DE_VERIFICACION.md](MATRIZ_DE_VERIFICACION.md).


---

## Gestión del canal Thread

**Versión 30/11/2026.** La implementación ESP32-C6 presente en el repo fija **canal 25 (2475 MHz)** durante desarrollo mediante `otLinkSetChannel(ot, 25)`. La BeaglePlay todavía **no ha demostrado** un servicio de selección automática ni una red integrada con los tres nodos.

### 1. Por qué canal 25 en banco

Thread usa IEEE 802.15.4 a 2,4 GHz y puede compartir espectro con Wi-Fi. Elegir canal 25 como valor inicial facilita reproducir pruebas y disminuir, según el entorno, interferencias de algunas redes Wi-Fi. La calidad real del enlace **depende de una exploración del espacio RF** y no puede garantizarse por el número de canal.

### 2. Diferencia entre anuncios y red establecida

Durante el ensayo serial previo del Nodo 3 se observaron mensajes de OpenThread `Send Advertisement`, `Sent IPv6 UDP msg` y `Send Announce on channel 13/14`. Estas líneas indican actividad de protocolo, pero **no demuestran que el canal operativo del nodo haya pasado a 13/14**, ni que exista enlace con BeaglePlay. Para demostrar comunicación se requiere conocer estado de rol, dataset activo, vecinos, contadores y un intercambio de datos con destino.

### 3. Selección dinámica — diseño pendiente

La arquitectura propone que **una sola entidad coordinadora (la central/Border Router)** mida la energía en canales compatibles, seleccione un canal apropiado y distribuya el dataset Thread. Los ESP32-C6 deben unirse mediante un proceso de commissioning válido y mantener la misma red/canal. No debe permitirse que cada nodo seleccione un canal arbitrario de manera independiente.

> **Decisión de alcance (03/12/2026):** el **Energy Scan está implementado** en la central
> (`thread_mesh.energy_scan()` → `ot-ctl scan energy`) y puede medir la energía por canal, pero
> **no se usa para seleccionar el canal de forma automática**. El sistema opera con **canal 25
> fijo** en un **dataset común** que comparten la central y los 3 nodos (hardcodeado en su
> firmware). El canal dinámico real exigiría que los nodos hicieran *joining* a la red
> (descubriendo el canal) en lugar de llevar el dataset fijo, lo cual es notablemente más
> complejo y **no se abordó por tiempo**. El Energy Scan queda como herramienta de diagnóstico
> y su uso para la selección automática es una **mejora futura**. Como el dataset es fijo y la
> central lo **recrea automáticamente** al arrancar, no se requiere comisionado manual ni uso
> de la CLI por parte del usuario.

Pasos futuros de verificación:

1. Registrar parámetros de BeaglePlay/OTBR y el RCP real; verificar soporte de scan/Spinel.
2. Ejecutar Energy Scan con la herramienta disponible en ese hardware, registrar tabla por canal y decidir criterio de selección.
3. Crear dataset de red en Border Router y comisionar los tres nodos.
4. Registrar `ot-ctl state`, vecinos/ruta, IPv6 y paquetes de `/env/air` desde SBC.
5. Forzar caída de un router **con una topología que tenga ruta alternativa** y medir reconvergencia.
6. Registrar resultados e instrumentos en PV-06/PV-12.

### 4. Estado de validación

| Prueba | Estado |
|---|---|
| Dataset Thread fijo común (canal 25) en central y nodos | Implementado; central lo recrea sola al arrancar |
| BeaglePlay en la malla (`leader`, canal 25) con RCP | Observado 02–03/12 |
| Actividad OpenThread de Nodo 3 por serial | Observada el 30/11 |
| Confirmación de enlace 3 nodos ↔ BeaglePlay | Pendiente (integración end-to-end) |
| Energy Scan de canal | Implementado como diagnóstico; **no** usado para selección automática (por tiempo) |
| Convergencia ≤8 s bajo topología redundante | Pendiente |
| Tráfico CoAP autenticado y cifrado | Pendiente |

**No marcar como completado** el proceso de red sin los logs de intercambio real, versión de software, fecha, topología y firma del verificador independiente.
