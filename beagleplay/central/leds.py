"""
Control de los 5 LEDs de estado de la central usando los LEDs integrados USR0..USR4
de la BeaglePlay (gestionados por el kernel, se controlan por sysfs).

Mapeo logico -> LED fisico de la placa:

    SISTEMA    -> usr0   verde   el demonio corre y la malla Thread esta arriba
    NODO1_GAS  -> usr1   verde   gas combustible sobre umbral (Nodo 1)
    NODO2_CO   -> usr2   verde   CO sobre umbral / extractor (Nodo 2)
    ALARMA     -> usr3   verde   alarma de evacuacion activa (Nodo 3)
    FALLO      -> usr4   verde   nodo caido o sonda en falla

(Los USR de la BeaglePlay son todos verdes; el significado lo da la posicion.)

Se controlan escribiendo en /sys/class/leds/<nombre>/brightness. Antes se pone
el trigger en "none" para quitarles el comportamiento por defecto (p.ej. el
heartbeat del usr0). Si sysfs no esta accesible, degrada a modo simulado (log).
"""

from __future__ import annotations

import logging

log = logging.getLogger("central.leds")

# --- Mapeo LED logico -> nombre del LED en /sys/class/leds ----------------
LED_SYSFS = {
    "SISTEMA":   "beaglebone:green:usr0",
    "NODO1_GAS": "beaglebone:green:usr1",
    "NODO2_CO":  "beaglebone:green:usr2",
    "ALARMA":    "beaglebone:green:usr3",
    "FALLO":     "beaglebone:green:usr4",
}
_LEDS_BASE = "/sys/class/leds"
# --------------------------------------------------------------------------


class LedPanel:
    """Maneja los 5 LEDs USR de la placa por sysfs. Degrada a simulado si falla."""

    def __init__(self, mapping: dict | None = None):
        self._map = mapping if mapping is not None else dict(LED_SYSFS)
        self._state: dict[str, bool] = {name: False for name in self._map}
        self._simulated = False
        self._init_sysfs()

    def _path(self, led: str, attr: str) -> str:
        return f"{_LEDS_BASE}/{self._map[led]}/{attr}"

    def _write(self, path: str, value: str) -> bool:
        try:
            with open(path, "w") as f:
                f.write(value)
            return True
        except Exception as exc:
            log.debug("No se pudo escribir %s=%s: %s", path, value, exc)
            return False

    def _init_sysfs(self) -> None:
        ok = True
        for led in self._map:
            # Quitar trigger por defecto (heartbeat, mmc, etc.) y apagar.
            if not self._write(self._path(led, "trigger"), "none"):
                ok = False
            self._write(self._path(led, "brightness"), "0")
        if ok:
            log.info("LEDs USR inicializados por sysfs: %s", self._map)
        else:
            log.warning("sysfs de LEDs no accesible (¿permisos?); modo simulado")
            self._simulated = True

    def set(self, name: str, on: bool) -> None:
        if name not in self._map:
            log.error("LED desconocido: %s", name)
            return
        self._state[name] = bool(on)
        if self._simulated:
            log.debug("[LED simulado] %s = %s", name, "ON" if on else "OFF")
            return
        self._write(self._path(name, "brightness"), "1" if on else "0")

    def apply(self, estados: dict[str, bool]) -> None:
        for name, on in estados.items():
            self.set(name, on)

    def all_off(self) -> None:
        for name in self._map:
            self.set(name, False)

    def blink_all(self, veces: int = 6, intervalo: float = 0.25) -> None:
        """Parpadea los 5 LEDs (señal visual de factory reset)."""
        import time
        for _ in range(veces):
            for name in self._map:
                self.set(name, True)
            time.sleep(intervalo)
            self.all_off()
            time.sleep(intervalo)

    @property
    def simulated(self) -> bool:
        return self._simulated

    @property
    def state(self) -> dict[str, bool]:
        return dict(self._state)

    def close(self) -> None:
        pass
