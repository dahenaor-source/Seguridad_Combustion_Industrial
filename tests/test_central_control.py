"""Regresiones de control sin radio, GPIO, systemd ni red real.

Ejecutar con Python que tenga aiocoap y cbor2:
    python3 -m unittest discover -s tests -p 'test_central_control.py' -v
"""

import asyncio
import copy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beagleplay" / "central"))
import central


def muestra(tipo, **cambios):
    datos = {
        1: {"t": 1, "g": 2, "v": 1, "f": 0},
        2: {"t": 2, "c": 1, "T": 24, "h": 0, "x": 0, "f": 0},
        3: {"t": 3, "c": 2, "a": 0, "f": 0},
    }[tipo]
    datos.update(cambios)
    return datos


class ControlTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.mono = 1000.0
        self.civil = 1700000000.0
        self.cfg = copy.deepcopy(central.config.DEFAULTS)
        self.patches = [
            patch.object(central, "time", SimpleNamespace(
                monotonic=lambda: self.mono, time=lambda: self.civil)),
            patch.object(central.config, "load", side_effect=lambda: self.cfg),
            patch.object(central.mesh, "state", return_value="router"),
            patch.object(central, "log", MagicMock()),
        ]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)
        self.put = AsyncMock(return_value=True)
        p = patch.object(central, "coap_put_int", self.put)
        p.start()
        self.addCleanup(p.stop)
        central.STATE["acciones"] = []
        self.control = central.Central(object(), object())

    def poner(self, tipo, *, ip=None, caido=False, **datos):
        ip = ip or f"fd00::{tipo}"
        self.control.nodos[ip] = {
            "tipo": tipo, "datos": muestra(tipo, **datos),
            "ultimo_ok": self.civil, "ultimo_ok_mono": self.mono,
            "caido": caido, "errores_consecutivos": 0,
            "respondio_ultimo_sondeo": not caido,
        }
        self.control._tipos_vistos.add(tipo)
        return self.control.nodos[ip]

    def tres_sanos(self):
        for tipo in (1, 2, 3):
            self.poner(tipo)

    def ordenes(self, path):
        return [c.args[3] for c in self.put.await_args_list if c.args[2] == path]

    async def test_captura_falla_local_no_equivale_a_co_alto(self):
        self.poner(1, caido=True, f=1)
        self.poner(2)
        self.poner(3, a=1, f=1, R=0, l=1)
        leds = await self.control.aplicar_logica()
        self.control.publicar_estado(leds)
        self.assertTrue(leds["ALARMA"])
        self.assertTrue(leds["FALLO"])
        self.assertFalse(central.STATE["demanda"]["alarma"])
        self.assertIn("Nodo 3: falla propia del sensor MQ (f=1)", central.STATE["motivos_fallo"])
        self.assertIsNone(central.STATE["nodos"]["fd00::1"]["fallo_sensor"])
        self.assertEqual(self.put.await_count, 0)

    async def test_co2_activa_alarma_led_y_extractor_y_libera_con_histeresis(self):
        self.tres_sanos()
        self.control.nodos["fd00::2"]["datos"]["c"] = 20
        leds = await self.control.aplicar_logica()
        self.assertTrue(leds["ALARMA"])
        self.assertEqual(self.ordenes("act/extractor"), [1])
        self.assertEqual(self.ordenes("act/alarm"), [1])
        # 15 queda entre ON18 y OFF12: no alternar ordenes ni llenar el historial.
        self.control.nodos["fd00::2"]["datos"]["c"] = 15
        self.mono += 3
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/alarm"), [1])
        self.control.nodos["fd00::2"]["datos"]["c"] = 12
        self.mono += 3
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/extractor"), [1, 0])
        self.assertEqual(self.ordenes("act/alarm"), [1, 0])

    async def test_umbral_configurado_seis_y_apagado_cuatro(self):
        self.cfg["umbrales"].update(co_extraccion=6, co_extraccion_apagado=4)
        self.tres_sanos()
        self.control.nodos["fd00::2"]["datos"]["c"] = 7
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/extractor"), [1])
        self.control.nodos["fd00::2"]["datos"]["c"] = 5
        self.mono += 3
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/extractor"), [1])
        self.control.nodos["fd00::2"]["datos"]["c"] = 4
        self.mono += 3
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/extractor"), [1, 0])

    async def test_umbral_invalido_no_sustituye_ultimo_valido(self):
        self.cfg["umbrales"].update(co_extraccion=6, co_extraccion_apagado=4)
        self.tres_sanos()
        await self.control.aplicar_logica()
        self.cfg["umbrales"]["co_extraccion_apagado"] = 12
        leds = await self.control.aplicar_logica()
        self.assertTrue(leds["FALLO"])
        self.assertEqual(self.control._umbrales["co_extraccion"], 6)
        self.assertEqual(self.control._umbrales["co_extraccion_apagado"], 4)
        self.assertIn("Configuracion invalida", self.control._informe["motivos_fallo"][0])
        self.control.publicar_estado(leds)
        self.assertEqual(central.STATE["umbrales_efectivos"]["co_extraccion"], 6)
        self.assertEqual(central.STATE["umbrales_efectivos"]["co_extraccion_apagado"], 4)

    async def test_alarma_local_no_provoca_spam_de_off(self):
        self.tres_sanos()
        await self.control.aplicar_logica()  # sincronizacion remota inicial OFF
        self.control.nodos["fd00::3"]["datos"].update(a=1, f=1, R=0, l=1)
        self.mono += 3
        await self.control.aplicar_logica()
        self.mono += 3
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/alarm"), [0])
        self.assertTrue(self.control._informe["motivos_alarma"])

    async def test_error_config_malla_permanece_visible_con_red_operativa(self):
        self.tres_sanos()
        self.control._error_configuracion_malla = "Configuracion de malla no verificada"
        leds = await self.control.aplicar_logica()
        self.control.publicar_estado(leds)
        self.assertTrue(leds["SISTEMA"])
        self.assertTrue(leds["FALLO"])
        self.assertEqual(central.STATE["error_configuracion_malla"],
                         "Configuracion de malla no verificada")
        self.assertIn("Configuracion de malla no verificada", central.STATE["motivos_fallo"])

    async def test_off_inicial_pendiente_hasta_conocer_tres_sanos(self):
        self.poner(3, a=1, R=1, l=0)
        await self.control.aplicar_logica()
        self.assertEqual(self.put.await_count, 0)
        self.assertTrue(any("cancelacion remota inicial pendiente" in s
                            for s in self.control._informe["advertencias"]))
        self.poner(1)
        self.poner(2)
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/alarm"), [0])

    async def test_on_intermedio_no_borra_demanda_heredada_desconocida(self):
        self.poner(3, a=1, R=1, l=0)
        await self.control.aplicar_logica()
        # Una demanda propia aparece y se recupera, pero N1 sigue desconocido.
        self.mono += 3
        self.poner(2, c=20, R=0)
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/alarm"), [1])
        self.mono += 3
        self.poner(2, c=1, R=1, x=1)
        self.poner(3, a=1, R=1, l=0)
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/alarm"), [1])
        self.assertTrue(any("Nodo 3: cancelacion remota inicial pendiente" in s
                            for s in self.control._informe["advertencias"]))
        # Solo una instantanea sana de los tres tipos permite cancelar.
        self.poner(1)
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/alarm"), [1, 0])

    async def test_dato_invalido_no_borra_demanda_activa(self):
        self.tres_sanos()
        self.control.nodos["fd00::2"]["datos"]["c"] = 30
        await self.control.aplicar_logica()
        self.control.nodos["fd00::2"].update(caido=True)
        self.control.nodos["fd00::2"]["datos"]["c"] = 0
        self.mono += 20
        leds = await self.control.aplicar_logica()
        self.assertTrue(leds["ALARMA"])
        self.assertTrue(leds["FALLO"])
        self.assertNotIn(0, self.ordenes("act/alarm"))
        self.assertTrue(any("conservada" in s for s in self.control._informe["motivos_alarma"]))

    async def test_muestra_q_invalida_con_f_cero_conserva_demanda_n1_y_n2(self):
        for tipo, clave, alto in ((1, "g", 40), (2, "c", 30)):
            with self.subTest(tipo=tipo):
                self.control = central.Central(object(), object())
                self.put.reset_mock()
                self.tres_sanos()
                self.poner(tipo, **{clave: alto, "f": 0, "q": 0})
                await self.control.aplicar_logica()
                self.assertEqual(self.ordenes("act/alarm"), [1])
                # N1/N2 califican varias muestras antes de publicar f=1.
                # q ya indica que el nuevo indice no acredita recuperacion.
                self.mono += 3
                self.poner(tipo, **{clave: 0, "f": 0, "q": 3, "m": 0, "r": 0})
                leds = await self.control.aplicar_logica()
                self.assertTrue(leds["ALARMA"])
                self.assertEqual(self.ordenes("act/alarm"), [1])
                self.assertTrue(any("conservada: falta lectura valida" in razon
                                    for razon in self.control._informe["motivos_alarma"]))
                self.mono += 3
                self.poner(tipo, **{clave: 0, "f": 0, "q": 0})
                await self.control.aplicar_logica()
                self.assertEqual(self.ordenes("act/alarm"), [1, 0])

    async def test_no_reabre_nodo1_tras_recuperar_gas(self):
        self.tres_sanos()
        self.control.nodos["fd00::1"]["datos"]["g"] = 40
        await self.control.aplicar_logica()
        self.control.nodos["fd00::1"]["datos"]["g"] = 0
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/cutoff"), [1])

    async def test_reintenta_orden_no_confirmada_sin_registrar_cada_ciclo(self):
        self.put.side_effect = [False, True]
        await self.control._ordenar("fd00::3", "act/alarm", 1, "Alarma")
        self.mono += 3
        await self.control._ordenar("fd00::3", "act/alarm", 1, "Alarma")
        self.assertEqual(self.put.await_count, 1)
        self.mono += 3
        await self.control._ordenar("fd00::3", "act/alarm", 1, "Alarma")
        self.assertEqual(self.put.await_count, 2)
        self.assertEqual([a["ok"] for a in central.STATE["acciones"]], [True, False])

    async def test_r_remota_detecta_reset_sin_confundir_actuacion_local(self):
        await self.control._ordenar("fd00::3", "act/alarm", 1, "Alarma", 0)
        self.mono += 6
        await self.control._ordenar("fd00::3", "act/alarm", 1, "Alarma", 0)
        self.assertEqual(self.put.await_count, 2)
        self.assertEqual(len(central.STATE["acciones"]), 1)

    async def test_corte_sin_ack_se_confirma_solo_con_telemetria_posterior(self):
        self.tres_sanos()
        self.control.nodos["fd00::1"]["datos"]["g"] = 40

        async def responder(_ctx, _ip, path, _valor):
            return path != "act/cutoff"

        self.put.side_effect = responder
        leds = await self.control.aplicar_logica()
        self.assertTrue(leds["FALLO"])
        self.assertFalse(self.control._ordenes[("fd00::1", "act/cutoff")]["ok"])
        self.mono += 3
        self.poner(1, g=0, v=1)
        leds = await self.control.aplicar_logica()
        self.assertTrue(self.control._ordenes[("fd00::1", "act/cutoff")]["ok"])
        self.assertFalse(leds["FALLO"])

    async def test_confirmacion_telemetrica_precede_reintento_de_on_activo(self):
        self.tres_sanos()
        self.poner(2, c=20, R=0)
        self.poner(3, a=0, R=0)
        self.put.return_value = False
        leds = await self.control.aplicar_logica()
        self.assertTrue(leds["FALLO"])
        self.assertEqual(self.put.await_count, 2)
        # PUT aplicado con ACK perdido. La siguiente muestra llega despues
        # del intervalo de reintento: debe confirmar la orden anterior.
        self.mono += 6
        self.poner(2, c=20, x=1, R=1)
        self.poner(3, a=1, R=1)
        leds = await self.control.aplicar_logica()
        self.assertFalse(leds["FALLO"])
        self.assertTrue(leds["ALARMA"])
        self.assertEqual(self.put.await_count, 2)
        self.assertTrue(all(o["ok"] for o in self.control._ordenes.values()))

    async def test_timeout_no_depende_de_cambios_del_reloj_civil(self):
        self.poner(1)
        with patch.object(central, "coap_get_env", AsyncMock(return_value=None)):
            self.civil += 36000
            self.mono += 3
            await self.control.sondear()
            self.assertFalse(self.control.nodos["fd00::1"]["caido"])
            self.civil -= 72000
            self.mono += 16
            await self.control.sondear()
            self.assertTrue(self.control.nodos["fd00::1"]["caido"])

    async def test_reemplaza_rloc_expirado_pero_no_crea_nodo_fantasma(self):
        self.poner(3, ip="fd00::a")
        self.mono += 20
        self.control._descubiertos = {"fd00::b", "fd00::99"}

        async def recibir(_ctx, ip):
            return muestra(3) if ip == "fd00::b" else None

        with patch.object(central, "coap_get_env", side_effect=recibir):
            await self.control.sondear()
        self.assertEqual(set(self.control.nodos), {"fd00::b"})

    async def test_dos_nodos_activos_mismo_tipo_no_se_borran(self):
        self.poner(3, ip="fd00::a")
        self.control._descubiertos = {"fd00::b"}
        with patch.object(central, "coap_get_env", AsyncMock(return_value=muestra(3))):
            await self.control.sondear()
        leds = await self.control.aplicar_logica()
        self.assertEqual(len(self.control.nodos), 2)
        self.assertTrue(leds["FALLO"])
        self.assertTrue(any("identidad ambigua" in s for s in self.control._informe["motivos_fallo"]))

    # --- Rearme manual de la valvula del Nodo 1 (RF-12) --------------------
    async def test_rearme_manual_envia_cutoff_cero_sin_gas(self):
        # Nodo 1 cerrado (v=1) sin gas: el rearme del panel debe enviar PUT 0.
        self.poner(1, g=0, v=1)
        self.poner(2)
        self.poner(3)
        r = self.control.solicitar_rearme_valvula()
        self.assertTrue(r["ok"])
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/cutoff"), [0])
        # Un segundo ciclo no reenvia: la solicitud se consume una sola vez.
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/cutoff"), [0])

    async def test_rearme_no_envia_cutoff_cero_con_gas_en_corte(self):
        # Con gas sobre el corte, el rearme solicitado NO debe reabrir: la
        # central ordena cerrar (1) y descarta la solicitud pendiente.
        self.poner(1, g=40, v=1)
        self.poner(2)
        self.poner(3)
        self.control.solicitar_rearme_valvula()
        await self.control.aplicar_logica()
        self.assertEqual(self.ordenes("act/cutoff"), [1])
        self.assertNotIn(0, self.ordenes("act/cutoff"))

    async def test_rearme_sin_nodo1_se_rechaza(self):
        self.poner(2)
        self.poner(3)
        r = self.control.solicitar_rearme_valvula()
        self.assertFalse(r["ok"])

    async def test_valvula_cerrada_por_falla_sonda_avisa_al_pasillo(self):
        # Opcion 1: valvula cerrada CON causa (falla de sonda del N1) -> alarma
        # al pasillo, aunque el gas este bajo.
        self.poner(1, g=0, v=1, f=1)
        self.poner(2)
        self.poner(3)
        leds = await self.control.aplicar_logica()
        self.assertTrue(leds["ALARMA"])
        self.assertEqual(self.ordenes("act/alarm"), [1])

    async def test_valvula_cerrada_en_arranque_sin_causa_no_avisa(self):
        # Opcion 1: valvula cerrada SIN causa (estado seguro inicial, sin gas ni
        # falla) NO debe disparar la evacuacion del pasillo.
        self.poner(1, g=0, v=1, f=0)
        self.poner(2)
        self.poner(3)
        leds = await self.control.aplicar_logica()
        self.assertFalse(leds["ALARMA"])
        self.assertNotIn(1, self.ordenes("act/alarm"))


class TelemetriaTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        p = patch.object(central, "log", MagicMock())
        p.start()
        self.addCleanup(p.stop)

    async def respuesta(self, payload, code=central.Code.CONTENT):
        future = asyncio.get_running_loop().create_future()
        future.set_result(SimpleNamespace(code=code, payload=payload))
        ctx = SimpleNamespace(request=lambda _message: SimpleNamespace(response=future))
        return await central.coap_get_env(ctx, "fd00::1")

    async def test_error_coap_no_se_interpreta_como_medicion(self):
        datos = await self.respuesta(central.cbor2.dumps(muestra(1)), central.Code.BAD_REQUEST)
        self.assertIsNone(datos)

    async def test_firmware_anterior_y_diagnosticos_nuevos(self):
        for tipo in (1, 2, 3):
            self.assertEqual(await self.respuesta(central.cbor2.dumps(muestra(tipo))), muestra(tipo))
        nuevos = muestra(3, m=12, r=8, q=3, l=1, R=0, f=1, a=1)
        self.assertEqual(await self.respuesta(central.cbor2.dumps(nuevos)), nuevos)

    async def test_cbor_invalido_y_valores_no_finitos_no_caen_en_control(self):
        for datos in ([1, 2], {}, muestra(1, g=float("nan")), muestra(1, f=2),
                      muestra(3, t=99), muestra(2, T="caliente")):
            self.assertIsNone(await self.respuesta(central.cbor2.dumps(datos)))
        self.assertIsNone(await self.respuesta(b""))

    async def test_diagnosticos_malformados_no_rompen_control_ni_panel(self):
        for extra in ({"m": "bad"}, {"m": float("nan")}, {"r": []},
                      {"q": 9}, {"q": "0"}, {"l": 2}, {"R": "1"}):
            with self.subTest(extra=extra):
                self.assertIsNone(await self.respuesta(central.cbor2.dumps(muestra(3, **extra))))

    async def test_fallo_arranque_coap_publica_error_y_reintenta(self):
        leds = MagicMock()
        with patch.object(central, "LedPanel", return_value=leds), \
             patch.object(central.mesh, "asegurar_malla", return_value="router"), \
             patch.object(central.Context, "create_client_context", AsyncMock(side_effect=RuntimeError("IPv6 no disponible"))), \
             patch.object(central.asyncio, "sleep", AsyncMock(side_effect=asyncio.CancelledError)):
            with self.assertRaises(asyncio.CancelledError):
                await central.main()
        self.assertEqual(central.STATE["estado_control"], "error")
        self.assertIn("IPv6 no disponible", central.STATE["error_control"])
        leds.set.assert_any_call("FALLO", True)


if __name__ == "__main__":
    unittest.main()
