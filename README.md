# TunnelSafe Mesh — Seguridad de Combustión Industrial

**Prototipo académico de Linux embebido** para monitoreo atmosférico y respuesta diferenciada en recintos con hornos y calderas a gas natural o GLP.

> **Alcance:** maqueta de demostración y aprendizaje. No es un detector industrial certificado ni debe utilizarse para controlar una instalación real de combustible. Las lecturas de sensores MQ son índices experimentales, **no ppm calibradas**.

## Acceso rápido a los cuatro módulos

| Módulo | Función y montaje | Firmware / documentación | Evidencia |
|---|---|---|---|
| **[Nodo 1 — Tren de gas](firmware/nodo1_tren_gas/README.md)** | **MQ-6**, referencia confirmada por el equipo el 03/12; relé y pilotos **verde/rojo** que **simulan** una electroválvula | [ESP32-C6, GPIO2 y GPIO4](firmware/nodo1_tren_gas/) | [Diagnóstico eléctrico](docs/evidencias/NODO1_DIAGNOSTICO_2026-11-30.md) · [Fotos](docs/evidencias/README.md#nodo-1--sensor-combustible-relé-y-pilotos-verderojo) |
| **[Nodo 2 — Horno y chimenea](firmware/nodo2_horno/README.md)** | MQ-7, **BMP180 GY-68** (temperatura/presión, no humedad), relé y ventilador | [ESP32-C6, GPIO3/5/6/7](firmware/nodo2_horno/) | [Fotos](docs/evidencias/README.md#nodo-2--sensor-de-co-sensor-digital-relé-y-ventilador) |
| **[Nodo 3 — Pasillo](firmware/nodo3_pasillo/README.md)** | MQ-7, buzzer y LED **convencional**; alarma local por sonda inválida observada | [ESP32-C6, GPIO3/10/11](firmware/nodo3_pasillo/) | [Registro serial](docs/evidencias/NODO3_PRUEBA_SERIAL_2026-11-30.md) · [Video parcial](docs/evidencias/video/N3_demostracion_serie_y_baliza_2026-11-30.mp4) |
| **[BeaglePlay — Central Linux](beagleplay/README.md)** | SBC con Debian; OTBR/Thread (RCP ESP32-C6), demonio Python, panel web, 5 LEDs USR, factory reset (RF-02) y config web (RF-01) | [Central (código)](beagleplay/central/README.md) · [Integración](beagleplay/README.md) | **OBS-P parcial** (02–03/12): servicios systemd y comunicación con nodos observados; depuración y verificación cruzada pendientes |

[**Ver fotografías del conjunto**](docs/evidencias/README.md#evidencia-general-del-sistema)

**Revisión de despliegue del 04/12:** el equipo compiló los tres nodos de
`4422537`, pero la BeaglePlay ejecutaba `integra/thread-mesh-central` (`1bf46a8`),
con dataset Thread privado y ajustes CLI/UART que no estaban en `main`.
La revisión **`diagnostico-nodos-r2-thread`** conserva esos ajustes junto con el
control y diagnóstico de `4422537`. Antes de grabar se deben generar las cabeceras
privadas y reconstruir los tres proyectos. Ver el
[procedimiento de integración y despliegue](docs/INTEGRACION_RAMA_THREAD.md) y el
[diagnóstico de sensores, alimentación y panel](docs/DIAGNOSTICO_NODOS_Y_PANEL.md).
La compilación y el ensayo físico de esta combinación siguen pendientes; los
resultados anteriores no se transfieren automáticamente a un binario nuevo.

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
| Protocolo de ejecución de pruebas | [Protocolo de pruebas](docs/PROTOCOLO_DE_PRUEBAS.md) — cómo ejecutar cada PV, evidencia a capturar y guion de sustentación |
| Código del sistema | [Firmware ESP32-C6](firmware/) + [BeaglePlay](beagleplay/) (validación integral pendiente) |
| Bring-up, factory reset y operación | [Manual de usuario](docs/MANUAL_USUARIO.md) — procedimientos previstos, por validar en BeaglePlay |
| Roles y aportes del equipo | [Roles y aportes](docs/ROLES_Y_APORTES.md) — completar nombres y firmas reales |
| Declaración de IA y resultados de chats | [Uso y verificación de IA](docs/USO_IA.md) · [Resultados de chats](docs/ia/RESULTADOS_CHATS.md) — faltan exportaciones completas |
| Video explicativo del sistema | [Índice de evidencias y guía del video](docs/evidencias/README.md#guia-del-video-demostrativo) — video integral pendiente |
| Fotos, logs, resultados observados | [Evidencias](docs/evidencias/README.md) |
| Compilación en entorno principal | [Guía para Ubuntu y ESP-IDF](docs/GUIA_COMPILACION.md) |

## Estado comprobado y pendientes

- **Nodo 1:** MQ-6 y simulación con LEDs confirmados por el equipo. La válvula **arranca cerrada** (estado seguro) y **no reabre sola**: la apertura es un **rearme manual** desde el panel web (botón que envía `/act/cutoff 0`). Inspecciones eléctricas parciales documentadas; diferencias entre jack/USB y conmutación completa pendientes de medición. Validación del botón en placa pendiente.
- **Nodo 2:** el equipo reportó lectura de sensores, alarma en N3 y arranque del ventilador el 03/12. El extractor usa **`salida = local OR remota`** (central y lógica local combinadas, sin parpadeo), con pruebas unitarias en `tests/`. Falta compilar, grabar y repetir el ensayo con registro independiente.
- **Nodo 3:** alarma local ante desconexión y recuperación observadas el 30/11; alarma desde la central reportada el 03/12. Persiste una falla intermitente por diagnosticar eléctricamente. No hay calibración a ppm demostrada.
- **BeaglePlay:** malla Thread, demonio, panel y servicios de configuración/reset montados; acceso al panel USB y comunicación con nodos reportados (02–03/12). La captura de integración muestra rol `router`, distinto de `leader` observado antes; ambos son roles operativos. **Pendientes:** validar esta corrección en hardware, instrumentación de recursos y verificación cruzada. Código en [`beagleplay/central/`](beagleplay/central/).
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
