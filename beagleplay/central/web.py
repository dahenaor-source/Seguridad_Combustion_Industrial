"""
Panel web de la central (FastAPI) + portal de configuracion (bring-up / RF-01)
+ arranque del demonio de control.

Un solo proceso: FastAPI sirve la web y, como tarea de fondo, lanza el bucle de
control (central.main). Comparten el STATE de central.py.

Dos modos segun config.json:
  - SIN configurar  -> la raiz "/" muestra el FORMULARIO de configuracion
                       (WiFi + nombres de zona + umbrales). RF-01 bring-up.
  - Configurado     -> la raiz "/" muestra el PANEL de estado normal.

Endpoints:
  GET  /             panel o formulario segun el estado de configuracion
  POST /configurar   guarda WiFi + zonas + umbrales y aplica la red
  GET  /config       formulario de configuracion (reconfigurar aunque ya este listo)
  GET  /api/estado   estado completo en JSON

Arranque:  uvicorn web:app --host 0.0.0.0 --port 8080
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from contextlib import suppress
from datetime import datetime, timezone
from html import escape
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

import central
import config

app = FastAPI(title="NexoGas — Seguridad de Combustion Industrial")
log = logging.getLogger("central.web")
REVISION_PANEL = "diagnostico-nodos-r2-thread"
ZONA_HORARIA = os.environ.get("SCI_TIMEZONE", "America/Bogota")
try:
    _TZ = ZoneInfo(ZONA_HORARIA)
except ZoneInfoNotFoundError:
    log.error("Zona %s no disponible; mostrar UTC y revisar tzdata", ZONA_HORARIA)
    ZONA_HORARIA = "UTC"
    _TZ = timezone.utc
_control_task: asyncio.Task | None = None

_TIPO_NOMBRE = {
    central.TIPO_TREN_GAS: "Nodo 1 — Tren de gas",
    central.TIPO_HORNO: "Nodo 2 — Horno/Chimenea",
    central.TIPO_PASILLO: "Nodo 3 — Pasillo",
}

_CSS = """
 body{font-family:system-ui,sans-serif;margin:1.5rem;background:#0f1115;color:#e6e6e6}
 h1{font-size:1.3rem} h2{font-size:1rem;margin-top:1.4rem}
 table{border-collapse:collapse;width:100%;margin-top:.5rem}
 th,td{border:1px solid #333;padding:.4rem .6rem;text-align:left;font-size:.9rem}
 th{background:#1b1e26}
 .ok{color:#4ade80} .bad{color:#f87171} .muted{color:#888}
 .warn{color:#fbbf24} .notice{padding:.8rem;border:1px solid #555;border-radius:.5rem}
 .table-wrap{overflow-x:auto} td{vertical-align:top} small{font-size:.8rem}
 .led{display:inline-block;padding:.3rem .6rem;margin:.2rem;border-radius:.4rem;font-size:.8rem}
 .led.on{background:#b91c1c;color:#fff} .led.off{background:#1b1e26;color:#666}
 .led.on:first-child{background:#15803d}
 .pill{padding:.2rem .5rem;border-radius:.4rem;background:#1b1e26}
 label{display:block;margin:.6rem 0 .2rem;font-size:.85rem;color:#bbb}
 input{width:100%;max-width:22rem;padding:.4rem;background:#1b1e26;border:1px solid #333;
       color:#e6e6e6;border-radius:.3rem}
 fieldset{border:1px solid #333;border-radius:.5rem;margin:1rem 0;padding:1rem}
 legend{color:#9ca3af;padding:0 .4rem}
 button{margin-top:1rem;padding:.6rem 1.2rem;background:#2563eb;color:#fff;border:0;
        border-radius:.4rem;font-size:.95rem;cursor:pointer}
 a{color:#60a5fa}
"""


@app.on_event("startup")
async def _arrancar_demonio() -> None:
    global _control_task
    _control_task = asyncio.create_task(central.main(), name="control-central-sci")
    _control_task.add_done_callback(_control_terminado)


def _control_terminado(task: asyncio.Task) -> None:
    if task.cancelled():
        return
    error = task.exception()
    mensaje = str(error) if error else "El bucle de control termino inesperadamente"
    central.STATE["estado_control"] = "error"
    central.STATE["error_control"] = mensaje
    central.STATE.setdefault("leds", {})["FALLO"] = True
    log.error("Control detenido: %s", mensaje)


@app.on_event("shutdown")
async def _detener_demonio() -> None:
    if _control_task is not None:
        _control_task.cancel()
        with suppress(asyncio.CancelledError):
            await _control_task


@app.get("/api/estado")
async def api_estado() -> JSONResponse:
    return JSONResponse({**central.STATE,
                         "revision_panel": REVISION_PANEL,
                         "zona_horaria": ZONA_HORARIA,
                         "hora_servidor": datetime.now(_TZ).isoformat()})


@app.post("/api/valvula/rearmar")
async def api_rearmar_valvula() -> JSONResponse:
    """Rearme/apertura manual de la valvula del Nodo 1 (RF-12).

    No hay reapertura automatica: abrir la valvula es un acto deliberado del
    operador. Este endpoint solo SOLICITA el rearme; el envio real (PUT
    /act/cutoff 0) lo hace el ciclo de control, y el nodo puede rechazarlo
    (4.03) si aun hay condicion de peligro. El resultado efectivo se ve luego
    en la telemetria (v=0) del Nodo 1.
    """
    ctrl = central.INSTANCIA
    if ctrl is None:
        return JSONResponse(
            {"ok": False, "mensaje": "El controlador aun no esta listo"},
            status_code=503)
    resultado = ctrl.solicitar_rearme_valvula()
    return JSONResponse(resultado, status_code=200 if resultado["ok"] else 409)


def _form_html(cfg: dict, mensaje: str = "") -> str:
    u = {k: escape(str(v), quote=True) for k, v in cfg["umbrales"].items()}
    z = {k: escape(str(v), quote=True) for k, v in cfg["zonas"].items()}
    w = cfg["wifi"]
    aviso = f"<p class='notice'>{escape(mensaje)}</p>" if mensaje else ""
    aviso += _lista_html(cfg.get("_avisos_configuracion", []), "warn")
    primera_vez = not cfg.get("configurado", False)
    titulo = ("Configuracion inicial (bring-up)" if primera_vez
              else "Reconfigurar central")
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Configurar — NexoGas</title><style>{_CSS}</style></head><body>
 <h1>NexoGas — {titulo}</h1>
 {aviso}
 <form method="post" action="/configurar">
  <fieldset><legend>Red WiFi (para el cambio de sitio)</legend>
   <label>Nombre de la red (SSID)</label>
   <input name="ssid" value="{escape(str(w['ssid']), quote=True)}" placeholder="Mi_WiFi">
   <label>Contrasena</label>
   <input name="passphrase" type="password" placeholder="(dejar vacio = sin cambiar)">
  </fieldset>

  <fieldset><legend>Nombres de zona</legend>
   <label>Nodo 1</label><input name="zona_nodo1" value="{z['nodo1']}">
   <label>Nodo 2</label><input name="zona_nodo2" value="{z['nodo2']}">
   <label>Nodo 3</label><input name="zona_nodo3" value="{z['nodo3']}">
  </fieldset>

  <fieldset><legend>Umbrales de la central (indices 0–100; temperatura en °C)</legend>
   <p class="muted">Estos ajustes gobiernan las ordenes remotas. Cada nodo conserva
   sus protecciones locales. El apagado debe ser menor que el encendido.</p>
   <label>Nodo 1 — alerta de gas</label><input name="gas_alerta" value="{u['gas_alerta']}">
   <label>Nodo 1 — corte de gas</label><input name="gas_corte" value="{u['gas_corte']}">
   <label>Nodo 2 — CO para extraccion</label><input name="co_extraccion" value="{u['co_extraccion']}">
   <label>Nodo 2 — CO para liberar extraccion remota</label><input name="co_extraccion_apagado" value="{u['co_extraccion_apagado']}">
   <label>Nodo 2 — temperatura de alerta (°C)</label><input name="temp_alerta" value="{u['temp_alerta']}">
   <label>Nodo 3 — CO para alarma</label><input name="co_alarma" value="{u['co_alarma']}">
   <label>Nodo 3 — CO para liberar alarma remota</label><input name="co_alarma_apagado" value="{u['co_alarma_apagado']}">
  </fieldset>

  <button type="submit">Guardar y aplicar</button>
 </form>
 <p><a href="/">Volver al panel</a></p>
 <p class="muted">Al guardar con un SSID nuevo, la central intentara conectarse a esa
   red (puede perder esta conexion unos segundos). Prototipo academico.</p>
</body></html>"""


@app.get("/config", response_class=HTMLResponse)
async def form_config() -> str:
    return _form_html(config.load())


@app.post("/configurar")
async def configurar(
    ssid: str = Form(""),
    passphrase: str = Form(""),
    zona_nodo1: str = Form(""),
    zona_nodo2: str = Form(""),
    zona_nodo3: str = Form(""),
    gas_alerta: str = Form(""),
    gas_corte: str = Form(""),
    co_extraccion: str = Form(""),
    co_extraccion_apagado: str = Form(""),
    temp_alerta: str = Form(""),
    co_alarma: str = Form(""),
    co_alarma_apagado: str = Form(""),
):
    zonas = {"nodo1": zona_nodo1, "nodo2": zona_nodo2, "nodo3": zona_nodo3}
    umbrales = {
        "gas_alerta": gas_alerta, "gas_corte": gas_corte,
        "co_extraccion": co_extraccion, "temp_alerta": temp_alerta,
        "co_alarma": co_alarma,
        "co_extraccion_apagado": co_extraccion_apagado,
        "co_alarma_apagado": co_alarma_apagado,
    }
    try:
        ok, msg = await asyncio.to_thread(
            config.guardar_configuracion, ssid, passphrase, zonas, umbrales, True
        )
    except ValueError as exc:
        return HTMLResponse(_form_html(config.load(), f"No se guardo: {exc}"),
                            status_code=422)
    if ok:
        return RedirectResponse(url="/", status_code=303)
    estado = "Configuracion guardada. " + (msg if ok else f"WiFi: {msg}")
    return HTMLResponse(_form_html(config.load(), estado))


@app.get("/", response_class=HTMLResponse)
async def raiz() -> str:
    cfg = config.load()
    if not cfg.get("configurado", False):
        # Modo bring-up: mostrar el formulario de configuracion.
        return _form_html(cfg)
    return _panel_html(cfg)


def _lista_html(elementos: list, clase: str = "") -> str:
    if not elementos:
        return ""
    return f"<ul class='{clase}'>" + "".join(
        f"<li>{escape(str(item))}</li>" for item in elementos
    ) + "</ul>"


def _hora_evento(ts: float) -> str:
    """La zona de presentacion no cambia el instante UTC del evento."""
    return datetime.fromtimestamp(ts, _TZ).strftime("%Y-%m-%d %H:%M:%S %z")


def _edad_estado(s: dict) -> float | None:
    mono = s.get("updated_monotonic", 0)
    if mono:
        return max(0.0, time.monotonic() - mono)
    if s.get("updated", 0):
        return max(0.0, time.time() - s["updated"])
    return None


_CALIDAD_ADC = {
    0: "muestra valida", 1: "error de lectura ADC",
    2: "sin conversion calibrada", 3: "tension inferior al minimo",
    4: "tension superior al maximo", 5: "sin primera muestra",
}


def _salida_texto(tipo: int | None, d: dict) -> str:
    clave, titulo = {1: ("v", "Corte"), 2: ("x", "Extractor"),
                     3: ("a", "Alarma")}.get(tipo, ("", "Salida"))
    estado = d.get(clave)
    if estado not in (0, 1):
        return "Sin dato de salida"
    texto = f"{titulo}: {'ON' if estado else 'OFF'}"
    if "l" in d and "R" in d:
        local, remota = d["l"], d["R"]
        if local and remota:
            origen = "lo piden el propio nodo y la central"
        elif local:
            origen = "lo pide el propio nodo (detección en su zona)"
        elif remota:
            origen = "lo ordena la central"
        else:
            origen = "sin demanda activa"
        texto += f" — {origen}"
    elif tipo == 3 and d.get("f") and estado:
        texto += " — la falla del sensor mantiene la alarma por precaución"
    return texto


def _fila_nodo(ip: str, n: dict, edad_panel: float | None) -> str:
    tipo = n.get("tipo")
    nombre = _TIPO_NOMBRE.get(tipo, f"Nodo tipo {tipo}")
    d = n.get("datos", {})
    caido = n.get("caido", True)
    fallo = bool(d.get("f", False))
    q = d.get("q")
    # q identifica la muestra actual; f puede esperar varias muestras en N1/N2.
    muestra_invalida = fallo or q not in (None, 0)
    enlace = "SIN RESPUESTA" if caido else "RESPONDE"
    sensor = ("SIN DATO ACTUAL" if caido else
              "FALLA REPORTADA" if fallo else
              "MUESTRA INVALIDA" if muestra_invalida else "LECTURA VALIDA")
    clave = "g" if tipo == 1 else "c"
    indice = d.get(clave)
    lectura = (f"Indice {'gas' if tipo == 1 else 'CO'}: {indice} / 100"
               if indice is not None else "Sin lectura")
    if caido or muestra_invalida:
        lectura += " — ultimo valor retenido; no representa una lectura actual valida"
    if tipo == 2 and "T" in d:
        lectura += f"; temperatura reportada={d['T']} °C"
    diagnostico = []
    if "m" in d:
        diagnostico.append(f"ADC={d['m']} mV" if d["m"] >= 0 else "ADC: sin mV validos")
    if q is not None:
        diagnostico.append(_CALIDAD_ADC.get(q, f"calidad desconocida ({q})"))
    if not diagnostico:
        diagnostico.append("Firmware sin diagnostico electrico")
    edad = n.get("edad_s")
    if edad is not None:
        edad += edad_panel or 0
        diagnostico.append(f"ultima respuesta hace {edad:.1f} s")
    return (
        f"<tr><td>{escape(nombre)}</td>"
        f"<td class='{'bad' if caido else 'ok'}'>{enlace}</td>"
        f"<td class='{'bad' if caido or muestra_invalida else 'ok'}'>{sensor}</td>"
        f"<td>{escape(lectura)}<br><small>{escape('; '.join(diagnostico))}</small></td>"
        f"<td>{escape(_salida_texto(tipo, d))}"
        f"{' — dato anterior' if caido else ''}</td></tr>"
    )


def _control_valvula_html(s: dict) -> str:
    """Boton de rearme/apertura de la valvula del Nodo 1 (RF-12).

    La valvula arranca cerrada y no se reabre sola; este boton envia un rearme
    manual (PUT /act/cutoff 0) que el nodo puede rechazar si hay peligro vigente.
    """
    nodo1 = next((n for n in s.get("nodos", {}).values() if n.get("tipo") == 1),
                 None)
    if nodo1 is None:
        return ("<p class='muted'>Nodo 1 (tren de gas) no presente en la malla; "
                "el rearme de valvula estara disponible cuando se conecte.</p>")
    d = nodo1.get("datos", {})
    caido = nodo1.get("caido", True)
    v = d.get("v")
    peligro = bool(d.get("f")) or (d.get("g") is not None
                                   and d.get("g", 0) >= (
                                       s.get("umbrales_efectivos", {})
                                       .get("gas_corte", 35)))
    if v == 1:
        estado = "<span class='led on'>VALVULA CERRADA</span>"
    elif v == 0:
        estado = "<span class='led off'>VALVULA ABIERTA</span>"
    else:
        estado = "<span class='muted'>estado de valvula desconocido</span>"
    nota = ""
    if caido:
        nota = ("<p class='warn'>El Nodo 1 no responde; el rearme no surtira "
                "efecto hasta que vuelva a la malla.</p>")
    elif v == 1 and peligro:
        nota = ("<p class='warn'>Hay condicion de peligro vigente (sonda en falla "
                "o gas sobre el corte). El nodo rechazara el rearme hasta que la "
                "zona sea segura.</p>")
    boton_dis = " disabled" if caido else ""
    return f"""
 <p>Valvula del Nodo 1: {estado}</p>
 {nota}
 <p class="muted">La valvula arranca cerrada y no se reabre automaticamente.
 Pulse el boton solo tras verificar que la zona es segura; el nodo mantiene su
 propia proteccion y puede rechazar la apertura.</p>
 <button id="btn-rearme"{boton_dis}
   onclick="rearmarValvula()">Rearmar / Abrir valvula del Nodo 1</button>
 <span id="rearme-msg" class="muted"></span>
 <script>
 async function rearmarValvula() {{
   var b = document.getElementById('btn-rearme');
   var m = document.getElementById('rearme-msg');
   b.disabled = true; m.textContent = ' Enviando solicitud...';
   try {{
     var r = await fetch('/api/valvula/rearmar', {{method: 'POST'}});
     var j = await r.json();
     m.textContent = ' ' + (j.mensaje || (j.ok ? 'Solicitado' : 'No se pudo'));
   }} catch (e) {{
     m.textContent = ' Error de red al solicitar el rearme';
   }}
   setTimeout(function(){{ b.disabled = false; }}, 4000);
 }}
 </script>"""


def _panel_html(cfg: dict) -> str:
    s = central.STATE
    z = cfg["zonas"]
    edad = _edad_estado(s)
    edad_texto = "sin primera actualizacion" if edad is None else f"hace {edad:.0f} s"
    filas = [_fila_nodo(ip, n, edad) for ip, n in s.get("nodos", {}).items()]
    if not filas:
        filas.append("<tr><td colspan='5' class='muted'>Sin nodos en la malla todavia.</td></tr>")

    leds = s.get("leds", {})
    chips = "".join(
        f"<span class='led {'on' if on else 'off'}'>{escape(nombre)}</span>"
        for nombre, on in leds.items()
    )
    acciones = "".join(
        f"<li>{_hora_evento(a['t'])} — {escape(str(a['msg']))}</li>"
        for a in s.get("acciones", [])
    ) or "<li class='muted'>Sin acciones registradas.</li>"
    motivos = (_lista_html(s.get("motivos_alarma", []), "warn") +
               _lista_html(s.get("motivos_fallo", []), "bad") +
               _lista_html(s.get("advertencias", []), "warn") +
               _lista_html(cfg.get("_avisos_configuracion", []), "warn"))
    error = s.get("error_control", "")
    if error:
        motivos += f"<p class='bad'>Control: {escape(str(error))}</p>"
    if edad is not None and edad > 20:
        motivos += "<p class='warn'>El estado lleva mas de 20 s sin actualizarse. Revise el servicio.</p>"
    umbrales_activos = s.get("umbrales_efectivos") or cfg["umbrales"]
    u = {k: escape(str(v)) for k, v in umbrales_activos.items()}
    texto_umbrales = ("Umbrales efectivos de la central" if s.get("umbrales_efectivos")
                      else "Ajustes guardados; control aun sin confirmar")

    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="3">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NexoGas</title><style>{_CSS}</style></head><body>
 <h1>NexoGas — Seguridad de Combustion Industrial</h1>
 <p>Malla Thread: <span class="pill">{escape(str(s.get('mesh_state','?')))}</span>
    &nbsp; Ultima actualizacion: {edad_texto}
    &nbsp; <a href="/config">Reconfigurar</a></p>

 <p>Hora del servidor: {_hora_evento(time.time())} · zona {escape(ZONA_HORARIA)}.
    Control: {escape(str(s.get('estado_control', 'iniciando')))}.</p>
 <h2>Zonas: N1 «{escape(str(z['nodo1']))}» · N2 «{escape(str(z['nodo2']))}» · N3 «{escape(str(z['nodo3']))}»</h2>

 <h2>LEDs de estado</h2>
 <div>{chips or "<span class='muted'>sin datos</span>"}</div>
 {motivos}
 <p class="muted">{texto_umbrales}: gas alerta/corte={u['gas_alerta']}/{u['gas_corte']};
 CO N2 ON/OFF={u['co_extraccion']}/{u['co_extraccion_apagado']};
 temperatura={u['temp_alerta']} °C; CO N3 ON/OFF={u['co_alarma']}/{u['co_alarma_apagado']}.</p>

 <h2>Nodos</h2>
 <div class="table-wrap"><table>
  <tr><th>Nodo</th><th>Comunicacion</th><th>Sensor</th><th>Lecturas y diagnostico</th><th>Salida logica</th></tr>
  {''.join(filas)}
 </table></div>
 <p class="muted">ON/OFF indica lo que reporta el firmware. No confirma el movimiento
 del ventilador ni la conmutacion fisica del rele. Un nodo sin respuesta muestra datos anteriores.</p>

 <h2>Control del operador</h2>
 {_control_valvula_html(s)}

 <h2>Ultimas ordenes y respuestas CoAP · {escape(ZONA_HORARIA)}</h2>
 <ul>{acciones}</ul>

 <p class="muted">Indices de gas/CO 0–100 (no ppm). Prototipo academico.
 Version del panel: {REVISION_PANEL}.</p>
</body></html>"""
