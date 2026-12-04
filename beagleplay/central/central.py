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
        - Nodo caido / sonda en falla                -> fallo diagnosticado;
          la proteccion local sigue en el firmware de cada nodo.
  4. Reflejar el estado global en los 5 LEDs.
  5. Exponer el estado para el panel web (modulo web.py lee STATE).

Diseno tolerante: si la malla esta vacia (sin nodos aun), el demonio sigue vivo
reportando "sin nodos" y el LED de sistema encendido. Asi la central queda
operativa aunque los nodos no esten conectados todavia.

Los indices de gas/CO son 0..100 (NO ppm). Los valores por defecto coinciden con los del
firmware; editar la web solo modifica la decision de la central.
"""

from __future__ import annotations

import asyncio
import logging
import math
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
REINTENTO_ORDEN_SEG = 5.0
RENOVACION_ORDEN_SEG = 30.0  # reponer una orden si el nodo se reinicio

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
    "updated_monotonic": 0.0,
    "nodos": {},        # ipv6 -> {tipo, datos, ultimo_ok, caido}
    "acciones": [],     # historial corto de ordenes enviadas
    "leds": {},
    "estado_control": "iniciando",
    "error_control": "",
    "error_configuracion_malla": "",
    "motivos_alarma": [],
    "motivos_fallo": [],
    "advertencias": [],
    "demanda": {"alarma": False, "extraccion": False, "corte_gas": False},
}

# Instancia activa del controlador, publicada por main() al arrancar. El panel
# web (web.py) la usa para acciones del operador como el rearme de la valvula.
# Es None mientras el demonio aun no ha construido el objeto Central.
INSTANCIA: "Central | None" = None


def _registrar_accion(texto: str, ok: bool = True) -> None:
    STATE["acciones"].insert(0, {"t": time.time(), "msg": texto, "ok": ok})
    del STATE["acciones"][20:]   # conservar solo las ultimas 20
    log.warning("ACCION: %s", texto)


def _telemetria_valida(datos: object) -> bool:
    """Aceptar solo el contrato de los nodos, sin confundir error CoAP con datos.

    Se permiten diagnosticos escalares adicionales (m, r, q, l, R) para conservar
    compatibilidad con el firmware anterior y con el diagnostico ampliado.
    """
    if not isinstance(datos, dict) or len(datos) > 24:
        return False
    tipo = datos.get("t")
    if type(tipo) is not int or tipo not in (1, 2, 3):
        return False
    for key, value in datos.items():
        if not isinstance(key, str) or not isinstance(value, (int, float, str, bool)):
            return False
        if isinstance(value, (int, float)) and not math.isfinite(value):
            return False
    indices = ("g",) if tipo == 1 else ("c",)
    flags = {1: ("v", "f"), 2: ("x", "f"), 3: ("a", "f")}[tipo]
    for key in indices:
        value = datos.get(key)
        if type(value) not in (int, float) or not 0 <= value <= 100:
            return False
    for key in flags:
        if type(datos.get(key)) is not int or datos[key] not in (0, 1):
            return False
    if tipo == 2 and type(datos.get("T")) not in (int, float):
        return False
    for key in ("m", "r"):
        if key in datos and (type(datos[key]) is not int or datos[key] < -1):
            return False
    if "q" in datos and (type(datos["q"]) is not int or datos["q"] not in range(6)):
        return False
    for key in ("l", "R"):
        if key in datos and (type(datos[key]) is not int or datos[key] not in (0, 1)):
            return False
    return True


async def coap_get_env(ctx: Context, ipv6: str) -> dict | None:
    """GET coap://[ipv6]/env/air -> dict decodificado de CBOR, o None si falla."""
    uri = f"coap://[{ipv6}]/env/air"
    try:
        req = Message(code=Code.GET, uri=uri)
        resp = await asyncio.wait_for(ctx.request(req).response, timeout=4.0)
        if not resp.code.is_successful():
            log.warning("GET %s respondio %s", uri, resp.code)
            return None
        datos = cbor2.loads(resp.payload)
        if not _telemetria_valida(datos):
            log.warning("GET %s devolvio telemetria invalida", uri)
            return None
        return datos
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
        if not resp.code.is_successful():
            log.warning("PUT %s=%s rechazado: %s", uri, valor, resp.code)
        return resp.code.is_successful()
    except Exception as exc:
        log.warning("PUT %s=%s fallo: %s", uri, valor, exc)
        return False


