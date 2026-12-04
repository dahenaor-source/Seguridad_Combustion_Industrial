# Central SCI — Demonio Python + Panel web (BeaglePlay)

Implementación de la **unidad central** del sistema de Seguridad de Combustión
Industrial. Corre en la BeaglePlay (Debian 13), se apoya en el `ot-daemon` de
OpenThread (servicio `ot-daemon.service`) para hablar con la malla Thread, y:

- **Sondea** cada nodo por CoAP (`GET /env/air`, payload CBOR).
- Aplica la **lógica diferenciada** de seguridad y envía órdenes CoAP:
  - **Gas CH₄/GLP alto (Nodo 1)** → `PUT /act/cutoff` (cortar gas) + `PUT /act/alarm`. **No** extractor.
  - **CO alto / sobretemperatura (Nodo 2/3)** → `PUT /act/extractor` + `PUT /act/alarm`.
  - **Nodo caído / sonda en falla** → diagnóstico explícito; se conservan demandas activas hasta recuperación válida. Las protecciones locales siguen ejecutándose en cada ESP32.
- Refleja el estado en **5 LEDs** (parametrizables por GPIO).
- Expone un **panel web** (FastAPI) con el estado de la malla y los nodos.

> Lenguaje: **Python 3** (según decisión del equipo). Los índices de gas/CO son
> 0–100, no ppm. Prototipo académico.

## Corrección de integración y diagnóstico — 03/12/2026

Revisión del panel: **`diagnostico-nodos-r2-thread`**. Ver el
[diagnóstico completo y plan de banco](../../docs/DIAGNOSTICO_NODOS_Y_PANEL.md).

- La comunicación, la falla de sonda y la salida lógica se muestran por separado.
  `RESPONDE` no garantiza una lectura válida; `x=1` no confirma giro del motor.
- Las órdenes remotas tienen encendido y apagado con histéresis. En N2 se combinan
  con la protección local: **local OR remota**. Requiere grabar el firmware corregido
  de N2; actualizar únicamente Python no resuelve el arbitraje anterior.
- Los umbrales web pertenecen a la **central**. No reescriben los umbrales del ESP32.
  Apagados nuevos: `co_extraccion_apagado` y `co_alarma_apagado`.
- Un archivo antiguo con ON=6 y sin apagado conserva ON=6 y aplica OFF=4 provisional,
  con aviso visible hasta guardar. Es una migración, **no una calibración de CO**.
  Un apagado explícito mayor o igual al encendido se rechaza.
- Una lectura inválida no cancela una demanda activa. Una orden remota heredada y
  de origen desconocido no se cancela hasta obtener telemetría sana de los tres nodos.
- Nodo 1 conserva el corte; **la central no reabre automáticamente**. La reapertura es un
  **rearme manual del operador**: el botón «Rearmar / Abrir válvula del Nodo 1» del panel web
  (`POST /api/valvula/rearmar`) hace que la central envíe `/act/cutoff 0` una sola vez. El nodo
  rechaza el rearme (4.03) si aún hay peligro vigente.
- La válvula cerrada **por una causa** (gas en corte o falla de sonda del Nodo 1) avisa al
  pasillo (Nodo 3) para evacuación; el estado cerrado inicial, sin causa, no dispara esa alarma.
- Fecha y hora completas en `America/Bogota` (configurable con `SCI_TIMEZONE`);
  el timeout utiliza reloj monotónico. La revisión y zona también salen en `/api/estado`.
- El panel muestra errores del bucle CoAP y órdenes sin confirmar. Un ACK acredita
  aceptación por firmware, no actuación física.

**Límite del prototipo:** la política local de N2 puede activar extracción mientras
otro nodo informa gas combustible. No existe un enclavamiento global validado para
esa combinación; el panel la advierte. La maqueta no debe accionar combustible real.

## Archivos

| Archivo | Función |
|---------|---------|
| `central.py` | Demonio: descubrimiento de nodos, sondeo CoAP, lógica diferenciada, LEDs |
| `web.py` | Panel web FastAPI + portal de configuración (bring-up); arranca el demonio |
| `config.py` | Lee/escribe `config.json` (WiFi, zonas, umbrales); aplica WiFi con iwctl |
| `thread_mesh.py` | Interfaz con la malla vía `ot-ctl` (estado, descubrimiento IPv6, energy scan) |
| `leds.py` | Control de los 5 LEDs USR0–USR4 integrados de la BeaglePlay (por sysfs) |
| `factory_reset.py` | Vigila el botón USR; pulsación ≥5 s → factory reset (RF-02) |
| `central-sci.service` | Unidad systemd del demonio + panel web |
| `factory-reset.service` | Unidad systemd del vigilante del botón USR |

## Bring-up: configuración desde la web (RF-01)

Si no existe `config.json` (primer arranque o tras un factory reset), la central
está **sin configurar** y la raíz del panel (`/`) muestra un **formulario de
configuración** en vez del tablero. Desde la web se define:

- **Red WiFi** (SSID + contraseña) — para reconfigurar al cambiar de sitio.
- **Nombres de zona** de cada nodo.
- **Umbrales** de cada nodo (editables; el demonio los lee en cada ciclo sin reiniciar).

Al guardar, se escribe `config.json`, se marca como configurada y se intenta
conectar al WiFi indicado con `iwctl`. Para reconfigurar aunque ya esté lista:
enlace **«Reconfigurar»** del panel, o `GET /config`.

El `config.json` lo **borra el factory reset**, devolviendo la central al bring-up.

### Malla Thread automática (dataset fijo, sin CLI)

