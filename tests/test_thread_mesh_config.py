"""Configuracion Thread local sin radio, red, GPIO ni comandos del sistema.

Los bytes de los fixtures son datos sinteticos, nunca claves del despliegue.
    python3 -m unittest discover -s tests -p 'test_thread_mesh_config.py' -v
"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beagleplay" / "central"))
from thread_dataset import validar_dataset_hex
import thread_mesh as mesh


# Dataset sintetico completo para pruebas; no es el dataset del prototipo.
CAMPOS_PRUEBA = {
    0: bytes.fromhex("000019"),
    1: bytes.fromhex("3456"),
    2: bytes.fromhex("1020304050607080"),
    3: b"SCI-Test",
    4: b"\x00" * 16,
    5: b"\xa5" * 16,
    7: bytes.fromhex("fd123456789abcde"),
    12: bytes.fromhex("02a0f7f8"),
    14: bytes.fromhex("0000000000010000"),
    53: bytes.fromhex("0004001fffe0"),
}


def dataset(campos=None):
    campos = CAMPOS_PRUEBA if campos is None else campos
    return b"".join(bytes((tipo, len(valor))) + valor
                    for tipo, valor in campos.items()).hex()


class DatasetTests(unittest.TestCase):
    def test_normaliza_sin_cambiar_el_orden_ni_el_contenido(self):
        original = dataset()
        con_espacios = "\n  " + " ".join(original.upper()[i:i + 2]
                                         for i in range(0, len(original), 2)) + "\n"
        self.assertEqual(validar_dataset_hex(con_espacios), original)

    def test_acepta_campos_desconocidos_y_campos_opcionales_ausentes(self):
        campos = {k: v for k, v in CAMPOS_PRUEBA.items() if k not in (4, 12, 53)}
        campos[200] = b"extension"
        campos[201] = b""
        self.assertEqual(validar_dataset_hex(dataset(campos)), dataset(campos))

    def test_rechaza_valores_ausentes_plantilla_y_hex_incompleto(self):
        for valor in (None, [], 17, "", "REEMPLAZAR_POR_DATASET_REAL", "0", "0g"):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                validar_dataset_hex(valor)

    def test_rechaza_cabecera_y_valor_truncados(self):
        for sufijo in ("c8", "c80200"):
            with self.subTest(sufijo=sufijo), self.assertRaisesRegex(ValueError, "truncad"):
                validar_dataset_hex(dataset() + sufijo)

    def test_rechaza_tipos_duplicados(self):
        with self.assertRaisesRegex(ValueError, "repetidos"):
            validar_dataset_hex(dataset() + "01023456")

    def test_limite_254_bytes(self):
        campos = dict(CAMPOS_PRUEBA)
        faltan = 254 - len(bytes.fromhex(dataset())) - 2
        campos[200] = b"\x55" * faltan
        self.assertEqual(len(bytes.fromhex(validar_dataset_hex(dataset(campos)))), 254)
        campos[200] += b"\x55"
        with self.assertRaisesRegex(ValueError, "254"):
            validar_dataset_hex(dataset(campos))

    def test_rechaza_campos_obligatorios_ausentes_y_longitudes_incorrectas(self):
        for tipo in (0, 1, 2, 3, 5, 7, 14):
            with self.subTest(tipo=tipo, caso="ausente"):
                campos = dict(CAMPOS_PRUEBA)
                del campos[tipo]
                with self.assertRaisesRegex(ValueError, "obligatorios"):
                    validar_dataset_hex(dataset(campos))
        for tipo in (0, 1, 2, 5, 7, 14):
            with self.subTest(tipo=tipo, caso="longitud"):
                campos = {**CAMPOS_PRUEBA, tipo: CAMPOS_PRUEBA[tipo][:-1]}
                with self.assertRaisesRegex(ValueError, "longitud"):
                    validar_dataset_hex(dataset(campos))

    def test_rechaza_clave_de_plantilla(self):
        with self.assertRaisesRegex(ValueError, "plantilla de ceros"):
            validar_dataset_hex(dataset({**CAMPOS_PRUEBA, 5: b"\x00" * 16}))

    def test_canales_corresponden_a_la_radio(self):
        for canal in (11, 26):
            validar_dataset_hex(dataset({**CAMPOS_PRUEBA, 0: bytes((0, 0, canal))}))
        for valor in (bytes((1, 0, 25)), bytes((0, 0, 10)), bytes((0, 0, 27))):
            with self.subTest(valor=valor), self.assertRaisesRegex(ValueError, "canal"):
                validar_dataset_hex(dataset({**CAMPOS_PRUEBA, 0: valor}))

    def test_rechaza_identificadores_y_prefijo_invalidos(self):
        for tipo, valor in ((1, b"\xff" * 2), (2, b"\x00" * 8),
                            (2, b"\xff" * 8), (7, b"\x00" * 8)):
            with self.subTest(tipo=tipo, valor=valor), self.assertRaises(ValueError):
                validar_dataset_hex(dataset({**CAMPOS_PRUEBA, tipo: valor}))

    def test_nombre_se_valida_por_bytes_y_utf8(self):
        validar_dataset_hex(dataset({**CAMPOS_PRUEBA, 3: "á".encode() * 8}))
        for nombre in (b"", b"x" * 17, b"\xff", b"red\x00", b"red\n"):
            with self.subTest(nombre=nombre), self.assertRaisesRegex(ValueError, "nombre"):
                validar_dataset_hex(dataset({**CAMPOS_PRUEBA, 3: nombre}))

    def test_valida_pskc_y_politica_opcionales_sin_rechazar_extensiones(self):
        for valor in (b"\x00" * 3, b"\x00" * 4, b"\x00" * 5):
            validar_dataset_hex(dataset({**CAMPOS_PRUEBA, 12: valor}))
        for tipo, valor in ((4, b"\x00" * 15), (12, b"\x00" * 2)):
            with self.subTest(tipo=tipo), self.assertRaises(ValueError):
                validar_dataset_hex(dataset({**CAMPOS_PRUEBA, tipo: valor}))

    def test_valida_framing_de_mascara_sin_confundir_orden_de_bits(self):
        # 00 1f ff e0 es una mascara wire valida para canales 11..26.
        validar_dataset_hex(dataset())
        for valor in (b"", b"\x00", b"\x00\x04\x00", b"\x00\x03abc",
                      bytes.fromhex("0004001fffe00004001fffe0")):
            with self.subTest(valor=valor), self.assertRaisesRegex(ValueError, "mascara"):
                validar_dataset_hex(dataset({**CAMPOS_PRUEBA, 53: valor}))


class MeshConfigTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "secrets.json"
        p = patch.object(mesh, "_SECRETS_PATH", str(self.path))
        p.start()
        self.addCleanup(p.stop)
        p = patch.object(mesh, "_run")
        self.run = p.start()
        self.addCleanup(p.stop)
        p = patch.object(mesh.time, "sleep")
        self.sleep = p.start()
        self.addCleanup(p.stop)

    def escribir(self, valor=None):
        self.path.write_text(json.dumps({"dataset_hex": dataset() if valor is None else valor}),
                             encoding="utf-8")

    def assert_bloqueado(self):
        with self.assertLogs("central.mesh", level="ERROR") as captured:
            with self.assertRaises(mesh.DatasetConfigurationError) as error:
                mesh.asegurar_malla()
        self.run.assert_not_called()
        self.sleep.assert_not_called()
        return str(error.exception) + "\n" + "\n".join(captured.output)

    def test_ausencia_no_llama_a_otctl_ni_detiene_malla_activa(self):
        self.assertIn("Falta secrets.json", self.assert_bloqueado())

    def test_plantilla_y_dataset_malformado_no_mutan_red(self):
        for valor in ("REEMPLAZAR_POR_DATASET_REAL", "050f" + "a5" * 15,
                      dataset({**CAMPOS_PRUEBA, 5: b"\x00" * 16})):
            with self.subTest(valor=valor):
                self.escribir(valor)
                salida = self.assert_bloqueado()
                self.assertNotIn(valor, salida)

    def test_json_invalido_y_tipo_incorrecto_no_filtran_su_contenido(self):
        marcador = "valor_privado_sintetico_no_debe_aparecer"
        for texto in ('{"dataset_hex": "' + marcador + '",', json.dumps([marcador])):
            with self.subTest(texto=texto):
                self.path.write_text(texto, encoding="utf-8")
                self.assertNotIn(marcador, self.assert_bloqueado())

    def test_error_de_lectura_no_filtra_texto_de_la_excepcion(self):
        with patch("builtins.open", side_effect=PermissionError("privado_sintetico")):
            self.assertNotIn("privado_sintetico", self.assert_bloqueado())

    def test_dataset_valido_ya_activo_solo_consulta(self):
        self.escribir()
        self.run.side_effect = ["leader\nDone\n", dataset() + "\nDone\n"]
        self.assertEqual(mesh.asegurar_malla(), "leader")
        self.assertEqual(self.run.call_args_list,
                         [call("state"), call("dataset", "active", "-x")])
        self.sleep.assert_not_called()

    def test_orden_distinto_de_tlv_no_reconfigura_la_red(self):
        self.escribir()
        reordenado = dataset(dict(reversed(list(CAMPOS_PRUEBA.items()))))
        self.run.side_effect = ["router\nDone\n", "> " + reordenado.upper() + "\nDone\n"]
        self.assertEqual(mesh.asegurar_malla(), "router")
        self.assertEqual(self.run.call_count, 2)
        self.sleep.assert_not_called()

    def test_dataset_distinto_aplica_solo_el_secreto_local_validado(self):
        self.escribir()
        anterior = dataset({**CAMPOS_PRUEBA, 5: b"\x3c" * 16})
        self.run.side_effect = ["leader", anterior + "\nDone", "Done", "Done",
                                "Done", "Done", "leader"]
        self.assertEqual(mesh.asegurar_malla(), "leader")
        self.assertEqual(self.run.call_args_list, [
            call("state"), call("dataset", "active", "-x"), call("thread", "stop"),
            call("dataset", "set", "active", dataset()), call("ifconfig", "up"),
            call("thread", "start"), call("state"),
        ])

    def test_secretos_se_releen_antes_de_cada_intento(self):
        self.escribir()
        self.run.side_effect = ["leader", dataset()]
        mesh.asegurar_malla()
        self.run.reset_mock()
        self.path.unlink()
        self.assert_bloqueado()


class CommandRedactionTests(unittest.TestCase):
    def test_timeout_no_registra_argumentos_secreto_ni_texto_excepcion(self):
        args = ("dataset", "set", "active", dataset())
        error = subprocess.TimeoutExpired(["ot-ctl", *args], timeout=5)
        with patch.object(mesh.subprocess, "run", side_effect=error):
            with self.assertLogs("central.mesh", level="ERROR") as captured:
                self.assertEqual(mesh._run(*args), "")
        salida = "\n".join(captured.output)
        self.assertIn("TimeoutExpired", salida)
        self.assertNotIn(dataset(), salida)
        self.assertNotIn(CAMPOS_PRUEBA[5].hex(), salida)


if __name__ == "__main__":
    unittest.main()