class Central:
    def __init__(self, ctx: Context, leds: LedPanel, error_configuracion_malla: str = ""):
        self.ctx = ctx
        self.leds = leds
        self.nodos: dict[str, dict] = {}
        self._descubiertos: set[str] = set()
        self._tipos_vistos: set[int] = set()
        self._ordenes: dict[tuple[str, str], dict] = {}
        self._actuadores_vistos: set[tuple[str, str]] = set()
        self._cancelacion_inicial_pendiente: set[tuple[str, str]] = set()
        self._condiciones = {"gas": False, "co2": False, "co3": False, "temp2": False}
        self._gas_alerta = False
        self._umbrales = dict(config.DEFAULTS["umbrales"])
        self._umbrales.setdefault("co_extraccion_apagado", 12.0)
        self._umbrales.setdefault("co_alarma_apagado", 30.0)
        self._error_config = ""
        self._informe: dict = {}
        self._mesh_state = "unknown"
        self._error_configuracion_malla = error_configuracion_malla
        # Rearme manual de la valvula del Nodo 1 (RF-12): el panel web pone esta
        # bandera al pulsar "Rearmar / Abrir valvula". El ciclo de control la
        # consume una vez enviando PUT /act/cutoff 0. No hay reapertura
        # automatica: abrir la valvula es siempre un acto deliberado del operador.
        self._rearme_valvula_solicitado = False
        self._ultimo_rearme: dict = {}

    def solicitar_rearme_valvula(self) -> dict:
        """Marca una solicitud de rearme/apertura de la valvula del Nodo 1.

        La invoca el panel web. El envio real (PUT /act/cutoff 0) ocurre en el
        proximo ciclo de aplicar_logica, y el firmware del nodo puede rechazarlo
        (4.03) si aun hay condicion de peligro vigente. Devuelve un acuse simple
        para el panel; el resultado efectivo se refleja luego en la telemetria
        (v=0) y en el historial de acciones.
        """
        hay_nodo1 = any(m["tipo"] == 1 and not m["caido"]
                        for m in self.nodos.values())
        if not hay_nodo1:
            return {"ok": False, "mensaje": "Nodo 1 no disponible en la malla"}
        self._rearme_valvula_solicitado = True
        _registrar_accion("Rearme de valvula solicitado desde el panel web")
        return {"ok": True, "mensaje": "Rearme solicitado; se enviara en el "
                "proximo ciclo (el nodo puede rechazarlo si hay peligro)"}

    async def refrescar_nodos(self) -> None:
        # Un router vecino no se presenta como nodo hasta responder /env/air
        # con un tipo y contrato validos. Evita filas fantasma por routers ajenos.
        self._descubiertos = set(await asyncio.to_thread(mesh.discover_node_ipv6))

    async def sondear(self) -> None:
        """Sondear en paralelo y medir frescura con reloj monotono, no reloj civil."""
        ips = sorted(self._descubiertos | set(self.nodos))
        limite = asyncio.Semaphore(4)

        async def leer(ip):
            async with limite:
                datos = await coap_get_env(self.ctx, ip)
                return ip, datos, time.monotonic(), time.time()

        for ip, datos, recibido_mono, recibido_civil in await asyncio.gather(*(leer(ip) for ip in ips)):
            ahora = time.monotonic()
            if datos is not None:
                tipo = datos["t"]
                anterior = self.nodos.get(ip)
                if anterior and anterior.get("tipo") != tipo:
                    # El RLOC puede reasignarse; no reutilizar cache de ordenes.
                    self._olvidar_ordenes(ip)
                self.nodos[ip] = {
                    "tipo": tipo, "datos": datos, "ultimo_ok": recibido_civil,
                    "ultimo_ok_mono": recibido_mono, "caido": False,
                    "errores_consecutivos": 0, "respondio_ultimo_sondeo": True,
                }
                self._tipos_vistos.add(tipo)
            elif ip in self.nodos:
                meta = self.nodos[ip]
                meta["errores_consecutivos"] += 1
                meta["respondio_ultimo_sondeo"] = False
                meta["caido"] = ahora - meta["ultimo_ok_mono"] > NODO_TIMEOUT_SEG

        # El prototipo tiene un nodo por tipo. Reemplazar solamente la direccion
        # expirada si otra direccion del mismo tipo responde. Dos direcciones
        # ACTIVAS del mismo tipo se conservan y se muestran como ambiguedad.
        activos = {m["tipo"] for m in self.nodos.values() if not m["caido"]}
        for ip, meta in list(self.nodos.items()):
            if meta["caido"] and meta["tipo"] in activos:
                log.info("RLOC antiguo retirado: nodo %s, %s", meta["tipo"], ip)
                del self.nodos[ip]
                self._olvidar_ordenes(ip)

    def _olvidar_ordenes(self, ip: str) -> None:
        for key in list(self._ordenes):
            if key[0] == ip:
                del self._ordenes[key]
        self._actuadores_vistos = {k for k in self._actuadores_vistos if k[0] != ip}
        self._cancelacion_inicial_pendiente = {
            k for k in self._cancelacion_inicial_pendiente if k[0] != ip}

    def _confirmar_estado_reportado(self) -> None:
        """Conciliar una muestra posterior ANTES de decidir reintentos.

        Si se perdio un ACK pero R/v confirma el resultado, renovar primero la
        orden desplazaria enviado_mono e impediria reconocer esa confirmacion.
        """
        for (ip, path), orden in self._ordenes.items():
            meta = self.nodos.get(ip)
            if orden["ok"] or not meta or meta["caido"]:
                continue
            clave = "v" if path == "act/cutoff" else "R"
            if (meta["ultimo_ok_mono"] > orden["enviado_mono"]
                    and meta["datos"].get(clave) == orden["valor"]):
                orden["ok"] = True
                _registrar_accion(f"Estado logico {path}={orden['valor']} "
                                  f"confirmado por nueva telemetria de {ip}")

    def _buscar_por_tipo(self, tipo: int) -> list[tuple[str, dict]]:
        return [(ip, m) for ip, m in self.nodos.items()
                if m.get("tipo") == tipo and not m["caido"]]

    def _cargar_umbrales(self) -> str:
        """Conservar la ultima configuracion valida si se edita mal el JSON."""
        error = ""
        try:
            candidatos = config.validar_umbrales(config.load()["umbrales"])
            self._umbrales = candidatos
        except (KeyError, TypeError, ValueError) as exc:
            error = f"Configuracion invalida; se conservan umbrales validos: {exc}"
        if error and error != self._error_config:
            log.error(error)
        self._error_config = error
        return error

    @staticmethod
    def _histeresis(valor: float, activo: bool, encender: float, apagar: float) -> bool:
        if valor >= encender:
            return True
        if valor <= apagar:
            return False
        return activo

    async def _ordenar(self, ip: str, path: str, valor: int, nombre: str,
                       reportado: int | None = None) -> None:
        """Registrar transiciones, reintentar fallos y reponer ordenes tras reset.

        Un ACK confirma que el firmware acepto la orden; no prueba movimiento
        mecanico. Para alarma/extractor reportado debe ser R (demanda remota),
        nunca a/x, que combinan demanda local y remota.
        """
        key = (ip, path)
        anterior = self._ordenes.get(key)
        ahora = time.monotonic()
        cambio = anterior is None or anterior["valor"] != valor
        if anterior and not cambio:
            transcurrido = ahora - anterior["enviado_mono"]
            desajuste = reportado is not None and reportado != valor
            limite = (REINTENTO_ORDEN_SEG if not anterior["ok"] or desajuste
                      else RENOVACION_ORDEN_SEG)
            if transcurrido < limite:
                return
        ok = await coap_put_int(self.ctx, ip, path, valor)
        self._ordenes[key] = {"valor": valor, "ok": ok, "enviado_mono": ahora}
        if ok and (cambio or not anterior["ok"]):
            _registrar_accion(f"{nombre} {'ON' if valor else 'OFF'} aceptada por {ip}")
        elif not ok and (cambio or anterior["ok"]):
            _registrar_accion(f"{nombre} {'ON' if valor else 'OFF'} no confirmada por {ip}", False)

    async def aplicar_logica(self) -> dict[str, bool]:
        """Decidir sobre datos validos; separar demanda, actuacion y fallas."""
        error_config = self._cargar_umbrales()
        u = self._umbrales
        fallos = [error_config] if error_config else []
        if self._error_configuracion_malla:
            fallos.append(self._error_configuracion_malla)
        avisos = []
        ahora = time.monotonic()
        grupos = {tipo: self._buscar_por_tipo(tipo) for tipo in (1, 2, 3)}
        for ip, meta in self.nodos.items():
            tipo = meta["tipo"]
            if meta["caido"]:
                edad = max(0.0, ahora - meta["ultimo_ok_mono"])
                fallos.append(f"Nodo {tipo}: sin comunicacion ({edad:.0f} s)")
            elif meta["datos"].get("f"):
                fallos.append(f"Nodo {tipo}: falla propia del sensor MQ (f=1)")
        for tipo, nodos in grupos.items():
            if sum(m.get("respondio_ultimo_sondeo", True) for _, m in nodos) > 1:
                fallos.append(f"Nodo {tipo}: varias direcciones activas; identidad ambigua")
        tipos_presentes = {m["tipo"] for m in self.nodos.values()}
        for tipo in sorted(self._tipos_vistos - tipos_presentes):
            fallos.append(f"Nodo {tipo}: direccion reasignada; sin telemetria actual")

        validos = {tipo: [m["datos"] for _, m in grupo
                         if not m["datos"]["f"] and m["datos"].get("q", 0) == 0]
                   for tipo, grupo in grupos.items()}
        # Una lectura invalida o un nodo ausente no borra una demanda activa:
        # se necesita nueva telemetria valida para confirmar recuperacion.
        if validos[1]:
            gas = max(d["g"] for d in validos[1])
            self._gas_alerta = gas >= u["gas_alerta"]
            self._condiciones["gas"] = gas >= u["gas_corte"]
        if validos[2]:
            co = max(d["c"] for d in validos[2])
            self._condiciones["co2"] = self._histeresis(
                co, self._condiciones["co2"], u["co_extraccion"],
                u["co_extraccion_apagado"])
        if grupos[2]:
            # f describe el MQ; la temperatura es un canal independiente.
            temp = max(m["datos"]["T"] for _, m in grupos[2])
            self._condiciones["temp2"] = temp >= u["temp_alerta"]
        if validos[3]:
            co = max(d["c"] for d in validos[3])
            self._condiciones["co3"] = self._histeresis(
                co, self._condiciones["co3"], u["co_alarma"], u["co_alarma_apagado"])

        c = self._condiciones
        extraccion = c["co2"] or c["co3"] or c["temp2"]
        # Aviso al pasillo cuando la valvula del Nodo 1 se cierra POR UNA CAUSA
        # vigente (gas en corte o falla de sonda del Nodo 1), no por el simple
        # estado cerrado. La valvula arranca cerrada por seguridad y se mantiene
        # cerrada hasta el rearme manual: ese estado inicial NO debe disparar la
        # evacuacion. Pero un cierre causado por gas o por una sonda en falla si
        # es una emergencia y debe avisar al pasillo, aunque el indice de gas ya
        # no supere el umbral de corte (p. ej. cierre preventivo por sonda).
        nodo1_falla = any(m["datos"].get("f") or m["datos"].get("q", 0)
                          for _, m in grupos[1])
        valvula_cerrada_con_causa = (
            any(m["datos"].get("v") == 1 for _, m in grupos[1])
            and (c["gas"] or nodo1_falla))
        alarma = c["gas"] or extraccion or valvula_cerrada_con_causa
        razones = []
        etiquetas = {
            "gas": "Gas combustible en Nodo 1",
            "co2": "CO en Nodo 2 (histeresis de extraccion)",
            "co3": "CO en Nodo 3 (histeresis de alarma)",
            "temp2": "Temperatura alta en Nodo 2",
        }
        for key, activo in c.items():
            if activo:
                fuente_valida = (bool(grupos[2]) if key == "temp2" else
                                 bool(validos[{"gas": 1, "co2": 2, "co3": 3}[key]]))
                sufijo = "" if fuente_valida else " (conservada: falta lectura valida)"
                razones.append(etiquetas[key] + sufijo)
        if valvula_cerrada_con_causa and not c["gas"]:
            razones.append("Valvula del Nodo 1 cerrada por falla de sonda (aviso al pasillo)")
        if c["gas"] and extraccion:
            avisos.append("Gas y demanda de extraccion simultaneos: el prototipo no "
                          "implementa un enclavamiento global del extractor")

        # Solo liberar inicialmente una orden remota cuando los tres nodos han
        # respondido sanos. Ausencia no crea alarma nueva, pero tampoco autoriza
        # cancelar a ciegas una orden conservada por un firmware tras un reinicio.
        todos_sanos = all(len(grupos[t]) == 1 and bool(validos[t]) for t in (1, 2, 3))
        self._confirmar_estado_reportado()
        for ip, meta in grupos[1]:
            if c["gas"]:
                await self._ordenar(ip, "act/cutoff", 1, "Corte de gas")
                # Un corte vigente invalida cualquier rearme pendiente.
                self._rearme_valvula_solicitado = False
            elif self._rearme_valvula_solicitado:
                # Rearme manual (PUT 0) SOLO por solicitud explicita del panel y
                # sin demanda de corte por gas. El firmware igualmente rechaza el
                # rearme (4.03) si su sonda local esta en falla o el gas supera el
                # umbral de corte; ese resultado se vera en la telemetria (v).
                ok = await coap_put_int(self.ctx, ip, "act/cutoff", 0)
                self._rearme_valvula_solicitado = False
                self._ultimo_rearme = {"t": time.time(), "ok": ok, "ip": ip}
                self._olvidar_ordenes(ip)   # el corte previo deja de estar vigente
                _registrar_accion(
                    f"Rearme/apertura de valvula enviado a {ip}"
                    + ("" if ok else " (sin ACK; el nodo pudo rechazarlo)"),
                    ok=ok)
            # Nunca PUT 0 automatico: la reapertura requiere rearme deliberado.
        for tipo, path, deseado, nombre in (
            (2, "act/extractor", extraccion, "Extractor"),
            (3, "act/alarm", alarma, "Alarma remota"),
        ):
            for ip, meta in grupos[tipo]:
                datos = meta["datos"]
                key = (ip, path)
                anterior = self._ordenes.get(key)
                reportado = datos.get("R")
                if reportado not in (0, 1):
                    reportado = None
                if key not in self._actuadores_vistos:
                    self._actuadores_vistos.add(key)
                    if not todos_sanos and reportado != 0:
                        self._cancelacion_inicial_pendiente.add(key)
                if todos_sanos:
                    self._cancelacion_inicial_pendiente.discard(key)
                # Un ON transitorio propio NO autoriza borrar una demanda
                # heredada cuyo origen sigue desconocido tras el arranque.
                if not deseado and key in self._cancelacion_inicial_pendiente:
                    avisos.append(f"Nodo {tipo}: cancelacion remota inicial pendiente "
                                  "de telemetria sana de los tres nodos")
                    continue
                if not deseado and anterior is None and not todos_sanos:
                    # R=0 ya confirma que no hay demanda remota por liberar.
                    continue
                await self._ordenar(ip, path, int(deseado), nombre, reportado)

        for (ip, path), orden in self._ordenes.items():
            if not orden["ok"]:
                fallos.append(f"Orden {path}={orden['valor']} no confirmada por {ip}")
        alarma_observada = any(m["datos"]["a"] for _, m in grupos[3])
        extractor_observado = any(m["datos"]["x"] for _, m in grupos[2])
        if alarma_observada:
            if any(m["datos"]["f"] for _, m in grupos[3]):
                razones.append("Nodo 3 reporta alarma y falla propia de sonda")
            elif not alarma:
                razones.append("Nodo 3 todavia reporta alarma activa; revisar origen local/remoto")
        self._mesh_state = await asyncio.to_thread(mesh.state)
        mesh_ok = self._mesh_state in ("leader", "router", "child")
        if not mesh_ok:
            fallos.append("Malla Thread no operativa")
        self._informe = {
            "motivos_alarma": razones, "motivos_fallo": fallos,
            "error_configuracion_malla": self._error_configuracion_malla,
            "advertencias": avisos,
            "umbrales_efectivos": dict(self._umbrales),
            "demanda": {"alarma": alarma, "extraccion": extraccion,
                        "corte_gas": c["gas"],
                        "valvula_cerrada_con_causa": valvula_cerrada_con_causa},
        }
        return {
            "SISTEMA": mesh_ok,
            "NODO1_GAS": self._gas_alerta or c["gas"],
            "NODO2_CO": extraccion or extractor_observado,
            "ALARMA": alarma or alarma_observada,
            "FALLO": bool(fallos),
        }

    def publicar_estado(self, leds_estado: dict[str, bool]) -> None:
        ahora = time.monotonic()
        STATE.update(self._informe)
        STATE["mesh_state"] = self._mesh_state
        STATE["updated"] = time.time()
        STATE["updated_monotonic"] = ahora
        STATE["estado_control"] = "operativo"
        STATE["error_control"] = ""
        STATE["leds"] = leds_estado
        STATE["nodos"] = {
            ip: {"tipo": m["tipo"], "datos": dict(m["datos"]), "caido": m["caido"],
                 "ultimo_ok": m["ultimo_ok"],
                 "edad_s": max(0.0, ahora - m["ultimo_ok_mono"]),
                 "fallo_sensor": None if m["caido"] else bool(m["datos"]["f"]),
                 "errores_consecutivos": m["errores_consecutivos"]}
            for ip, m in self.nodos.items()
        }


