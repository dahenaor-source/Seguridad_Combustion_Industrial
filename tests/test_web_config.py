"""Pruebas de hora, diagnostico y configuracion sin tocar hardware ni red.

    python3 -m unittest discover -s tests -p 'test_web_config.py' -v
"""

import asyncio
import copy
from datetime import datetime
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beagleplay" / "central"))
import config
import central
import web
from fastapi.testclient import TestClient


class Inputs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.campos = {}
        self.etiquetas = []

    def handle_starttag(self, tag, attrs):
        self.etiquetas.append(tag)
        attrs = dict(attrs)
        if tag == "input":
            self.campos[attrs.get("name")] = attrs


class ConfigFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "config.json"
        p = patch.object(config, "CONFIG_PATH", str(self.path))
        p.start()
        self.addCleanup(p.stop)
        self.wifi = MagicMock(return_value=(True, "WiFi simulado"))
        p = patch.object(config, "aplicar_wifi", self.wifi)
        p.start()
        self.addCleanup(p.stop)
        p = patch.object(config, "log", MagicMock())
        p.start()
        self.addCleanup(p.stop)

    def escribir(self, cfg=None):
        cfg = copy.deepcopy(config.DEFAULTS) if cfg is None else cfg
        self.path.write_text(json.dumps(cfg), encoding="utf-8")
        return self.path.read_bytes()


class ConfigTests(ConfigFixture):
    def test_configuracion_antigua_seis_propone_cuatro_sin_escribir(self):
        antes = self.escribir({"configurado": True, "umbrales": {"co_extraccion": 6}})
        with patch.object(config, "save") as save:
            cfg = config.load()
        self.assertEqual(cfg["umbrales"]["co_extraccion"], 6)
        self.assertEqual(cfg["umbrales"]["co_extraccion_apagado"], 4)
        self.assertTrue(any("apagado provisional 4" in s for s in cfg["_avisos_configuracion"]))
        self.assertEqual(self.path.read_bytes(), antes)
        save.assert_not_called()
        self.wifi.assert_not_called()

    def test_apagado_explicito_invalido_no_se_migra(self):
        self.escribir({"configurado": True, "umbrales": {
            "co_extraccion": 6, "co_extraccion_apagado": 12}})
        cfg = config.load()
        self.assertEqual(cfg["umbrales"]["co_extraccion_apagado"], 12)
        with self.assertRaises(ValueError):
            config.validar_umbrales(cfg["umbrales"])

    def test_on_antiguo_no_numerico_no_oculta_configuracion(self):
        antes = self.escribir({"configurado": True,
                               "zonas": {"nodo2": "Zona conservada"},
                               "umbrales": {"co_extraccion": "malo"}})
        cfg = config.load()
        self.assertTrue(cfg["configurado"])
        self.assertEqual(cfg["zonas"]["nodo2"], "Zona conservada")
        self.assertEqual(cfg["umbrales"]["co_extraccion"], "malo")
        with self.assertRaises(ValueError):
            config.validar_umbrales(cfg["umbrales"])
        self.assertEqual(self.path.read_bytes(), antes)

    def test_valores_invalidos_no_sobrescriben_ni_aplican_wifi(self):
        antes = self.escribir()
        casos = [
            {"co_extraccion": "nan"},
            {"co_alarma": "inf"},
            {"gas_alerta": -1},
            {"gas_alerta": 40, "gas_corte": 35},
            {"co_extraccion": 6, "co_extraccion_apagado": 12},
            {"co_alarma": 30, "co_alarma_apagado": 30},
        ]
        for cambios in casos:
            with self.subTest(cambios=cambios), patch.object(config, "save") as save:
                with self.assertRaises(ValueError):
                    config.guardar_configuracion("WiFiLab", "clave-de-prueba",
                                                 {"nodo1": "Cambio no guardado"}, cambios)
                save.assert_not_called()
                self.wifi.assert_not_called()
                self.assertEqual(self.path.read_bytes(), antes)

    def test_password_vacio_mismo_ssid_conserva_clave(self):
        cfg = copy.deepcopy(config.DEFAULTS)
        cfg["wifi"] = {"ssid": "WiFiLab", "passphrase": "clave-ficticia-test"}
        self.escribir(cfg)
        ok, _ = config.guardar_configuracion("WiFiLab", "", {"nodo2": "Nueva zona"}, {})
        self.assertTrue(ok)
        guardado = json.loads(self.path.read_text())
        self.assertEqual(guardado["wifi"]["passphrase"], "clave-ficticia-test")
        self.assertEqual(guardado["zonas"]["nodo2"], "Nueva zona")
        self.wifi.assert_called_once_with("WiFiLab", "clave-ficticia-test")

    def test_guardar_confirma_apagado_propuesto_sin_persistir_avisos(self):
        self.escribir({"configurado": True, "umbrales": {"co_extraccion": 6}})
        config.guardar_configuracion("", "", {}, {})
        guardado = json.loads(self.path.read_text())
        self.assertEqual(guardado["umbrales"]["co_extraccion"], 6)
        self.assertEqual(guardado["umbrales"]["co_extraccion_apagado"], 4)
        self.assertNotIn("_avisos_configuracion", guardado)
        self.assertEqual(config.load()["_avisos_configuracion"], [])
        self.wifi.assert_not_called()


