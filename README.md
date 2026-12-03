# TunnelSafe Mesh — Seguridad de Combustión Industrial

**Prototipo académico de Linux embebido** para monitoreo atmosférico y respuesta diferenciada en recintos con hornos y calderas a gas natural o GLP.

> **Alcance:** maqueta de demostración y aprendizaje. No es un detector industrial certificado ni debe utilizarse para controlar una instalación real de combustible. Las lecturas de sensores MQ son índices experimentales, **no ppm calibradas**.

## Acceso rápido a los cuatro módulos

| Módulo | Función y montaje | Firmware / documentación | Evidencia |
|---|---|---|---|
| **[Nodo 1 — Tren de gas](firmware/nodo1_tren_gas/README.md)** | Sensor MQ (*referencia física por confirmar*), relé y pilotos **verde/rojo** que **simulan** una electroválvula; no hay válvula real | [ESP32-C6, GPIO2 y GPIO4](firmware/nodo1_tren_gas/) | [Diagnóstico eléctrico](docs/evidencias/NODO1_DIAGNOSTICO_2026-11-30.md) · [Fotos](docs/evidencias/README.md#nodo-1--sensor-combustible-relé-y-pilotos-verderojo) |
| **[Nodo 2 — Horno y chimenea](firmware/nodo2_horno/README.md)** | MQ-7, **BMP180 GY-68** (temperatura/presión, no humedad), relé y ventilador | [ESP32-C6, GPIO3/5/6/7](firmware/nodo2_horno/) | [Fotos](docs/evidencias/README.md#nodo-2--sensor-de-co-sensor-digital-relé-y-ventilador) |
| **[Nodo 3 — Pasillo](firmware/nodo3_pasillo/README.md)** | MQ-7, buzzer y LED **convencional**; alarma local por sonda inválida observada | [ESP32-C6, GPIO3/10/11](firmware/nodo3_pasillo/) | [Registro serial](docs/evidencias/NODO3_PRUEBA_SERIAL_2026-11-30.md) · [Video parcial](docs/evidencias/video/N3_demostracion_serie_y_baliza_2026-11-30.mp4) |
| **[BeaglePlay — Central Linux](beagleplay/README.md)** | SBC con Debian; OTBR/Thread (RCP ESP32-C6), demonio Python, panel web, 5 LEDs USR, factory reset (RF-02) y config web (RF-01) | [Central (código)](beagleplay/central/README.md) · [Integración](beagleplay/README.md) | **OBS-P parcial** (02–03/12): software montado como servicios systemd; falta integración con nodos y verificación cruzada |

[**Ver fotografías del conjunto**](docs/evidencias/README.md#evidencia-general-del-sistema)

## Entregables académicos

> **Documentación consolidada:** [`documentacion/README.md`](documentacion/README.md) reúne en
> un solo documento la descripción del sistema, los tres nodos, arquitectura, requerimientos,
> matriz de verificación, estado de la central y las observaciones de banco del equipo.

| Entregable de la rúbrica | Ubicación |
|---|---|
| Documentación consolidada (índice maestro) | [documentacion/README.md](documentacion/README.md) |
| Descripción y arquitectura | Esta portada + [Arquitectura](docs/ARQUITECTURA.md) |
| Análisis de requerimientos | [Requerimientos funcionales y no funcionales](docs/REQUERIMIENTOS.md) |
| Matriz de pruebas unitarias y de integración | [Matriz de verificación](docs/MATRIZ_DE_VERIFICACION.md) — herramientas, implementador, verificador, evidencia y estado |
| Código del sistema | [Firmware ESP32-C6](firmware/) + [BeaglePlay](beagleplay/) (integración pendiente) |
| Bring-up, factory reset y operación | [Manual de usuario](docs/MANUAL_USUARIO.md) — procedimientos previstos, por validar en BeaglePlay |
| Roles y aportes del equipo | [Roles y aportes](docs/ROLES_Y_APORTES.md) — completar nombres y firmas reales |
| Declaración de IA y resultados de chats | [Uso y verificación de IA](docs/USO_IA.md) · [Resultados de chats](docs/ia/RESULTADOS_CHATS.md) — faltan exportaciones completas |
| Video explicativo del sistema | [Índice de evidencias y guía del video](docs/evidencias/README.md#guia-del-video-demostrativo) — video integral pendiente |
| Fotos, logs, resultados observados | [Evidencias](docs/evidencias/README.md) |
| Compilación en entorno principal | [Guía para Ubuntu y ESP-IDF](docs/GUIA_COMPILACION.md) |

## Estado comprobado y pendientes

- **Nodo 1:** inspecciones eléctricas parciales documentadas. No se ha demostrado el encendido seguro del conjunto ni la conmutación completa del relé y pilotos.
- **Nodo 2:** código y montaje fotografiado. Las fotografías **no prueban** lectura I²C ni actuación bajo umbral; anexar ensayo y registro independiente.
- **Nodo 3:** monitor serial, lectura de índice experimental, alarma local ante desconexión del MQ-7 y recuperación al reconectarlo **observados**. No significa calibración a ppm ni enlace verificado con BeaglePlay.
- **BeaglePlay:** malla Thread (OpenThread + RCP ESP32-C6, `leader` en canal 25, dataset persistente), demonio Python con lógica diferenciada, panel web, 5 LEDs USR, factory reset por botón (RF-02) y configuración por web (RF-01) **montados y corriendo como servicios systemd** (02–03/12). **Pendientes:** integración end-to-end con los 3 nodos, SoftAP del bring-up sin consola, instrumentación de recursos y verificación cruzada. Código en [`beagleplay/central/`](beagleplay/central/).
- **Carcasa final, validación cruzada y video completo:** pendientes de evidencias verificadas.

La matriz utiliza **OBS-P** (observado pendiente de repetición cruzada), **PEND** y **APROB**. Solo marcar APROB con medición, registro y persona verificadora diferente de quien implementó.

## Organización del repositorio

```text
README.md                        # índice y descripción breve
firmware/
  nodo1_tren_gas/                # firmware, README, CMake y configuraciones
  nodo2_horno/
  nodo3_pasillo/
beagleplay/
  README.md                      # punto de entrada para la SBC, pendientes y enlaces
docs/
  ARQUITECTURA.md
  REQUERIMIENTOS.md
  MATRIZ_DE_VERIFICACION.md
  MANUAL_USUARIO.md
  ROLES_Y_APORTES.md
  USO_IA.md
  GUIA_COMPILACION.md
  evidencias/README.md           # índice visual, registros, video y su guía
  ia/RESULTADOS_CHATS.md
```

**Historial y origen de evidencias:** conservar fechas, logs y registros tal como se capturaron. Ubuntu es el entorno principal de desarrollo; no atribuir a Ubuntu pruebas históricas ejecutadas desde otra plataforma.
