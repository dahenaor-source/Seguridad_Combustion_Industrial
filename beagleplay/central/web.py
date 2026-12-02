"""
Panel web de la central (FastAPI) + arranque del demonio de control.

Un solo proceso: FastAPI sirve el panel y, como tarea de fondo (startup event),
lanza el bucle de control del demonio (central.main_loop). Ambos comparten el
diccionario STATE de central.py, de modo que el panel siempre muestra el ultimo
estado sondeado.

Arranque (via uvicorn / servicio systemd):
    uvicorn web:app --host 0.0.0.0 --port 8080

El panel es intencionalmente simple (HTML autocontenido con auto-refresco) para
no depender de archivos estaticos ni frameworks de frontend.
"""

from __future__ import annotations

import asyncio
import time

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

import central

app = FastAPI(title="Central SCI — Seguridad de Combustion Industrial")

_TIPO_NOMBRE = {
    central.TIPO_TREN_GAS: "Nodo 1 — Tren de gas",
    central.TIPO_HORNO: "Nodo 2 — Horno/Chimenea",
    central.TIPO_PASILLO: "Nodo 3 — Pasillo",
}


@app.on_event("startup")
async def _arrancar_demonio() -> None:
    # Lanza el bucle de control en segundo plano dentro del mismo event loop.
    asyncio.create_task(central.main())


@app.get("/api/estado")
async def api_estado() -> JSONResponse:
    """Estado completo en JSON (para integraciones o depuracion)."""
    return JSONResponse(central.STATE)


@app.get("/", response_class=HTMLResponse)
async def panel() -> str:
    s = central.STATE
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

    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="3">
<title>Central SCI</title>
<style>
 body{{font-family:system-ui,sans-serif;margin:1.5rem;background:#0f1115;color:#e6e6e6}}
 h1{{font-size:1.3rem}} h2{{font-size:1rem;margin-top:1.5rem}}
 table{{border-collapse:collapse;width:100%;margin-top:.5rem}}
 th,td{{border:1px solid #333;padding:.4rem .6rem;text-align:left;font-size:.9rem}}
 th{{background:#1b1e26}}
 .ok{{color:#4ade80}} .bad{{color:#f87171}} .muted{{color:#888}}
 .led{{display:inline-block;padding:.3rem .6rem;margin:.2rem;border-radius:.4rem;font-size:.8rem}}
 .led.on{{background:#b91c1c;color:#fff}} .led.off{{background:#1b1e26;color:#666}}
 .led.on:first-child{{background:#15803d}}
 .pill{{padding:.2rem .5rem;border-radius:.4rem;background:#1b1e26}}
</style></head>
<body>
 <h1>Central SCI — Seguridad de Combustion Industrial</h1>
 <p>Malla Thread: <span class="pill">{s.get('mesh_state','?')}</span>
    &nbsp; Ultima actualizacion: hace {edad:.0f}s</p>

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
