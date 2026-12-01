# Guía reproducible — compilación, flasheo y monitor (Windows y Ubuntu)

**Estado:** los tres proyectos ESP-IDF están en `firmware/` y se conservan **sin modificar** en esta entrega documental. La sesión demostrada en Windows fue **monitor de firmware ya grabado**, no compilación/flasheo exitoso en ese PC. Versión usada según registros antiguos de equipo: ESP-IDF 5.4 (confirmar en máquina donde se programe).

## 1. Windows — leer firmware existente SIN flashear

Con placa eléctricamente aislada de circuitos externos no verificados, puerto serial identificado y fuente de 12 V desconectada:

```powershell
# El equipo observó que CH343 aparecía como COM9:
Get-PnpDevice -PresentOnly | Where-Object {$_.FriendlyName -match 'COM\d+'} |
  Select-Object FriendlyName,Status
py --version        # registro: Python 3.11.0
py -m pip install pyserial
py -m serial.tools.miniterm COM9 115200
```

**Salir:** `Ctrl + ]`. El puerto puede cambiar entre computadores. Si el monitor permanece ocupado, cerrar otras consolas o IDE que usen el COM. Observar mensajes `nodo3_pasillo`, `CO=`, `baliza=`, `falla=`; no confundir anuncios OpenThread con telemetría central validada.

## 2. Windows — compilar/flashear con ESP-IDF instalado

Instalar herramientas oficiales Espressif (EIM o instalación oficial ESP-IDF 5.4 compatible con ESP32-C6). Abrir **ESP-IDF PowerShell** / **ESP-IDF Command Prompt**, no una terminal ordinaria sin entorno:

```powershell
idf.py --version
cd C:\Users\danie\Seguridad_Combustion_Industrial\firmware\nodo3_pasillo
idf.py set-target esp32c6
idf.py build
idf.py -p COM9 flash monitor
```

**No ejecutar flash** con alimentación o cargas inseguras; verificar niveles y hardware primero. En esta conversación `idf.py` arrojó «no se reconoce», así que estos comandos son pasos **pendientes**, no hechos demostrados en Windows.

## 3. Ubuntu — procedimiento de desarrollo existente

```bash
# Activar ESP-IDF instalado
. "$HOME/esp/esp-idf/export.sh"
cd Seguridad_Combustion_Industrial/firmware/nodo3_pasillo
idf.py set-target esp32c6
idf.py build
ls /dev/ttyACM* /dev/ttyUSB* 2>/dev/null
idf.py -p /dev/ttyACM0 flash monitor    # adaptar puerto real
```

Para Nodo 1 o Nodo 2 cambiar únicamente la carpeta. La instalación de dependencias y el RCP/BeaglePlay deben seguir la configuración de los compañeros y de la versión ESP-IDF elegida.

## 4. Control de versiones y evidencias

```powershell
cd C:\Users\danie\Seguridad_Combustion_Industrial
git status --short
git pull --ff-only origin main
git log -1 --oneline
```

Antes de la demo, anotar SHA real de firmware usado y adjuntar log del monitor/compilación. **Pull** solo descarga código; **build** compila; **flash** graba placa; **monitor** muestra serial.

## 5. Calidad del software y diagnóstico recomendado

- ESP-IDF / firmware C: build reproducible, warnings, pruebas unitarias Unity cuando existan, `idf.py size` para tamaño/uso de memoria flash, registro de heap si se requiere.
- Linux BeaglePlay: `systemctl`, `journalctl`, `ps`, `top`, `cat /proc/<pid>/status`, `cat /proc/meminfo`, `ip -s link`, `ss -uapn`, `strace`, `perf`, Valgrind sobre demonio C++17 si viable.
- Malla: `ot-ctl state`, `ot-ctl router table`, `ot-ctl neighbor table`, `tcpdump`, Wireshark, consulta CoAP desde SBC, medir retardo/perdida, no solo mensajes publicitarios.
- Informe de herramientas y costos: preferir APIs nativas C/C++ compiladas y herramientas ligeras en ejecución normal. Activar Valgrind/perf en sesiones de ensayo, no como dependencia permanente.

## 6. Problemas documentados

| Problema | Interpretación |
|---|---|
| `idf.py` no reconocido en PowerShell | IDF no instalado o entorno no activado; NO indica error de repositorio |
| Puerto COM9 visible CH343 | Windows identifica interfaz USB serial, no certifica firmware ni sensores |
| Sensor desconectado `falla=1` | Lógica local de plausibilidad activada, probar con maniobra eléctrica segura |
| `CO=6.8%` en consola | Índice de la aplicación, NO porcentaje real de CO |
| Falta BeaglePlay | No marcar PV-01/02/06/09/12 como aprobadas |
