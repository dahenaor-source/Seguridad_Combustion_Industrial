# Seguridad de Combustión Industrial — TunnelSafe Mesh

**Prototipo académico de monitoreo atmosférico y respuesta diferenciada para salas con hornos o calderas alimentados por gas natural/GLP.**

**Corte documental:** 30 de noviembre de 2026. **Entrega documental:** 1 de diciembre de 2026. **Demostración objetivo:** 4 de diciembre de 2026.

> **Alcance de seguridad:** prototipo educativo, **no** detector certificado ni sistema de protección industrial autorizado. No usar para controlar una instalación real de combustible. Los índices calculados con sensores MQ no equivalen a ppm calibrados, y el circuito no demuestra conformidad con certificaciones de atmósferas explosivas.

## 1. Problema y propuesta

Los recintos industriales con equipos a gas pueden presentar riesgos distintos: gases de combustión incompleta (CO) o fugas de combustible sin quemar (CH₄/GLP). La acción de mitigación no debe ser idéntica. Ante CO, el proyecto plantea alarma y extracción donde el diseño sea seguro; ante sospecha de combustible, plantea corte del suministro y alarma sin encender un extractor convencional que pueda representar una fuente de ignición. La lógica es de **seguridad diferenciada**; su validación industrial queda fuera del alcance del prototipo.

## 2. Arquitectura

- **SBC:** BeaglePlay con Linux embebido, prevista como router de borde Thread y central de control C/C++17, portal web, bring-up, factory reset e instrumentación del sistema. **Implementación e integración de compañeros pendientes de incorporar en esta versión.**
- **Nodos:** tres ESP32-C6 con firmware ESP-IDF, radio IEEE 802.15.4/OpenThread, recursos CoAP y mensajes CBOR.
- **Red de desarrollo:** canal Thread 25, con selección dinámica de canal **planificada**, no demostrada todavía.

| Módulo | Sensores y salidas de la maqueta | Pines ESP32-C6 | Situación al 30/11 |
|---|---|---|---|
| **Nodo 1 — tren de gas** | Sensor etiquetado en firmware como **MQ-6**; relé + **LED verde/rojo** como simulación de válvula (no existe electroválvula real) | AO→GPIO2, relé IN→GPIO4 | Inspección y mediciones eléctricas parciales; **energización funcional del relé no validada aquí** |
| **Nodo 2 — horno/chimenea** | MQ-7 CO + **BMP180 GY-68** (temperatura/presión, no humedad) + relé/extractor | GPIO3, I²C GPIO6/7, relé GPIO5 | Firmware presente; README informa pruebas previas, pero **evidencia física actual del equipo pendiente de adjuntar** |
| **Nodo 3 — pasillo** | MQ-7 CO + buzzer + **LED convencional** con resistencia limitadora; **no LED estrella** | GPIO3, GPIO10, GPIO11 | **Prueba local observada**: monitor USB-serie a 115200 baudios, detección de desconexión, baliza ON y recuperación |
| **Central** | BeaglePlay + LEDs/panel web previstos | A confirmar con implementación | **Pendiente de compañeros** |

> **Identidad del sensor Nodo 1:** el BOM original decía MQ-4, mientras el firmware y README dicen MQ-6. Se debe fotografiar/leer la referencia física y resolverla antes de asegurar compatibilidad o calibración.

## 3. Estado real frente a lo implementado

**Evidencia observada en Nodo 3:** un monitor serie USB a **115200 baudios** mostró `nodo3_pasillo` y anuncios OpenThread; se observó `CO=7.0%` y `6.8%` con `falla=0`, luego `MQ-7 implausible (0 mV)`, `baliza=ON`, `falla=1`, con buzzer y LED actuando; al reconectar el sensor, `baliza=OFF`, `falla=0`. Esto **no** demuestra calibración a ppm, enlace multihop ni integración con BeaglePlay.

**Evidencia parcial Nodo 1:** continuidad de tierras y alimentación, contactos COM–NC/COM–NO del relé en reposo, resistencia de 330 Ω y retorno a GND de LED rojo, conexiones de L7805ACV y condensadores. La salida +5 V midió **≈35 Ω a GND** con todo soldado; su origen no está aislado. No equivale a autorización de energizar.

**Pendiente prioritario:** BeaglePlay→ESP32, bring-up, factory reset, panel web/LEDs, instrumentación soft, carcasa, pruebas cruzadas completas, seguridad de mensajes, calibración y video.

## 4. Estructura documental

