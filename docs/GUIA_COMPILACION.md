# Guía reproducible — desarrollo y monitor en GNU/Linux

> **Prerequisito de la revisión r2 (04/12):** preparar las cabeceras privadas de
> Thread antes de compilar. Seguir [INTEGRACION_RAMA_THREAD.md](INTEGRACION_RAMA_THREAD.md)
> para obtener el dataset local de la BeaglePlay sin publicarlo y activar CLI.


**Sistema de desarrollo recomendado:** Ubuntu GNU/Linux. **Sistema embebido central:** BeaglePlay con Debian/Linux. **Microcontroladores:** ESP32-C6 con ESP-IDF y OpenThread. La documentación de este proyecto se orienta a Linux; el detalle de la sesión histórica de adquisición serial se conserva en `docs/evidencias/NODO3_PRUEBA_SERIAL_2026-11-30.md` sin presentar ese ensayo como realizado en Linux.

> **Estado de verificación:** las instrucciones son un procedimiento reproducible; no implican que la compilación, el flasheo o la integración BeaglePlay se hayan realizado en la misma sesión del registro anterior. Verificar siempre el commit y la versión ejecutados.

## 1. Preparar Ubuntu y ESP-IDF

Comprobar `git`, Python, compilador, CMake y Ninja. Para instalar dependencias habituales:

```bash
sudo apt update
sudo apt install -y git wget flex bison gperf python3 python3-pip python3-venv \
  cmake ninja-build ccache libffi-dev libssl-dev dfu-util libusb-1.0-0
```

Usar la versión de ESP-IDF que el equipo fije y documente. El repositorio previo menciona **ESP-IDF 5.4**; verificar su compatibilidad con los componentes declarados antes de compilar:

```bash
mkdir -p "$HOME/esp"
git clone -b release/v5.4 --recursive https://github.com/espressif/esp-idf.git "$HOME/esp/esp-idf"
cd "$HOME/esp/esp-idf"
./install.sh esp32c6
. "$HOME/esp/esp-idf/export.sh"
idf.py --version
```

En cada terminal nueva ejecutar `. "$HOME/esp/esp-idf/export.sh"`.

## 2. Sincronizar el repositorio

```bash
git clone https://github.com/dahenaor-source/Seguridad_Combustion_Industrial.git
cd Seguridad_Combustion_Industrial
git status --short
git pull --ff-only origin main
git log -1 --oneline
```

Si el repositorio ya existe, no volver a clonarlo: entrar a su directorio y ejecutar `git pull --ff-only` tras comprobar que el árbol de trabajo esté limpio.

## 3. Compilar y grabar los nodos

Verificar primero en banco alimentación, masas comunes, divisores ADC, tensión máxima en GPIO y corriente del buzzer/LED. No conectar o retirar sensores con alimentación activa. No usar la maqueta con gas real.

```bash
. "$HOME/esp/esp-idf/export.sh"
cd firmware/nodo3_pasillo   # cambiar por nodo1_tren_gas o nodo2_horno
idf.py set-target esp32c6
idf.py build
idf.py size
ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null
idf.py -p /dev/ttyUSB0 flash monitor  # puerto ilustrativo; confirmar en cada equipo
```

Para identificar el dispositivo de conexión USB-serie en Linux:

```bash
sudo dmesg | tail -n 35
ls -l /dev/serial/by-id/ 2>/dev/null
```

**Puerto variable:** una interfaz CH343 suele aparecer como `/dev/ttyUSB*`; otros ESP32-C6 por USB nativo pueden aparecer como `/dev/ttyACM*`. No asumir `/dev/ttyUSB0` sin verificar. Cerrar cualquier monitor que tenga abierto el puerto antes de flashear. Para salir de `idf.py monitor`, usar `Ctrl+]`.

## 4. Solo observar firmware ya grabado

Si el firmware ya está cargado, no hace falta ejecutar `flash` para visualizar los registros:

```bash
. "$HOME/esp/esp-idf/export.sh"
cd firmware/nodo3_pasillo
idf.py -p /dev/ttyUSB0 monitor  # ajustar al puerto identificado
```

Alternativa ligera cuando se requiere únicamente monitorizar:

```bash
python3 -m venv "$HOME/.venvs/tunnelsafe-monitor"
"$HOME/.venvs/tunnelsafe-monitor/bin/python" -m pip install pyserial
"$HOME/.venvs/tunnelsafe-monitor/bin/python" -m serial.tools.miniterm /dev/ttyUSB0 115200
```

Para problemas de permisos del puerto, verificar grupos y reglas udev. No cambiar permisos globales indiscriminadamente; si corresponde, agregar el usuario a `dialout` y volver a iniciar sesión.

La consola debe registrar el banner del nodo y, según el firmware, `CO=`, `baliza=`, `falla=` y anuncios OpenThread. **Los anuncios de radio no prueban enrutamiento entre nodos ni enlace CoAP desde la central.** Las lecturas `CO` son índices normalizados, no ppm calibrados.

## 5. Diagnóstico en BeaglePlay (pendiente de integrar)

```bash
uname -a
systemctl --failed
journalctl -b --no-pager | tail -n 100
ps -eo pid,comm,%cpu,rss --sort=-rss | head
cat /proc/meminfo | head
ip -s link
ss -uapn
```

Cuando el equipo integre OTBR y confirme los dispositivos reales, añadir los comandos probados de `ot-ctl`, `tcpdump`, `strace`, `perf` y Valgrind, con logs, fechas, consumo de CPU/RAM, tráfico RX/TX y autor de verificación.

## 6. Registro y control de versiones

Guardar fecha, equipo, commit (`git rev-parse --short HEAD`), versión de IDF, puerto real, log de compilación, monitor serial y evidencias físicas. **`git pull` descarga código; `idf.py build` compila; `flash` escribe firmware; `monitor` solo observa.** No registrar éxito de una acción que no se ejecutó.

| Problema | Comprobación |
|---|---|
| `idf.py: command not found` | Activar `export.sh`; verificar que ESP-IDF esté instalado |
| Puerto serial ausente | Revisar USB, `dmesg`, `/dev/serial/by-id` y permisos |
| `MQ-7 implausible (0 mV)` | Inspeccionar divisor, sensor y alimentación siempre con fuentes apagadas antes de intervenir |
| Alarmas erráticas | Comprobar entradas flotantes, histéresis, calefactor y compatibilidad eléctrica; no afirmar calibración a ppm |
| BeaglePlay aún sin servicio | Mantener PV-01/PV-02/PV-06/PV-09/PV-12 pendientes hasta aportar pruebas |