class WebTests(ConfigFixture):
    def setUp(self):
        super().setUp()
        self.escribir()
        self.estado_original = copy.deepcopy(central.STATE)
        self.addCleanup(self.restaurar_estado)
        p = patch.object(web, "_TZ", ZoneInfo("America/Bogota"))
        p.start()
        self.addCleanup(p.stop)
        p = patch.object(web, "ZONA_HORARIA", "America/Bogota")
        p.start()
        self.addCleanup(p.stop)

    def restaurar_estado(self):
        central.STATE.clear()
        central.STATE.update(self.estado_original)

    def cliente(self):
        async def control_sin_hardware():
            await asyncio.Event().wait()

        p = patch.object(central, "main", control_sin_hardware)
        p.start()
        self.addCleanup(p.stop)
        # Si otro camino intenta usar ot-ctl, fallar en vez de ejecutarlo.
        p = patch.object(central.mesh, "_run", side_effect=AssertionError("hardware prohibido en test"))
        p.start()
        self.addCleanup(p.stop)
        return TestClient(web.app)

    def test_hora_utc_se_presenta_bogota_con_fecha_y_offset(self):
        ts = datetime.fromisoformat("2026-12-04T01:24:06+00:00").timestamp()
        self.assertEqual(web._hora_evento(ts), "2026-12-03 20:24:06 -0500")

    def test_captura_distingue_comunicacion_sensor_y_dato_retenido(self):
        n3 = {"tipo": 3, "caido": False, "edad_s": 2,
              "datos": {"t": 3, "c": 2, "a": 1, "f": 1}}
        n1 = {"tipo": 1, "caido": True, "edad_s": 60,
              "datos": {"t": 1, "g": 2, "v": 1, "f": 1}}
        fila3 = web._fila_nodo("fd00::3", n3, 1)
        self.assertIn("RESPONDE", fila3)
        self.assertIn("FALLA REPORTADA", fila3)
        self.assertIn("ultimo valor retenido", fila3)
        self.assertIn("Alarma: ON", fila3)
        fila1 = web._fila_nodo("fd00::1", n1, 1)
        self.assertIn("SIN RESPUESTA", fila1)
        self.assertIn("SIN DATO ACTUAL", fila1)
        self.assertNotIn("FALLA REPORTADA", fila1)
        self.assertIn("dato anterior", fila1)

    def test_formulario_escapa_ssid_y_las_tres_zonas(self):
        cfg = copy.deepcopy(config.DEFAULTS)
        payload = '\"><script>alert("prueba")</script><input name="extra" value="'
        cfg["wifi"]["ssid"] = payload
        for key in cfg["zonas"]:
            cfg["zonas"][key] = payload
        texto = web._form_html(cfg, "<img src=x onerror=alert(1)>")
        parser = Inputs()
        parser.feed(texto)
        self.assertNotIn("script", parser.etiquetas)
        self.assertNotIn("img", parser.etiquetas)
        self.assertNotIn("extra", parser.campos)
        for name in ("ssid", "zona_nodo1", "zona_nodo2", "zona_nodo3"):
            self.assertEqual(parser.campos[name]["value"], payload)

    def test_panel_escapa_eventos_y_zonas(self):
        cfg = copy.deepcopy(config.DEFAULTS)
        for key in cfg["zonas"]:
            cfg["zonas"][key] = "<script>alert(1)</script>"
        central.STATE.update(nodos={}, acciones=[{"t": 1, "msg": "<img src=x onerror=alert(1)>"}],
                             motivos_alarma=["<script>falso</script>"], motivos_fallo=[],
                             advertencias=[], error_control="")
        texto = web._panel_html(cfg)
        parser = Inputs()
        parser.feed(texto)
        self.assertNotIn("script", parser.etiquetas)
        self.assertNotIn("img", parser.etiquetas)
        self.assertIn("&lt;script&gt;", texto)
        self.assertIn("&lt;img", texto)

    def test_panel_muestra_umbrales_efectivos_ante_configuracion_invalida(self):
        cfg = copy.deepcopy(config.DEFAULTS)
        cfg["umbrales"].update(co_extraccion=6, co_extraccion_apagado=12)
        efectivos = copy.deepcopy(config.DEFAULTS["umbrales"])
        efectivos.update(co_extraccion=6, co_extraccion_apagado=4)
        central.STATE.update(
            umbrales_efectivos=efectivos, nodos={}, acciones=[],
            motivos_alarma=[], motivos_fallo=["Configuracion invalida; se conservan umbrales validos"],
            advertencias=[], error_control="")
        texto = web._panel_html(cfg)
        self.assertIn("CO N2 ON/OFF=6/4", texto)
        self.assertNotIn("CO N2 ON/OFF=6/12", texto)
        self.assertIn("Configuracion invalida", texto)

    def test_post_valido_redirige_al_panel_con_303(self):
        with self.cliente() as client:
            response = client.post("/configurar", data={
                "zona_nodo2": "Zona de ensayo", "co_extraccion": "6",
                "co_extraccion_apagado": "4",
            }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/")
        guardado = json.loads(self.path.read_text())
        self.assertTrue(guardado["configurado"])
        self.assertEqual(guardado["umbrales"]["co_extraccion"], 6)
        self.wifi.assert_not_called()

    def test_post_invalido_422_no_cambia_archivo_ni_wifi(self):
        antes = self.path.read_bytes()
        with self.cliente() as client:
            response = client.post("/configurar", data={
                "ssid": "WiFiLab", "passphrase": "clave-ficticia",
                "co_extraccion": "6", "co_extraccion_apagado": "12",
            }, follow_redirects=False)
        self.assertEqual(response.status_code, 422)
        self.assertIn("No se guardo", response.text)
        self.assertEqual(self.path.read_bytes(), antes)
        self.wifi.assert_not_called()


if __name__ == "__main__":
    unittest.main()
