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
import time

from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

import central
import config

app = FastAPI(title="Central SCI — Seguridad de Combustion Industrial")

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
    asyncio.create_task(central.main())


@app.get("/api/estado")
async def api_estado() -> JSONResponse:
    return JSONResponse(central.STATE)


def _form_html(cfg: dict, mensaje: str = "") -> str:
    u = cfg["umbrales"]
    z = cfg["zonas"]
    w = cfg["wifi"]
    aviso = f"<p class='ok'>{mensaje}</p>" if mensaje else ""
    primera_vez = not cfg.get("configurado", False)
    titulo = ("Configuracion inicial (bring-up)" if primera_vez
              else "Reconfigurar central")
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Configurar — Central SCI</title><style>{_CSS}</style></head><body>
 <h1>Central SCI — {titulo}</h1>
 {aviso}
 <form method="post" action="/configurar">
  <fieldset><legend>Red WiFi (para el cambio de sitio)</legend>
   <label>Nombre de la red (SSID)</label>
   <input name="ssid" value="{w['ssid']}" placeholder="Mi_WiFi">
   <label>Contrasena</label>
   <input name="passphrase" type="password" placeholder="(dejar vacio = sin cambiar)">
  </fieldset>

  <fieldset><legend>Nombres de zona</legend>
   <label>Nodo 1</label><input name="zona_nodo1" value="{z['nodo1']}">
   <label>Nodo 2</label><input name="zona_nodo2" value="{z['nodo2']}">
   <label>Nodo 3</label><input name="zona_nodo3" value="{z['nodo3']}">
  </fieldset>

  <fieldset><legend>Umbrales (indices 0–100; temperatura en °C)</legend>
   <label>Nodo 1 — alerta de gas</label><input name="gas_alerta" value="{u['gas_alerta']}">
   <label>Nodo 1 — corte de gas</label><input name="gas_corte" value="{u['gas_corte']}">
   <label>Nodo 2 — CO para extraccion</label><input name="co_extraccion" value="{u['co_extraccion']}">
   <label>Nodo 2 — temperatura de alerta (°C)</label><input name="temp_alerta" value="{u['temp_alerta']}">
   <label>Nodo 3 — CO para alarma</label><input name="co_alarma" value="{u['co_alarma']}">
  </fieldset>

  <button type="submit">Guardar y aplicar</button>
 </form>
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
    temp_alerta: str = Form(""),
    co_alarma: str = Form(""),
):
    zonas = {"nodo1": zona_nodo1, "nodo2": zona_nodo2, "nodo3": zona_nodo3}
    umbrales = {
        "gas_alerta": gas_alerta, "gas_corte": gas_corte,
        "co_extraccion": co_extraccion, "temp_alerta": temp_alerta,
        "co_alarma": co_alarma,
    }
    ok, msg = await asyncio.to_thread(
        config.guardar_configuracion, ssid, passphrase, zonas, umbrales, True
    )
    estado = "Configuracion guardada. " + (msg if ok else f"WiFi: {msg}")
    return HTMLResponse(_form_html(config.load(), estado))


@app.get("/", response_class=HTMLResponse)
async def raiz() -> str:
    cfg = config.load()
    if not cfg.get("configurado", False):
        # Modo bring-up: mostrar el formulario de configuracion.
        return _form_html(cfg)
    return _panel_html(cfg)


def _panel_html(cfg: dict) -> str:
    s = central.STATE
    z = cfg["zonas"]
    edad = time.time() - s.get("updated", 0)
    filas = []
    for ip, n in s.get("nodos", {}).items():
        nombre = _TIPO_NOMBRE.get(n.get("tipo"), f"Nodo tipo {n.get('tipo')}")
        estado = "CAIDO" if n["caido"] else "OK"
        datos = ", ".join(f"{k}={v}" for k, v in n["datos"].items()) or "—"
        filas.append(
            f"<tr><td>{nombre}</td><td>{ip}</td>"
            f"<td class='{'bad' if n['caido'] else 'ok'}'>{estado}</td>"
            f"<td>{datos}</td></tr>"
        )
    if not filas:
        filas.append("<tr><td colspan='4' class='muted'>Sin nodos en la malla todavia.</td></tr>")

    leds = s.get("leds", {})
    chips = "".join(
        f"<span class='led {'on' if on else 'off'}'>{nombre}</span>"
        for nombre, on in leds.items()
    )
    acciones = "".join(
        f"<li>{time.strftime('%H:%M:%S', time.localtime(a['t']))} — {a['msg']}</li>"
        for a in s.get("acciones", [])
    ) or "<li class='muted'>Sin acciones registradas.</li>"

    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="3">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Central SCI</title><style>{_CSS}</style></head><body>
 <h1>Central SCI — Seguridad de Combustion Industrial</h1>
 <p>Malla Thread: <span class="pill">{s.get('mesh_state','?')}</span>
    &nbsp; Ultima actualizacion: hace {edad:.0f}s
    &nbsp; <a href="/config">Reconfigurar</a></p>

 <h2>Zonas: N1 «{z['nodo1']}» · N2 «{z['nodo2']}» · N3 «{z['nodo3']}»</h2>

 <h2>LEDs de estado</h2>
 <div>{chips or "<span class='muted'>sin datos</span>"}</div>

 <h2>Nodos</h2>
 <table>
  <tr><th>Nodo</th><th>IPv6</th><th>Estado</th><th>Telemetria</th></tr>
  {''.join(filas)}
 </table>

 <h2>Ultimas acciones de seguridad</h2>
 <ul>{acciones}</ul>

 <p class="muted">Indices de gas/CO 0–100 (no ppm). Prototipo academico.</p>
</body></html>"""
