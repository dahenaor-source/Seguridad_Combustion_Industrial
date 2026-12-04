"""Regresiones del generador privado: archivos temporales, sin radio ni claves reales."""

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "preparar_dataset_thread.py"
spec = importlib.util.spec_from_file_location("preparar_dataset_thread", SCRIPT)
generador = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generador)


def dataset_prueba():
    # Datos artificiales para pruebas. No son el dataset del equipo.
    pares = (
        (0, b"\x00\x00\x19"), (1, b"\x12\x34"), (2, bytes(range(1, 9))),
        (3, b"SCI-TEST"), (5, b"\xa5" * 16), (7, b"\xfd" + bytes(7)),
        (14, bytes(5) + b"\x01\x00\x00"),
    )
    return b"".join(bytes((tipo, len(valor))) + valor for tipo, valor in pares).hex()


class GeneradorDatasetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "repo"
        self.secreto = Path(self.tmp.name) / "secrets.json"
        self.dataset = dataset_prueba()
        self.secreto.write_text(json.dumps({"dataset_hex": self.dataset}), encoding="utf-8")
        for nodo in generador.NODOS:
            (self.repo / "firmware" / nodo / "main").mkdir(parents=True)

    def destinos(self):
        return [self.repo / "firmware" / n / "main" / "secret_dataset.h" for n in generador.NODOS]

    def test_tres_cabeceras_mismo_dataset_y_permisos(self):
        resultados = generador.preparar(self.secreto, self.repo)
        self.assertEqual([estado for _, estado in resultados], ["creada"] * 3)
        for destino in self.destinos():
            self.assertEqual(generador._dataset_c(destino.read_text()), bytes.fromhex(self.dataset))
            self.assertEqual(destino.stat().st_mode & 0o777, 0o600)
        self.assertFalse(list(self.repo.rglob(".secret_dataset.*.tmp")))

    def test_invalidos_no_crean_cabeceras(self):
        for contenido in ("{", "[]", json.dumps({"dataset_hex": "REEMPLAZAR"}),
                          json.dumps({"dataset_hex": "0510" + "00" * 16})):
            with self.subTest(contenido=contenido[:3]):
                self.secreto.write_text(contenido)
                with self.assertRaises(ValueError):
                    generador.preparar(self.secreto, self.repo)
                self.assertFalse(any(p.exists() for p in self.destinos()))

    def test_idempotente_conserva_cabeceras(self):
        generador.preparar(self.secreto, self.repo)
        antes = [(p.read_bytes(), p.stat().st_mtime_ns) for p in self.destinos()]
        resultado = generador.preparar(self.secreto, self.repo)
        self.assertEqual([estado for _, estado in resultado], ["existente y coincidente"] * 3)
        self.assertEqual(antes, [(p.read_bytes(), p.stat().st_mtime_ns) for p in self.destinos()])

    def test_distinto_en_ultimo_nodo_no_sobrescribe_ni_crea_otros(self):
        self.destinos()[2].write_text("/* cabecera existente distinta */\n")
        with self.assertRaises(ValueError):
            generador.preparar(self.secreto, self.repo)
        self.assertFalse(self.destinos()[0].exists())
        self.assertFalse(self.destinos()[1].exists())
        self.assertEqual(self.destinos()[2].read_text(), "/* cabecera existente distinta */\n")

    def test_no_sigue_enlaces_simbolicos(self):
        externo = Path(self.tmp.name) / "externo.h"
        externo.write_text("conservar")
        self.destinos()[0].symlink_to(externo)
        with self.assertRaises(ValueError):
            generador.preparar(self.secreto, self.repo)
        self.assertEqual(externo.read_text(), "conservar")
        self.assertFalse(self.destinos()[1].exists())

    def test_cli_no_imprime_el_secreto(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            codigo = generador.main(["--secrets", str(self.secreto), "--repo", str(self.repo)])
        self.assertEqual(codigo, 0)
        self.assertIn("tres cabeceras", stdout.getvalue())
        self.assertNotIn(self.dataset, stdout.getvalue() + stderr.getvalue())
        self.assertNotIn("a5" * 16, stdout.getvalue() + stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