La central lee el dataset privado de `secrets.json`, excluido de Git. Los tres
nodos usan el mismo dataset mediante `firmware/*/main/secret_dataset.h`, también
excluido. Se valida su estructura antes de configurar la radio; si falta o es
inválido, no se detiene ni se reconfigura una malla existente y el panel conserva
el aviso `error_configuracion_malla`. La revisión r2 recupera este mecanismo de
la rama que realmente usaba la BeaglePlay.

El factory reset borra la configuración de usuario y el dataset activo, pero
conserva `secrets.json`; en el arranque se puede reconstruir la misma malla. Una
copia de `secrets.json.example` sin el dataset local no permite hacerlo.

Ver [integración de la rama Thread](../../docs/INTEGRACION_RAMA_THREAD.md) para
transferir el secreto directamente entre los equipos, generar las cabeceras y
reconstruir sin publicar credenciales.

### Alcance del bring-up: portal web (sin SoftAP)

El bring-up se realiza a través del **portal web**, con la BeaglePlay conectada a una
red conocida (se accede al portal desde un equipo de la misma red). **No se implementa
un SoftAP** (que la BeaglePlay levante su propia red WiFi para configurarla sin red
previa): se evaluó con `iwd` y, aunque el chip soporta modo AP, requería reconfigurar
la red del sistema (iwd modo AP + DHCP + conmutación `wlan0` STA↔AP) con riesgo de dejar
la placa sin red. Se descartó por decisión del equipo —**no es un requisito del curso**—
para no comprometer la estabilidad ya lograda. Queda como posible mejora futura.

## Dependencias (ya instaladas en la BeaglePlay)

```bash
# Para root (el servicio corre como root):
sudo pip3 install --break-system-packages aiocoap cbor2 python-multipart
# fastapi, uvicorn y gpiod ya estaban en la imagen.
# python-multipart es necesario para procesar el formulario de configuracion.
```

## Los 5 LEDs de estado (USR integrados)

Se usan los **5 LEDs USR0–USR4 que la BeaglePlay trae en placa** (no hace falta
cablear LEDs externos). Se controlan por sysfs (`/sys/class/leds/beaglebone:green:usrN/`).

| LED lógico | LED físico | Significado |
|-----------|-----------|-------------|
| `SISTEMA` | usr0 | demonio activo y malla Thread arriba |
| `NODO1_GAS` | usr1 | gas combustible sobre umbral (Nodo 1) |
| `NODO2_CO` | usr2 | CO sobre umbral / extractor encendido (Nodo 2) |
| `ALARMA` | usr3 | alarma de evacuación activa (Nodo 3) |
| `FALLO` | usr4 | nodo caído o sonda en falla |

Si sysfs no es accesible, el panel sigue en **modo simulado** (solo log). El
mapeo está en `leds.py` → `LED_SYSFS`.

## Factory reset por botón USR (RF-02)

El servicio `factory-reset.service` vigila el **botón USR** de la placa
(`gpiochip0` línea 18, `USR_BUTTON`). Al mantenerlo pulsado **≥5 segundos**:

1. Borra el **dataset Thread** (`ot-ctl factoryreset` + `/var/lib/openthread/`).
2. Borra la **configuración WiFi** guardada por `iwd` (`/var/lib/iwd/`).
3. Borra la **configuración de la central** (`config.json`).
4. **Parpadea los 5 LEDs** como señal visual.
5. Reinicia `ot-daemon` y `central-sci` → la central arranca "en limpio".

Tras el reset, la BeaglePlay queda sin configurar. La **malla Thread se recrea sola** al
reiniciar `central-sci` (dataset fijo, ver sección anterior) y el **WiFi se reconfigura por el
portal web** (bring-up, §3): el usuario no necesita la consola para ninguna de las dos.

## Energy Scan de canal (implementado, no usado para selección automática)

`thread_mesh.energy_scan()` ejecuta `ot-ctl scan energy`, que mide la energía de RF por canal
(herramienta nativa de OpenThread, pensada para elegir el canal menos congestionado).

**Estado:** la función está **implementada** pero **no se usa para seleccionar el canal
automáticamente**. El sistema opera con **canal 25 fijo** en el dataset (central y nodos), por
decisión de alcance: el canal dinámico real exigiría que los nodos hicieran *joining* a la red
(descubrir el canal) en vez de llevar el dataset fijo, lo que es bastante más complejo y no se
abordó **por tiempo**. El Energy Scan queda disponible como **herramienta de diagnóstico** del
espectro; su integración en la selección automática de canal es una mejora futura.

Instalación del servicio del botón:

```bash
cd ~/Seguridad_Combustion_Industrial/beagleplay/central
sudo cp factory-reset.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now factory-reset.service
sudo systemctl status factory-reset.service --no-pager
```

> **Cuidado:** probar el factory reset borra la red WiFi y cortará tu sesión SSH.
> Hazlo cuando puedas reconfigurar por consola serie (CP2102) o en el sitio final.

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
del `ot-daemon.service`. El firmware de los nodos incorpora ese mismo dataset privado local,
de modo que al encenderlos se unen automáticamente a la malla de la central.

> **Actualización del 03/12:** el equipo accedió por USB-C a
> `http://192.168.7.2:8080/` y reportó nodos comunicando. La captura y las pruebas
> parciales revelaron problemas de arbitraje, diagnóstico y alimentación. La
> corrección debe compilarse, desplegarse y repetirse físicamente antes de aprobar
> la integración en la matriz. La conectividad observada no valida por sí sola
> todos los mecanismos de seguridad.
