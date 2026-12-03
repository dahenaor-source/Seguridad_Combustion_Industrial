"""
Configuracion persistente de la central (bring-up / RF-01).

Lee y escribe config.json con:
  - WiFi (SSID + passphrase)  -> para reconfigurar al cambiar de sitio
  - umbrales de cada nodo      -> editables desde la web
  - nombres de zona            -> etiquetas para el panel

Si config.json NO existe, la central esta "sin configurar" (modo bring-up):
el panel web muestra el formulario de configuracion en vez del tablero normal.

El factory reset (factory_reset.py) borra este archivo para volver al bring-up.
"""

from __future__ import annotations

import json
import logging
import os
import subprocess

log = logging.getLogger("central.config")

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

# Valores por defecto de los umbrales (coinciden con el firmware de los nodos).
DEFAULTS: dict = {
    "configurado": False,
    "wifi": {"ssid": "", "passphrase": ""},
    "zonas": {
        "nodo1": "Tren de gas",
        "nodo2": "Horno / Chimenea",
        "nodo3": "Pasillo",
    },
    "umbrales": {
        # Nodo 1 (gas combustible)
        "gas_alerta": 28.0,
        "gas_corte": 35.0,
        # Nodo 2 (CO + temperatura)
        "co_extraccion": 18.0,
        "temp_alerta": 60.0,
        # Nodo 3 (CO en pasillo)
        "co_alarma": 45.0,
    },
}


def load() -> dict:
    """Carga config.json; si no existe o es invalido, devuelve DEFAULTS."""
    try:
        with open(CONFIG_PATH) as f:
            data = json.load(f)
        # completar claves faltantes con los defaults
        cfg = json.loads(json.dumps(DEFAULTS))
        cfg.update(data)
        cfg["umbrales"] = {**DEFAULTS["umbrales"], **data.get("umbrales", {})}
        cfg["zonas"] = {**DEFAULTS["zonas"], **data.get("zonas", {})}
        cfg["wifi"] = {**DEFAULTS["wifi"], **data.get("wifi", {})}
        return cfg
    except FileNotFoundError:
        return json.loads(json.dumps(DEFAULTS))
    except Exception as exc:
        log.error("config.json invalido (%s); usando defaults", exc)
        return json.loads(json.dumps(DEFAULTS))


def save(cfg: dict) -> None:
    """Escribe config.json de forma atomica."""
    tmp = CONFIG_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    os.replace(tmp, CONFIG_PATH)
    log.info("Configuracion guardada en %s", CONFIG_PATH)


def esta_configurado() -> bool:
    return load().get("configurado", False)


def aplicar_wifi(ssid: str, passphrase: str) -> tuple[bool, str]:
    """Conecta a la red WiFi indicada usando iwctl (iwd). Devuelve (ok, mensaje)."""
    if not ssid:
        return False, "SSID vacio"
    try:
        # iwctl conecta la estacion wlan0 a la red dada.
        cmd = ["sudo", "iwctl", "--passphrase", passphrase,
               "station", "wlan0", "connect", ssid]
        out = subprocess.run(cmd, capture_output=True, text=True,
                             timeout=30, check=False)
        if out.returncode == 0:
            return True, "Conexion WiFi solicitada"
        return False, (out.stderr or out.stdout or "fallo iwctl").strip()
    except Exception as exc:
        return False, f"error aplicando WiFi: {exc}"


def guardar_configuracion(ssid: str, passphrase: str, zonas: dict,
                          umbrales: dict, aplicar_red: bool = True) -> tuple[bool, str]:
    """Guarda toda la configuracion del bring-up y opcionalmente aplica el WiFi."""
    cfg = load()
    cfg["zonas"].update({k: v for k, v in zonas.items() if v})
    for k, v in umbrales.items():
        if k in cfg["umbrales"]:
            try:
                cfg["umbrales"][k] = float(v)
            except (TypeError, ValueError):
                pass
    if ssid:
        cfg["wifi"] = {"ssid": ssid, "passphrase": passphrase}
    cfg["configurado"] = True
    save(cfg)

    if aplicar_red and ssid:
        ok, msg = aplicar_wifi(ssid, passphrase)
        return ok, msg
    return True, "Configuracion guardada"
