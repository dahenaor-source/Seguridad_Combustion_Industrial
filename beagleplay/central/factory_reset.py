"""
Factory reset por boton fisico USR de la BeaglePlay (RF-02).

Vigila el boton USR_BUTTON (gpiochip0, linea 18, active-low). Si se mantiene
pulsado >= HOLD_SECS, ejecuta un factory reset COMPLETO:

    1. Borra el dataset Thread (ot-ctl factoryreset + /var/lib/openthread/).
    2. Borra la configuracion WiFi guardada por iwd (/var/lib/iwd/).
    3. Borra la configuracion propia de la central (config.json).
    4. Parpadea los 5 LEDs USR como señal visual.
    5. Reinicia los servicios ot-daemon y central-sci.

Tras el reset la BeaglePlay queda "en limpio" para reconfigurarse en el nuevo
sitio. (El portal de configuracion sin consola -bring-up, RF-01- es una fase
posterior; por ahora se reconfigura el WiFi por consola con iwctl.)

Se ejecuta como su propio servicio systemd (factory-reset.service), como root.

Compatible con python3-gpiod v1 y v2 (detecta la API disponible).
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import time

from leds import LedPanel

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)
log = logging.getLogger("factory-reset")

# --- Parametros ------------------------------------------------------------
HOLD_SECS = 5.0            # mantener pulsado este tiempo para disparar el reset
POLL_SECS = 0.1

OT_CTL = "/home/camilo/openthread/build/posix/src/posix/ot-ctl"
OT_STATE_DIR = "/var/lib/openthread"
IWD_DIR = "/var/lib/iwd"
CENTRAL_CONFIG = "/home/camilo/Seguridad_Combustion_Industrial/beagleplay/central/config.json"
# --------------------------------------------------------------------------


# El boton USR esta gestionado por el driver gpio-keys del kernel, que lo expone
# como dispositivo de entrada (/dev/input/event1) emitiendo el keycode 1 (KEY_ESC).
# Por eso NO se puede abrir con gpiod ("Device or resource busy"): se lee como
# evento de teclado. Se detecta la ruta del dispositivo por su nombre "gpio-keys".
INPUT_DEVICE_NAME = "gpio-keys"
# El boton emite keycode 0x100 (256 = BTN_MISC/BTN_0), confirmado leyendo los
# eventos crudos de /dev/input/event1 (type=1 code=0x0100 value=1 al pulsar).
# Se acepta cualquier keycode de EV_KEY para ser robustos a variaciones.
EV_KEY = 0x01               # tipo de evento: tecla
EV_SYN = 0x00               # evento de sincronizacion (se ignora)


def _find_event_device() -> str | None:
    """Busca /dev/input/eventN cuyo dispositivo se llame 'gpio-keys'."""
    import glob
    for path in sorted(glob.glob("/sys/class/input/event*")):
        name_file = f"{path}/device/name"
        try:
            with open(name_file) as f:
                if f.read().strip() == INPUT_DEVICE_NAME:
                    dev = "/dev/input/" + path.split("/")[-1]
                    log.info("Boton gpio-keys en %s", dev)
                    return dev
        except Exception:
            continue
    log.warning("No se encontro el dispositivo '%s'", INPUT_DEVICE_NAME)
    return None


class Button:
    """Lee el boton via /dev/input/eventN (gpio-keys). True = PRESIONADO.

    Lee eventos crudos de input con struct (biblioteca estandar, sin evdev).
    Formato de input_event en 64 bits: 2 timeval (q) + type(H) + code(H) + value(i)
    = 'qqHHi' -> 24 bytes. En algunos kernels de 64 bits el padding lo hace 'llHHi'
    de 24 bytes igualmente; se calcula el tamaño con struct.calcsize.
    """

    # '=' fuerza tamaño estandar SIN padding de alineacion. input_event de 64 bits:
    # tv_sec(q) tv_usec(q) type(H) code(H) value(i) = 24 bytes exactos.
    _FMT = "=qqHHi"

    def __init__(self):
        import struct
        self._struct = struct
        self._size = struct.calcsize(self._FMT)
        dev = _find_event_device()
        if dev is None:
            raise RuntimeError("dispositivo gpio-keys no encontrado")
        # O_NONBLOCK para poder sondear sin bloquear el bucle.
        self._fd = os.open(dev, os.O_RDONLY | os.O_NONBLOCK)
        self._pressed = False

    def poll(self) -> None:
        """Lee los eventos pendientes y actualiza el estado del boton."""
        while True:
            try:
                data = os.read(self._fd, self._size)
            except BlockingIOError:
                break
            except Exception:
                break
            if not data or len(data) < self._size:
                break
            _s, _us, etype, code, value = self._struct.unpack(self._FMT, data)
            # Solo eventos de tecla (EV_KEY); gpio-keys tiene un unico boton.
            if etype == EV_KEY:
                # value: 1=pulsado, 0=soltado, 2=autorepeat (se ignora)
                if value == 1:
                    self._pressed = True
                elif value == 0:
                    self._pressed = False

    def pressed(self) -> bool:
        self.poll()
        return self._pressed


def _run(cmd: list[str], timeout: float = 10.0) -> None:
    try:
        subprocess.run(cmd, timeout=timeout, check=False,
                       capture_output=True, text=True)
    except Exception as exc:  # pragma: no cover
        log.error("comando %s fallo: %s", cmd, exc)


def factory_reset() -> None:
    log.warning("=== FACTORY RESET DISPARADO (boton >= %.0fs) ===", HOLD_SECS)

    # Señal visual: parpadeo de los 5 LEDs. Se crea el panel solo aqui para no
    # competir con central-sci por los LEDs durante la operacion normal.
    try:
        leds = LedPanel()
        leds.blink_all(veces=8, intervalo=0.2)
    except Exception:
        leds = None

    # 1. Dataset Thread: factoryreset del stack + borrar almacenamiento.
    log.warning("Borrando dataset Thread...")
    _run(["sudo", OT_CTL, "factoryreset"])
    time.sleep(1)
    for name in os.listdir(OT_STATE_DIR) if os.path.isdir(OT_STATE_DIR) else []:
        p = os.path.join(OT_STATE_DIR, name)
        try:
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
        except Exception as exc:
            log.error("No se pudo borrar %s: %s", p, exc)

    # 2. WiFi guardado por iwd.
    log.warning("Borrando configuracion WiFi (iwd)...")
    if os.path.isdir(IWD_DIR):
        for name in os.listdir(IWD_DIR):
            if name.endswith((".psk", ".open", ".8021x")):
                try:
                    os.remove(os.path.join(IWD_DIR, name))
                except Exception as exc:
                    log.error("No se pudo borrar %s: %s", name, exc)

    # 3. Configuracion propia de la central.
    log.warning("Borrando configuracion de la central...")
    try:
        if os.path.exists(CENTRAL_CONFIG):
            os.remove(CENTRAL_CONFIG)
    except Exception as exc:
        log.error("No se pudo borrar config de la central: %s", exc)

    # 4. Reiniciar servicios -> central arranca en limpio.
    log.warning("Reiniciando servicios...")
    _run(["sudo", "systemctl", "restart", "ot-daemon.service"])
    _run(["sudo", "systemctl", "restart", "central-sci.service"])

    log.warning("=== FACTORY RESET COMPLETADO ===")
    # Dejar los LEDs apagados salvo los que vuelva a poner la central.
    if leds is not None:
        leds.all_off()


def main() -> None:
    try:
        button = Button()
    except Exception as exc:
        log.error("No se pudo abrir el boton USR (%s). Servicio inactivo.", exc)
        return

    log.info("Vigilando boton USR. Mantener %.0fs para factory reset.", HOLD_SECS)

    held_since: float | None = None
    while True:
        try:
            if button.pressed():
                if held_since is None:
                    held_since = time.monotonic()
                    log.info("Boton USR presionado; mantener %.0fs...", HOLD_SECS)
                elif time.monotonic() - held_since >= HOLD_SECS:
                    factory_reset()
                    held_since = None
                    # anti-rebote: esperar a soltar
                    while button.pressed():
                        time.sleep(POLL_SECS)
            else:
                if held_since is not None:
                    log.info("Boton USR soltado antes de %.0fs; cancelado.", HOLD_SECS)
                held_since = None
        except Exception as exc:  # nunca morir por un ciclo
            log.exception("Error leyendo boton: %s", exc)
        time.sleep(POLL_SECS)


if __name__ == "__main__":
    main()
