# Central SCI — Demonio Python + Panel web (BeaglePlay)

Implementación de la **unidad central** del sistema de Seguridad de Combustión
Industrial. Corre en la BeaglePlay (Debian 13), se apoya en el `ot-daemon` de
OpenThread (servicio `ot-daemon.service`) para hablar con la malla Thread, y:

- **Sondea** cada nodo por CoAP (`GET /env/air`, payload CBOR).
- Aplica la **lógica diferenciada** de seguridad y envía órdenes CoAP:
  - **Gas CH₄/GLP alto (Nodo 1)** → `PUT /act/cutoff` (cortar gas) + `PUT /act/alarm`. **No** extractor.
  - **CO alto / sobretemperatura (Nodo 2/3)** → `PUT /act/extractor` + `PUT /act/alarm`.
  - **Nodo caído / sonda en falla** → estado seguro.
- Refleja el estado en **5 LEDs** (parametrizables por GPIO).
- Expone un **panel web** (FastAPI) con el estado de la malla y los nodos.

> Lenguaje: **Python 3** (según decisión del equipo). Los índices de gas/CO son
> 0–100, no ppm. Prototipo académico.

## Archivos

| Archivo | Función |
|---------|---------|
| `central.py` | Demonio: descubrimiento de nodos, sondeo CoAP, lógica diferenciada, LEDs |
| `web.py` | Panel web FastAPI; arranca el demonio como tarea de fondo (un solo proceso) |
| `thread_mesh.py` | Interfaz con la malla vía `ot-ctl` (estado, descubrimiento IPv6, energy scan) |
| `leds.py` | Control de los 5 LEDs por `libgpiod` (degrada a simulado sin GPIO) |
| `central-sci.service` | Unidad systemd del servicio |

## Dependencias (ya instaladas en la BeaglePlay)

```bash
pip3 install --break-system-packages aiocoap cbor2
# fastapi, uvicorn y gpiod ya estaban en la imagen.
```

## Parametrización de los 5 LEDs

Edita `leds.py` → `LED_PINS` con los **GPIO físicos reales** donde conectes cada
LED. Para ver las líneas disponibles en la BeaglePlay:

```bash
gpiodetect
gpioinfo
```

Mapa lógico de los LEDs:

| LED | Color sugerido | Significado |
|-----|----------------|-------------|
| `SISTEMA` | verde | demonio activo y malla Thread arriba |
| `NODO1_GAS` | ámbar | gas combustible sobre umbral (Nodo 1) |
| `NODO2_CO` | ámbar | CO sobre umbral / extractor encendido (Nodo 2) |
| `ALARMA` | rojo | alarma de evacuación activa (Nodo 3) |
| `FALLO` | rojo | nodo caído o sonda en falla |

Si `libgpiod` no puede reservar un pin, el panel sigue funcionando con los LEDs
en **modo simulado** (solo log), útil para pruebas sin LEDs físicos.

## Instalación como servicio

Requiere el repo clonado en la BeaglePlay (ajusta `WorkingDirectory` en el
`.service` si usas otra ruta):

```bash
# 1. Prueba manual primero (ver que arranca sin errores):
cd ~/Seguridad_Combustion_Industrial/beagleplay/central
sudo python3 -m uvicorn web:app --host 0.0.0.0 --port 8080

# 2. Abre el panel desde un navegador en la misma red:
#    http://<IP_de_la_BeaglePlay>:8080/

# 3. Instalar como servicio permanente:
sudo cp central-sci.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now central-sci.service
sudo systemctl status central-sci.service --no-pager
```

El servicio depende de `ot-daemon.service` (lo arranca si no está activo).

## Verificación

- `http://<IP>:8080/` → panel con estado de malla, nodos y LEDs (auto-refresco 3 s).
- `http://<IP>:8080/api/estado` → estado en JSON.
- Sin nodos en la malla, el panel muestra "Sin nodos todavía" y el LED `SISTEMA`
  encendido (la central opera en vacío hasta que los nodos se unan).

## Dependencia del dataset Thread

La central y los 3 nodos comparten el mismo *active operational dataset*
(canal 25, PAN ID `0x1234`, red `SCI-Combustion`, network key común). La
BeaglePlay lo persiste en `/var/lib/openthread/` y lo restaura en cada arranque
del `ot-daemon.service`. El firmware de los nodos lleva ese mismo dataset fijo,
de modo que al encenderlos se unen automáticamente a la malla de la central.

> **Nota de estado:** el demonio y el panel están implementados pero la prueba
> end-to-end con los 3 nodos respondiendo CoAP real está **pendiente** (los nodos
> no estaban conectados al momento de escribir esto). Verificación cruzada según
> la matriz del proyecto.
