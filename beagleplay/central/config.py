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
import math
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
        "co_extraccion_apagado": 12.0,
        "temp_alerta": 60.0,
        # Nodo 3 (CO en pasillo)
        "co_alarma": 45.0,
        "co_alarma_apagado": 30.0,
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
        # Compatibilidad con configuraciones anteriores que solo tenian ON.
        # Mantener, por ejemplo, ON=6; no sustituirlo por el default ON=18.
        # Proponer un OFF explicito con la proporcion de los defaults 12/18 y
        # 30/45. El formulario/panel muestran el aviso; no se escribe el archivo
        # hasta que el operador guarde. Una clave OFF ya existente no se cambia.
        avisos = []
        for encendido, apagado in (("co_extraccion", "co_extraccion_apagado"),
                                   ("co_alarma", "co_alarma_apagado")):
            if apagado not in data.get("umbrales", {}):
                try:
                    on = float(cfg["umbrales"][encendido])
                except (TypeError, ValueError):
                    # Conservar el ajuste invalido para que la validacion lo
                    # muestre; no descartar tambien las zonas y la red WiFi.
                    avisos.append(f"Revise {encendido}: el valor no es numerico")
                    continue
                if math.isfinite(on) and on > 0:
                    off = min(DEFAULTS["umbrales"][apagado], on * 2.0 / 3.0)
                    cfg["umbrales"][apagado] = off
                    avisos.append(
                        f"Configuracion anterior sin {apagado}: apagado provisional {off:g} "
                        f"para encendido {on:g}, aplicado en la central. Revise los apagados y guarde "
                        "la configuracion; esta propuesta no es una calibracion."
                    )
        cfg["_avisos_configuracion"] = avisos
        return cfg
    except FileNotFoundError:
        return json.loads(json.dumps(DEFAULTS))
    except Exception as exc:
        log.error("config.json invalido (%s); usando defaults", exc)
        return json.loads(json.dumps(DEFAULTS))


def save(cfg: dict) -> None:
    """Escribe config.json de forma atomica."""
    tmp = CONFIG_PATH + ".tmp"
    cfg = {k: v for k, v in cfg.items() if k != "_avisos_configuracion"}
    with open(tmp, "w") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False, allow_nan=False)
    os.replace(tmp, CONFIG_PATH)
    log.info("Configuracion guardada en %s", CONFIG_PATH)


def esta_configurado() -> bool:
    return load().get("configurado", False)


def validar_umbrales(valores: dict) -> dict:
    """Valida ajustes de la CENTRAL; no reprograma los umbrales de los nodos.

    Los apagados guardados son explicitos y no se recortan al cambiar ON. Solo
    load() propone, con aviso, los que faltan en un archivo anterior. Una
    configuracion incoherente se rechaza antes de escribirla.
    """
    resultado = {}
    for clave, defecto in DEFAULTS["umbrales"].items():
        try:
            valor = float(valores.get(clave, defecto))
        except (TypeError, ValueError):
            raise ValueError(f"{clave}: introduce un numero valido") from None
        if not math.isfinite(valor):
            raise ValueError(f"{clave}: el valor debe ser finito")
        if clave != "temp_alerta" and not 0 <= valor <= 100:
            raise ValueError(f"{clave}: el indice debe estar entre 0 y 100")
        resultado[clave] = valor
    if resultado["gas_alerta"] > resultado["gas_corte"]:
        raise ValueError("La alerta de gas no puede superar el umbral de corte")
    for encendido, apagado in (("co_extraccion", "co_extraccion_apagado"),
                               ("co_alarma", "co_alarma_apagado")):
        if resultado[apagado] >= resultado[encendido]:
            raise ValueError(f"{apagado} debe ser menor que {encendido}")
    return resultado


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
    nuevos_umbrales = dict(cfg["umbrales"])
    for k, v in umbrales.items():
        if k in nuevos_umbrales and v not in (None, ""):
            nuevos_umbrales[k] = v
    cfg["umbrales"] = validar_umbrales(nuevos_umbrales)
    if ssid:
        # Editar zonas/umbrales no debe borrar una clave existente al dejar
        # vacio el campo password que, por seguridad, nunca se rellena en HTML.
        if ssid == cfg["wifi"].get("ssid") and not passphrase:
            passphrase = cfg["wifi"].get("passphrase", "")
        cfg["wifi"] = {"ssid": ssid, "passphrase": passphrase}
    cfg["configurado"] = True
    save(cfg)

    if aplicar_red and ssid:
        ok, msg = aplicar_wifi(ssid, passphrase)
        return ok, msg
    return True, "Configuracion guardada"