async def main() -> None:
    leds = LedPanel()
    leds.set("SISTEMA", True)   # arranque: sistema encendido

    # Recuperar la misma malla a partir del archivo privado secrets.json.
    # Sin un secreto valido no se modifica la red que pudiera seguir operativa.
    # Su fallo se conserva visible aunque el bucle CoAP pueda seguir sondeando.
    error_configuracion_malla = ""
    try:
        st = await asyncio.to_thread(mesh.asegurar_malla)
        log.info("Estado de la malla tras asegurarla: %s", st)
    except Exception:
        error_configuracion_malla = (
            "Configuracion de malla no verificada: revise secrets.json y el servicio ot-daemon"
        )
        STATE["error_configuracion_malla"] = error_configuracion_malla
        log.error("%s; se mantiene el sondeo de la red disponible", error_configuracion_malla)

    while True:
        try:
            ctx = await Context.create_client_context()
            break
        except Exception as exc:
            STATE["estado_control"] = "error"
            STATE["error_control"] = f"Cliente CoAP no disponible: {exc}"
            STATE["leds"] = {**STATE["leds"], "FALLO": True}
            log.exception("No se pudo iniciar cliente CoAP; reintento en 5 s")
            leds.set("FALLO", True)
            await asyncio.sleep(5.0)
    central = Central(ctx, leds, error_configuracion_malla)
    global INSTANCIA
    INSTANCIA = central   # publicar para acciones del panel web (rearme, etc.)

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
            STATE["estado_control"] = "error"
            STATE["error_control"] = str(exc)
            STATE["leds"] = {**STATE["leds"], "FALLO": True}
            leds.set("FALLO", True)
            log.exception("Error en ciclo de control: %s", exc)
        tick += 1
        await asyncio.sleep(POLL_SEG)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
