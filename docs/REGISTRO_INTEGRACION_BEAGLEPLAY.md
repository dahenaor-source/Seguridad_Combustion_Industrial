# Hoja de integración de BeaglePlay — a completar por responsables I1/I2

**Estado 30/11/2026: PENDIENTE.** Este archivo facilita añadir el trabajo de los compañeros **sin declarar una implementación inexistente**.

## 1. Versión y dependencias

| Campo | Valor |
|---|---|
| Responsable que implementa | [Nombre] |
| Responsable que verifica (distinto) | [Nombre] |
| Commit de BeaglePlay (SHA) | [PEND] |
| Debian/kernel, arquitectura y toolchain | [PEND] |
| RCP usado, versión de OpenThread, UART y puerto | [PEND] |
| Dirección/puerto del panel web (sin credenciales privadas) | [PEND] |
| Fecha/hora de prueba | [PEND] |

## 2. Casos obligatorios para la rúbrica

| PV | Acción de prueba | Evidencia mínima | Resultado |
|---|---|---|---|
| PV-01 | Arranque desde configuración vacía y asistente Wi-Fi | foto, tiempo, log de servicio y un nodo reportando | PEND |
| PV-02 | Pulsación USR ≥5s y retorno al bring-up | video, GPIO log, archivos regenerados | PEND |
| PV-06 | Thread/OTBR en canal declarado y rutas con 3 nodos | `ot-ctl state/neighbor/router`, traza de caída de router | PEND |
| PV-08 | Cinco LEDs y web sincronizados | pantalla/panel y foto de LEDs, usuario no experto | PEND |
| PV-09 | Memoria, CPU, red, UART y puertos | 30min `ps`, `/proc`, `ss`, `ip -s`; Valgrind/strace/perf si viable | PEND |
| PV-10 | Rechazo de comando no autenticado | prueba de paquete malformado/fuera de clave y bitácora | PEND |
| PV-12 | Orden CoAP desde SBC a N1/N2/N3 | screenshot/log CoAP y video de actuación resultante | PEND |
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