| Archivo | Propósito |
|---|---|
| [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) | Diseño, escenarios, hardware real frente al previsto |
| [docs/REQUERIMIENTOS.md](docs/REQUERIMIENTOS.md) | RF/RNF, trazabilidad y alcance |
| [docs/MATRIZ_DE_VERIFICACION.md](docs/MATRIZ_DE_VERIFICACION.md) | Casos, criterios, herramientas, estado y verificador independiente |
| [docs/MANUAL_USUARIO.md](docs/MANUAL_USUARIO.md) | Flujo de uso no experto; bring-up/reset marcados como pendientes |
| [docs/ROLES_Y_APORTES.md](docs/ROLES_Y_APORTES.md) | Responsabilidad individual, aportes y evidencia de autoría |
| [docs/USO_IA.md](docs/USO_IA.md) | Declaración de IA y mecanismo de validación |
| [docs/ia/RESULTADOS_CHATS.md](docs/ia/RESULTADOS_CHATS.md) | Resultados de interacciones de IA verificadas o pendientes |
| [docs/PLAN_ENTREGA.md](docs/PLAN_ENTREGA.md) | Entrega de documentos 01/12 y demostración 04/12 |
| [docs/GUIA_VIDEO.md](docs/GUIA_VIDEO.md) | Guion y tomas del video explicativo (pendiente) |
| [docs/INSTRUCCIONES_SUBIDA_GITHUB.md](docs/INSTRUCCIONES_SUBIDA_GITHUB.md) | Flujo Git reproducible en GNU/Linux sin modificar firmware |
| [docs/REGISTRO_INTEGRACION_BEAGLEPLAY.md](docs/REGISTRO_INTEGRACION_BEAGLEPLAY.md) | Hoja para las pruebas de la central a incorporar por compañeros |
| [docs/evidencias/NODO1_DIAGNOSTICO_2026-11-30.md](docs/evidencias/NODO1_DIAGNOSTICO_2026-11-30.md) | Medidas reportadas de Nodo 1 |
| [docs/evidencias/NODO3_PRUEBA_SERIAL_2026-11-30.md](docs/evidencias/NODO3_PRUEBA_SERIAL_2026-11-30.md) | Registro histórico del monitor serie y alarma local (con procedencia original conservada) |
| [docs/evidencias/INDICE_FOTOGRAFIAS.md](docs/evidencias/INDICE_FOTOGRAFIAS.md) | Espacios para fotografías del montaje y funcionamiento |
| [docs/GUIA_COMPILACION.md](docs/GUIA_COMPILACION.md) | Ubuntu GNU/Linux: compilación, flasheo, monitor y diagnóstico |
| [docs/CANALES.md](docs/CANALES.md) | Decisión sobre canal Thread (archivo existente, sin cambios) |
| [firmware/nodo1_tren_gas/README.md](firmware/nodo1_tren_gas/README.md) | Ficha técnica Nodo 1 |
| [firmware/nodo2_horno/README.md](firmware/nodo2_horno/README.md) | Ficha técnica Nodo 2 |
| [firmware/nodo3_pasillo/README.md](firmware/nodo3_pasillo/README.md) | Ficha técnica Nodo 3 |

**Nota de trazabilidad:** la primera prueba serial documentada del Nodo 3 se realizó desde un computador de desarrollo externo a Linux. Su entorno real se conserva únicamente en el registro histórico de evidencias; no se declara una prueba de compilación o flasheo ejecutada en Linux sin haberla repetido.

## 5. Cómo ejecutar el firmware

Las tres carpetas `firmware/nodo{1,2,3}_...` conservan los **archivos `.c`, `CMakeLists.txt` y `sdkconfig.defaults` originales**. Esta entrega actualiza documentación, no el binario ni el código de control. Para instalar ESP-IDF y compilar, seguir [GUIA_COMPILACION.md](docs/GUIA_COMPILACION.md).

## 6. Criterio de finalización

La aprobación académica requiere mostrar comunicación SBC–microcontrolador, sensado/actuación, bring-up, factory reset, UI o LEDs+web, carcasa, instrumentación soft, matriz firmada por implementador y verificador distinto, repositorio, aportes, IA declarada y video. **Una casilla prevista no es una prueba aprobada**: registrar fecha, medición y evidencia del resultado.

## 7. Imágenes y autoría de los ensayos

Se incorporaron **nueve fotografías aportadas el 30/11/2026** y un **video corto del Nodo 3**. Se clasifican por nodo, se muestran directamente en sus README y se vinculan desde el [índice de evidencias fotográficas](docs/evidencias/INDICE_FOTOGRAFIAS.md). La fotografía histórica F-00 del Nodo 3 permanece sin alteraciones. Los archivos permiten demostrar la existencia física del prototipo, no validan por sí solos conexiones eléctricas, calibración, tiempos de respuesta ni enlace con BeaglePlay.

![Montaje conjunto de las tres baquelitas](docs/evidencias/fotos/conjunto/CONJUNTO_vista_frontal_tres_nodos_2026-11-30.webp)

*Figura F-08. Montaje conjunto de Nodos 1, 2 y 3 con ventilador de maqueta. Fotografía suministrada por el equipo; función de cada placa descrita en los README individuales.*

**Ver por módulo:** [Nodo 1 — 2 fotos](firmware/nodo1_tren_gas/README.md#10-evidencia-fotográfica-del-nodo-1) · [Nodo 2 — 3 fotos](firmware/nodo2_horno/README.md#10-evidencia-fotográfica-del-nodo-2) · [Nodo 3 — foto y video](firmware/nodo3_pasillo/README.md#10-evidencia-fotográfica-y-video-del-nodo-3).

Para la entrega académica, completar nombres y firmas de [roles/aportes](docs/ROLES_Y_APORTES.md) y de las pruebas en la [matriz](docs/MATRIZ_DE_VERIFICACION.md). La actualización de evidencias no modifica archivos `.c`, ni demuestra funcionalidades de la central aún pendientes.
