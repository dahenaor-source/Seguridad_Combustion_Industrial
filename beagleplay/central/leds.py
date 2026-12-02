"""
Control de los 5 LEDs de estado de la central (BeaglePlay) por libgpiod.

Los 5 LEDs reflejan el estado global del sistema de seguridad de combustion:

    LED 0  SISTEMA    verde    el demonio corre y la malla Thread esta arriba
    LED 1  NODO1_GAS  ambar    hay gas combustible por encima del umbral de alerta
    LED 2  NODO2_CO   ambar    hay CO por encima del umbral / extractor encendido
    LED 3  ALARMA     rojo     alarma de evacuacion activa (Nodo 3)
    LED 4  FALLO      rojo     algun nodo no responde o tiene una sonda en falla

Los pines son PARAMETRIZABLES: se definen en LED_PINS (chip + linea). Ajusta
los numeros de linea a los GPIO fisicos que vayas a cablear en la BeaglePlay.
Para averiguar chip/linea disponibles:  `gpioinfo`  y  `gpiodetect`.

Si libgpiod no esta disponible o un pin no existe, el modulo degrada a modo
"simulado" (solo registra en consola) para no tumbar el demonio durante pruebas
sin LEDs fisicos conectados.
"""

from __future__ import annotations

import logging

log = logging.getLogger("central.leds")

# --- PARAMETRIZACION DE PINES ---------------------------------------------
# Cada LED se define como (nombre_chip_gpio, numero_de_linea).
# Por defecto se asume el chip "gpiochip0"; ajusta el numero de linea de cada
# LED al GPIO fisico donde lo conectes. Usa `gpioinfo` en la BeaglePlay para
# ver las lineas libres y sus nombres.
#
# IMPORTANTE: estos valores son un punto de partida; CAMBIALOS por los pines
# reales antes de la demo con LEDs fisicos.
LED_CHIP = "gpiochip0"
LED_PINS = {
    "SISTEMA":   10,   # verde  - sistema/malla OK
    "NODO1_GAS": 11,   # ambar  - gas combustible alto (Nodo 1)
    "NODO2_CO":  12,   # ambar  - CO alto / extractor (Nodo 2)
    "ALARMA":    13,   # rojo   - alarma de evacuacion (Nodo 3)
    "FALLO":     14,   # rojo   - nodo caido o sonda en falla
}
# --------------------------------------------------------------------------


class LedPanel:
    """Maneja los 5 LEDs. Degrada a simulacion si no hay GPIO disponible."""

    def __init__(self, chip: str = LED_CHIP, pins: dict | None = None):
        self._pins = pins if pins is not None else dict(LED_PINS)
        self._lines: dict[str, object] = {}
        self._state: dict[str, bool] = {name: False for name in self._pins}
        self._simulated = False
        self._chip_name = chip
        self._init_gpio()

    def _init_gpio(self) -> None:
        try:
            import gpiod
        except Exception as exc:  # pragma: no cover
            log.warning("gpiod no disponible (%s); LEDs en modo simulado", exc)
            self._simulated = True
            return

        try:
            # libgpiod v1.x: gpiod.Chip(name) + line.request(...)
            self._gpiod = gpiod
            self._chip = gpiod.Chip(self._chip_name)
            for name, line_num in self._pins.items():
                line = self._chip.get_line(line_num)
                line.request(consumer="central-sci",
                             type=gpiod.LINE_REQ_DIR_OUT,
                             default_vals=[0])
                self._lines[name] = line
            log.info("LEDs inicializados en %s: %s", self._chip_name, self._pins)
        except Exception as exc:
            log.warning("No se pudieron reservar los GPIO (%s); modo simulado", exc)
            self._simulated = True
            self._lines.clear()

    def set(self, name: str, on: bool) -> None:
        """Enciende/apaga un LED por nombre."""
        if name not in self._pins:
            log.error("LED desconocido: %s", name)
            return
        self._state[name] = bool(on)
        if self._simulated:
            log.debug("[LED simulado] %s = %s", name, "ON" if on else "OFF")
            return
        try:
            self._lines[name].set_value(1 if on else 0)
        except Exception as exc:  # pragma: no cover
            log.error("Error escribiendo LED %s: %s", name, exc)

    def apply(self, estados: dict[str, bool]) -> None:
        """Aplica un diccionario {nombre_led: bool} de una vez."""
        for name, on in estados.items():
            self.set(name, on)

    def all_off(self) -> None:
        for name in self._pins:
            self.set(name, False)

    @property
    def simulated(self) -> bool:
        return self._simulated

    @property
    def state(self) -> dict[str, bool]:
        return dict(self._state)

    def close(self) -> None:
        if self._simulated:
            return
        try:
            for line in self._lines.values():
                line.release()
            self._chip.close()
        except Exception:  # pragma: no cover
            pass
