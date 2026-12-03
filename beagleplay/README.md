# BeaglePlay — Unidad central Linux embebido

**Estado: implementación, integración y pruebas a incorporar por los responsables.**
La central prevista utiliza Debian/Linux, comunicación con ESP32-C6 mediante OTBR/Thread y CoAP/CBOR, interfaz web para operadores no expertos, bring-up, factory reset, cinco indicadores e instrumentación de recursos. La documentación no equivale a código ni a pruebas ejecutadas.

- [Arquitectura del sistema](../docs/ARQUITECTURA.md)
- [Requerimientos](../docs/REQUERIMIENTOS.md)
- [Matriz de pruebas y verificadores](../docs/MATRIZ_DE_VERIFICACION.md)
- [Manual de bring-up y factory reset](../docs/MANUAL_USUARIO.md)
- [Roles y aportes](../docs/ROLES_Y_APORTES.md)
- [Volver al índice general](../README.md)

## Integración y evidencia por adjuntar

> **Avance 02/12/2026:** la central ya tiene infraestructura Thread operativa
> (OpenThread compilado, RCP ESP32-C6 por USB, `ot-daemon` como servicio systemd
> con dataset persistente, malla en canal 25) y una primera implementación del
> **demonio + panel web en Python** en [`central/`](central/README.md) (lógica
> diferenciada, 5 LEDs parametrizables, FastAPI). **Pendiente:** prueba
> end-to-end con los 3 nodos respondiendo CoAP y verificación cruzada.

**Estado 30/11/2026: PENDIENTE.** Este archivo facilita añadir el trabajo de los compañeros **sin declarar una implementación inexistente**.

## 1. Versión y dependencias

| Campo | Valor |
|---|---|
| Responsable que implementa | David Henao / Juan Camilo Giraldo |
| Responsable que verifica (distinto) | [pendiente — verificación cruzada] |
| Código de la central | `beagleplay/central/` (Python 3) |
| Debian/kernel | Debian 13 (trixie), kernel arm64 k3 |
| RCP y OpenThread | ESP32-C6 con `ot_rcp` (ESP-IDF); OpenThread POSIX compilado en la placa |
| UART/puerto del RCP | USB → `/dev/ttyACM0` (`spinel+hdlc+uart`, 460800) |
| Dirección/puerto del panel web | `http://<IP_BeaglePlay>:8080/` |
| Servicios systemd | `ot-daemon`, `central-sci`, `factory-reset` (todos active/enabled) |
| Fecha/hora de prueba | 02–03/12/2026 (puesta en marcha; verificación cruzada pendiente) |

## 2. Casos obligatorios para la rúbrica

| PV | Acción de prueba | Evidencia mínima | Resultado |
|---|---|---|---|
| PV-01 | Arranque desde configuración vacía y asistente Wi-Fi | foto, tiempo, log de servicio y un nodo reportando | **OBS-P** — portal web de bring-up operativo (WiFi + zonas + umbrales → `config.json`). SoftAP fuera de alcance (decisión del equipo, no requerido): bring-up vía portal en red conocida |
| PV-02 | Pulsación USR ≥5s y retorno al bring-up | video, GPIO log, archivos regenerados | **OBS-P parcial** — `factory-reset.service` detecta el botón USR; borrado de WiFi+dataset+config implementado; falta probar ciclo completo con consola serie |
| PV-06 | Thread/OTBR en canal declarado y rutas con 3 nodos | `ot-ctl state/neighbor/router`, traza de caída de router | **OBS-P parcial** — BeaglePlay `leader` en canal 25 con RCP y dataset persistente; falta unir los 3 nodos |
| PV-08 | Cinco LEDs y web sincronizados | pantalla/panel y foto de LEDs, usuario no experto | **OBS-P parcial** — panel web + 5 LEDs USR0–USR4 operativos; falta carcasa y contraste con nodos reales |
| PV-09 | Memoria, CPU, red, UART y puertos | 30min `ps`, `/proc`, `ss`, `ip -s`; Valgrind/strace/perf si viable | PEND |
| PV-10 | Rechazo de comando no autenticado | prueba de paquete malformado/fuera de clave y bitácora | PEND |
| PV-12 | Orden CoAP desde SBC a N1/N2/N3 | screenshot/log CoAP y video de actuación resultante | PEND — infraestructura lista (demonio CoAP + lógica); falta conectar los nodos |
| PV-14 | Carcasa y chasis | fotografías fijaciones/conectores | PEND |

## 3. Instrumentación recomendada

```bash
uname -a
ps -eo pid,comm,%cpu,rss --sort=-rss | head
cat /proc/meminfo | head
ip -s link
ss -uapn
systemctl --type=service --state=running
# Para el demonio real, cuando se conozca su nombre:
# systemctl status <servicio>
# journalctl -u <servicio> --since '...'
# valgrind --leak-check=full ./<demonio_de_prueba>
# strace -f -o trace.log ./<demonio_de_prueba>
```

**No inventar resultados**, no imprimir PSK ni credenciales de red y no activar motores reales en presencia de combustible. Ajustar comandos de OTBR según hardware/versión de BeaglePlay y evitar ejecutar herramientas pesadas en producción.
