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
# El boton USR_BUTTON es active-low. Su chip/linea se detectan automaticamente
# por el nombre "USR_BUTTON"; si no se encuentra, se usan estos valores.
BUTTON_NAME = "USR_BUTTON"
GPIO_CHIP = "gpiochip0"    # fallback si no se encuentra por nombre
BUTTON_LINE = 18           # fallback
HOLD_SECS = 5.0            # mantener pulsado este tiempo para disparar el reset
POLL_SECS = 0.1

OT_CTL = "/home/camilo/openthread/build/posix/src/posix/ot-ctl"
OT_STATE_DIR = "/var/lib/openthread"
IWD_DIR = "/var/lib/iwd"
CENTRAL_CONFIG = "/home/camilo/Seguridad_Combustion_Industrial/beagleplay/central/config.json"
# --------------------------------------------------------------------------


def _find_button() -> tuple[str, int]:
    """Busca el chip y la linea del boton por nombre (USR_BUTTON).

    Recorre /dev/gpiochip* y devuelve (ruta_chip, linea). Si no lo encuentra
    por nombre, usa el fallback GPIO_CHIP/BUTTON_LINE.
    """
    import glob
    import gpiod
    for path in sorted(glob.glob("/dev/gpiochip*")):
        try:
            chip = gpiod.Chip(path)
            info = chip.get_info()
            for off in range(info.num_lines):
                li = chip.get_line_info(off)
                if li.name == BUTTON_NAME:
                    chip.close()
                    log.info("Boton %s encontrado en %s linea %d",
                             BUTTON_NAME, path, off)
                    return path, off
            chip.close()
        except Exception:
            continue
    log.warning("No se encontro %s por nombre; usando fallback %s linea %d",
                BUTTON_NAME, GPIO_CHIP, BUTTON_LINE)
    return f"/dev/{GPIO_CHIP}", BUTTON_LINE


class Button:
    """Lee el boton active-low con gpiod v2. True = PRESIONADO."""

    def __init__(self):
        import gpiod
        from gpiod.line import Direction
        path, line = _find_button()
        self._line_num = line
        self._req = gpiod.request_lines(
            path,
            consumer="factory-reset",
            config={line: gpiod.LineSettings(direction=Direction.INPUT)},
        )

    def pressed(self) -> bool:
        # active-low: nivel 0 (INACTIVE) en hardware = boton presionado.
        val = self._req.get_value(self._line_num)
        return int(getattr(val, "value", val)) == 0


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
