"""
Demonio de la central — Seguridad de Combustion Industrial (BeaglePlay).

Responsabilidades:
  1. Descubrir los nodos en la malla Thread (via ot-ctl).
  2. Sondear cada nodo por CoAP  GET /env/air  y decodificar su CBOR.
  3. Aplicar la LOGICA DIFERENCIADA de seguridad y enviar ordenes por CoAP:
        - Gas combustible (CH4/GLP) alto en Nodo 1  -> PUT /act/cutoff (cortar)
                                                       + PUT /act/alarm (Nodo 3)
                                                       NO extractor (riesgo chispa)
        - CO alto en Nodo 2/3                        -> PUT /act/extractor
                                                       + PUT /act/alarm
        - Sobretemperatura (BMP180 Nodo 2)           -> extractor + alerta
        - Nodo caido / sonda en falla                -> estado seguro
  4. Reflejar el estado global en los 5 LEDs.
  5. Exponer el estado para el panel web (modulo web.py lee STATE).

Diseno tolerante: si la malla esta vacia (sin nodos aun), el demonio sigue vivo
reportando "sin nodos" y el LED de sistema encendido. Asi la central queda
operativa aunque los nodos no esten conectados todavia.

Los indices de gas/CO son 0..100 (NO ppm). Los umbrales coinciden con los del
firmware de cada nodo.
"""

from __future__ import annotations

import asyncio
import logging
import time

import cbor2
from aiocoap import Context, Message, Code

from leds import LedPanel
import thread_mesh as mesh
import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)
log = logging.getLogger("central")

# --- Parametros de operacion ---------------------------------------------
POLL_SEG = 3.0            # periodo de sondeo de los nodos
NODO_TIMEOUT_SEG = 15.0   # sin respuesta -> nodo considerado caido

# Los UMBRALES ya no son constantes: se leen de config.json en cada ciclo
# (editables desde la web). Los valores por defecto viven en config.DEFAULTS.

# Tipos de nodo segun la clave "t" del CBOR de telemetria.
TIPO_TREN_GAS = 1
TIPO_HORNO = 2
TIPO_PASILLO = 3
# --------------------------------------------------------------------------


# Estado global compartido con el panel web (web.py lo importa).
STATE: dict = {
    "mesh_state": "unknown",
    "updated": 0.0,
    "nodos": {},        # ipv6 -> {tipo, datos, ultimo_ok, caido}
    "acciones": [],     # historial corto de ordenes enviadas
    "leds": {},
}


def _registrar_accion(texto: str) -> None:
    STATE["acciones"].insert(0, {"t": time.time(), "msg": texto})
    del STATE["acciones"][20:]   # conservar solo las ultimas 20
    log.warning("ACCION: %s", texto)


async def coap_get_env(ctx: Context, ipv6: str) -> dict | None:
    """GET coap://[ipv6]/env/air -> dict decodificado de CBOR, o None si falla."""
    uri = f"coap://[{ipv6}]/env/air"
    try:
        req = Message(code=Code.GET, uri=uri)
        resp = await asyncio.wait_for(ctx.request(req).response, timeout=4.0)
        return cbor2.loads(resp.payload)
    except Exception as exc:
        log.debug("GET %s fallo: %s", uri, exc)
        return None


async def coap_put_int(ctx: Context, ipv6: str, path: str, valor: int) -> bool:
    """PUT CON coap://[ipv6]/<path> con payload CBOR entero (0/1). True si 2.xx."""
    uri = f"coap://[{ipv6}]/{path}"
    try:
        req = Message(code=Code.PUT, uri=uri, payload=cbor2.dumps(valor))
        req.opt.uri_path = tuple(path.split("/"))
        resp = await asyncio.wait_for(ctx.request(req).response, timeout=4.0)
        return resp.code.is_successful()
    except Exception as exc:
        log.warning("PUT %s=%s fallo: %s", uri, valor, exc)
        return False


