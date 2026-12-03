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

# Dataset Thread FIJO de todo el sistema (central + 3 nodos). Es el MISMO que
# llevan hardcodeado los nodos en su firmware, por eso al aplicarlo la central y
# los nodos quedan SIEMPRE en la misma malla, incluso tras un factory reset, sin
# reflashear y sin que el usuario toque la CLI.
#   canal 25, PAN ID 0x1234, red "SCI-Combustion",
#   ExtPanID e3cf962da3ab220e, prefijo mesh-local fda6:33e6:935e:c4df,
#   networkkey 00112233445566778899aabbccddeeff
# Exportado con `ot-ctl dataset active -x` cuando se creo la red por primera vez.
DATASET_FIJO_HEX = (
    "0e08000000000001000035060004001fffe0"
    "0208e3cf962da3ab220e"
    "0708fda633e6935ec4df"
    "0410c8d1bc8c93d99907903beeb3ddee5580"
    "0c0402a0f7f8"
    "000300001901021234"
    "030e5343492d436f6d627573"  # (NetworkName "SCI-Combustion")
    "74696f6e"
    "051000112233445566778899aabbccddeeff"
)


def asegurar_malla() -> str:
    """Garantiza que la central esté en la malla con el dataset FIJO del sistema.

    Idempotente y pensada para el arranque automático (Opción A del diseño): si
    no hay dataset activo o el estado es disabled/detached, aplica DATASET_FIJO_HEX
    y levanta Thread. Devuelve el estado final. NO requiere intervencion humana ni
    CLI: cubre el caso de un factory reset que dejo la malla sin configurar.
    """
    st = state()
    # ¿Hay ya un dataset activo que coincide con el fijo?
    actual = _run("dataset", "active", "-x")
    tiene_dataset = DATASET_FIJO_HEX in actual.replace(" ", "").lower()

    if st in ("leader", "router", "child") and tiene_dataset:
        return st  # ya operativa con el dataset correcto, nada que hacer

    log.warning("Malla sin configurar o con otro dataset (state=%s); aplicando "
                "dataset fijo del sistema.", st)
    _run("thread", "stop")
    _run("dataset", "set", "active", DATASET_FIJO_HEX)
    _run("ifconfig", "up")
    _run("thread", "start")
    import time
    for _ in range(20):          # esperar hasta ~20 s a que se establezca
        time.sleep(1)
        st = state()
        if st in ("leader", "router", "child"):
            break
    log.warning("Malla restaurada: state=%s", st)
    return st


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
