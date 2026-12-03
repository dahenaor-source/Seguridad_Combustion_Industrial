"""
Interfaz con la malla Thread a traves de `ot-ctl` (socket del ot-daemon).

Permite:
  - consultar el estado de la malla (state, numero de vecinos),
  - descubrir las direcciones IPv6 mesh-local de los nodos hijos/routers,
  - leer el prefijo mesh-local de la red.

No usa la API nativa de OpenThread: invoca el binario `ot-ctl`, que ya habla
con el `ot-daemon` por su socket UNIX. Es la via mas simple y robusta desde
Python sin bindings.
"""

from __future__ import annotations

import logging
import re
import subprocess

log = logging.getLogger("central.mesh")

# Ruta del binario ot-ctl compilado en la BeaglePlay.
OT_CTL = "/home/camilo/openthread/build/posix/src/posix/ot-ctl"


def _run(*args: str, timeout: float = 5.0) -> str:
    """Ejecuta `ot-ctl <args>` y devuelve su stdout (texto)."""
    cmd = ["sudo", OT_CTL, *args]
    try:
        out = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout, check=False
        )
        return out.stdout
    except Exception as exc:  # pragma: no cover
        log.error("ot-ctl %s fallo: %s", " ".join(args), exc)
        return ""


def state() -> str:
    """Devuelve el rol Thread: disabled|detached|child|router|leader."""
    out = _run("state")
    for line in out.splitlines():
        line = line.strip()
        if line and line != "Done":
            return line
    return "unknown"


def mesh_up() -> bool:
    """True si la malla esta operativa (leader/router/child)."""
    return state() in ("leader", "router", "child")


def mesh_local_prefix() -> str | None:
    """Prefijo mesh-local /64 de la red (ej. 'fda6:33e6:935e:c4df')."""
    out = _run("ipaddr", "mleid")
    for line in out.splitlines():
        line = line.strip()
        if ":" in line and line != "Done":
            # mleid es una IPv6 completa; devolvemos el prefijo /64.
            parts = line.split(":")
            if len(parts) >= 4:
                return ":".join(parts[:4])
    return None


def _parse_rloc16_list(out: str) -> list[str]:
    """Extrae los RLOC16 (hex de 4 digitos) de una tabla de ot-ctl."""
    rlocs: list[str] = []
    for line in out.splitlines():
        # Las tablas de child/router usan '|' como separador de columnas.
        cells = [c.strip() for c in line.split("|")]
        for c in cells:
            if re.fullmatch(r"0x[0-9a-fA-F]{4}", c):
                rlocs.append(c)
            elif re.fullmatch(r"[0-9a-fA-F]{4}", c) and c.lower() != "rloc":
                rlocs.append("0x" + c)
    return rlocs


def own_rloc16() -> str | None:
    """RLOC16 propio de la BeaglePlay (para excluirse del descubrimiento)."""
    out = _run("rloc16")
    for line in out.splitlines():
        line = line.strip()
        if re.fullmatch(r"[0-9a-fA-F]{4}", line):
            return "0x" + line.lower()
    return None


def neighbor_rloc16s() -> list[str]:
    """RLOC16 de los nodos vecinos (hijos + routers), EXCLUYENDO el propio."""
    rlocs: set[str] = set()
    rlocs.update(_parse_rloc16_list(_run("child", "table")))
    rlocs.update(_parse_rloc16_list(_run("router", "table")))
    propio = own_rloc16()
    if propio:
        rlocs.discard(propio)
    return sorted(rlocs)


def rloc_ipv6(prefix: str, rloc16: str) -> str:
    """Construye la IPv6 RLOC de un nodo: <prefix>:0:ff:fe00:<rloc16>."""
    r = rloc16.replace("0x", "").lower()
    return f"{prefix}:0:ff:fe00:{r}"


def discover_node_ipv6() -> list[str]:
    """Lista de IPv6 RLOC de todos los nodos vecinos (para hablarles CoAP)."""
    if not mesh_up():
        return []
    prefix = mesh_local_prefix()
    if not prefix:
        return []
    return [rloc_ipv6(prefix, r) for r in neighbor_rloc16s()]


def energy_scan() -> str:
    """Ejecuta un Energy Scan de canales (requisito del profesor). Texto crudo."""
    return _run("scan", "energy", timeout=15.0)