class Central:
    def __init__(self, ctx: Context, leds: LedPanel):
        self.ctx = ctx
        self.leds = leds
        # mapa ipv6 -> metadatos del nodo
        self.nodos: dict[str, dict] = {}

    async def refrescar_nodos(self) -> None:
        """Descubre nodos en la malla y actualiza el mapa."""
        ipv6s = await asyncio.to_thread(mesh.discover_node_ipv6)
        for ip in ipv6s:
            if ip not in self.nodos:
                self.nodos[ip] = {"tipo": None, "datos": {},
                                  "ultimo_ok": 0.0, "caido": True}

    async def sondear(self) -> None:
        """Lee /env/air de cada nodo conocido."""
        for ip, meta in self.nodos.items():
            datos = await coap_get_env(self.ctx, ip)
            if datos is not None:
                meta["datos"] = datos
                meta["tipo"] = datos.get("t")
                meta["ultimo_ok"] = time.time()
                meta["caido"] = False
            else:
                if time.time() - meta["ultimo_ok"] > NODO_TIMEOUT_SEG:
                    meta["caido"] = True

    def _buscar_por_tipo(self, tipo: int) -> list[tuple[str, dict]]:
        return [(ip, m) for ip, m in self.nodos.items()
                if m.get("tipo") == tipo and not m["caido"]]

    async def aplicar_logica(self) -> dict[str, bool]:
        """Nucleo: decide y envia ordenes. Devuelve estado de los 5 LEDs."""
        gas_alto = gas_corte = co_alto = temp_alta = False
        alarma = fallo = False

        # Umbrales editables desde la web (config.json); se leen cada ciclo.
        u = config.load()["umbrales"]

        # Evaluar telemetria de cada nodo.
        for ip, meta in self.nodos.items():
            if meta["caido"]:
                fallo = True
                continue
            d = meta["datos"]
            tipo = meta.get("tipo")
            if d.get("f"):            # bandera de sonda en falla
                fallo = True
            if tipo == TIPO_TREN_GAS:
                g = float(d.get("g", 0))
                if g >= u["gas_alerta"]:
                    gas_alto = True
                if g >= u["gas_corte"]:
                    gas_corte = True
            elif tipo == TIPO_HORNO:
                c = float(d.get("c", 0))
                t = float(d.get("T", 0))
                if c >= u["co_extraccion"]:
                    co_alto = True
                if t >= u["temp_alerta"]:
                    temp_alta = True
            elif tipo == TIPO_PASILLO:
                c = float(d.get("c", 0))
                if c >= u["co_alarma"]:
                    co_alto = True
                    alarma = True

        # --- ACTUACION DIFERENCIADA ---
        # 1. Fuga de combustible: cortar gas en Nodo 1, alarma, NO extractor.
        if gas_corte:
            alarma = True
            for ip, _ in self._buscar_por_tipo(TIPO_TREN_GAS):
                if await coap_put_int(self.ctx, ip, "act/cutoff", 1):
                    _registrar_accion(f"Corte de gas ordenado a {ip}")

        # 2. CO alto / sobretemperatura: encender extractor en Nodo 2.
        if co_alto or temp_alta:
            for ip, _ in self._buscar_por_tipo(TIPO_HORNO):
                if await coap_put_int(self.ctx, ip, "act/extractor", 1):
                    _registrar_accion(f"Extractor ON ordenado a {ip}")

        # 3. Alarma de evacuacion en Nodo 3 si hay cualquier condicion grave.
        if alarma or co_alto or gas_corte:
            for ip, _ in self._buscar_por_tipo(TIPO_PASILLO):
                if await coap_put_int(self.ctx, ip, "act/alarm", 1):
                    _registrar_accion(f"Alarma ON ordenada a {ip}")

        mesh_ok = await asyncio.to_thread(mesh.mesh_up)
        return {
            "SISTEMA":   mesh_ok,
            "NODO1_GAS": gas_alto or gas_corte,
            "NODO2_CO":  co_alto or temp_alta,
            "ALARMA":    alarma,
            "FALLO":     fallo,
        }

    def publicar_estado(self, leds_estado: dict[str, bool]) -> None:
        STATE["mesh_state"] = mesh.state()
        STATE["updated"] = time.time()
        STATE["leds"] = leds_estado
        STATE["nodos"] = {
            ip: {"tipo": m.get("tipo"), "datos": m["datos"],
                 "caido": m["caido"], "ultimo_ok": m["ultimo_ok"]}
            for ip, m in self.nodos.items()
        }


async def main() -> None:
    leds = LedPanel()
    leds.set("SISTEMA", True)   # arranque: sistema encendido

    # Opcion A del diseno: asegurar la malla Thread con el dataset FIJO del
    # sistema de forma automatica (sin CLI). Cubre el caso de un factory reset
    # que dejo la malla sin configurar: la central vuelve sola a la misma red y
    # los nodos (con el mismo dataset en firmware) se reconectan sin reflashear.
    try:
        st = await asyncio.to_thread(mesh.asegurar_malla)
        log.info("Estado de la malla tras asegurarla: %s", st)
    except Exception as exc:
        log.exception("No se pudo asegurar la malla automaticamente: %s", exc)

    ctx = await Context.create_client_context()
    central = Central(ctx, leds)

    log.info("Demonio de la central arrancado. Sondeando cada %.0f s.", POLL_SEG)

    tick = 0
    while True:
        try:
            if tick % 4 == 0:               # redescubrir nodos cada ~4 ciclos
                await central.refrescar_nodos()
            await central.sondear()
            estados = await central.aplicar_logica()
            leds.apply(estados)
            central.publicar_estado(estados)
        except Exception as exc:            # nunca morir por un ciclo fallido
            log.exception("Error en ciclo de control: %s", exc)
        tick += 1
        await asyncio.sleep(POLL_SEG)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
