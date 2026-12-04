#!/usr/bin/env python3
"""Prepara las cabeceras privadas de los nodos a partir del secreto de la central.

No crea una red nueva, no consulta ot-ctl ni imprime el dataset. Ejecutar desde
el repositorio con Python 3.10+: --secrets /ruta/secrets.json --repo .
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beagleplay" / "central"))
from thread_dataset import validar_dataset_hex

NODOS = ("nodo1_tren_gas", "nodo2_horno", "nodo3_pasillo")


def _contenido_c(dataset: bytes) -> bytes:
    filas = []
    for i in range(0, len(dataset), 12):
        filas.append("    " + ", ".join(f"0x{b:02x}" for b in dataset[i:i + 12]) + ",")
    texto = (
        "/* ARCHIVO PRIVADO: no subir a Git ni compartir en capturas. */\n"
        "#pragma once\n#include <stdint.h>\n\n"
        "static const uint8_t kDatasetTlvs[] = {\n"
        + "\n".join(filas) + "\n};\n"
    )
    return texto.encode("ascii")


def _dataset_c(contenido: str) -> bytes | None:
    """Reconoce solo un array literal; nunca ejecuta ni evalua codigo C."""
    limpio = re.sub(r"/\*.*?\*/|//[^\n]*", "", contenido, flags=re.S)
    m = re.search(r"\bkDatasetTlvs\s*\[\s*\]\s*=\s*\{([^}]*)\}\s*;", limpio)
    if not m:
        return None
    tokens = [p.strip() for p in m.group(1).split(",") if p.strip()]
    if not tokens or any(re.fullmatch(r"0[xX][0-9a-fA-F]{1,2}", t) is None for t in tokens):
        return None
    return bytes(int(t, 16) for t in tokens)


def preparar(secrets: Path, repo: Path) -> list[tuple[str, str]]:
    """Valida todos los destinos antes de crear un archivo; nunca sobrescribe."""
    repo = repo.resolve(strict=True)
    try:
        with secrets.open(encoding="utf-8") as archivo:
            cfg = json.load(archivo)
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise ValueError("No se pudo leer un secrets.json valido; revise ruta y permisos.") from None
    if not isinstance(cfg, dict):
        raise ValueError("secrets.json debe contener un objeto con dataset_hex.")
    dataset = bytes.fromhex(validar_dataset_hex(cfg.get("dataset_hex")))
    contenido = _contenido_c(dataset)
    pendientes: list[tuple[str, Path]] = []
    existentes: list[tuple[str, Path]] = []
    for nodo in NODOS:
        destino = repo / "firmware" / nodo / "main" / "secret_dataset.h"
        ruta = repo
        for parte in destino.relative_to(repo).parts:
            ruta = ruta / parte
            if ruta.is_symlink():
                raise ValueError("Destino privado con enlace simbolico; revise la ruta del repositorio.")
        if not destino.parent.is_dir():
            raise ValueError(f"Falta el directorio main de {nodo}; revise --repo.")
        if destino.exists():
            try:
                existente = _dataset_c(destino.read_text(encoding="utf-8"))
            except (OSError, UnicodeError):
                raise ValueError(f"No se puede comprobar la cabecera existente de {nodo}.") from None
            if existente != dataset:
                raise ValueError(
                    f"{nodo}: ya existe una cabecera distinta. No se cambio ningun dataset; "
                    "respalde y revise esa cabecera antes de repetir."
                )
            existentes.append((nodo, destino))
        else:
            pendientes.append((nodo, destino))

    temporales: list[Path] = []
    creados: list[Path] = []
    try:
        for _, destino in pendientes:
            fd, nombre = tempfile.mkstemp(prefix=".secret_dataset.", suffix=".tmp", dir=destino.parent)
            temporal = Path(nombre)
            temporales.append(temporal)
            with os.fdopen(fd, "wb") as archivo:
                os.fchmod(archivo.fileno(), 0o600)
                archivo.write(contenido)
                archivo.flush()
                os.fsync(archivo.fileno())
            # link crea el destino de forma atomica y falla si alguien lo creo
            # despues de la comprobacion; no sustituye un secreto existente.
            os.link(temporal, destino)
            creados.append(destino)
        for _, destino in existentes:
            destino.chmod(0o600)
    except OSError:
        for destino in creados:
            destino.unlink(missing_ok=True)
        raise ValueError("No se pudieron preparar las cabeceras; revise permisos y espacio libre.") from None
    finally:
        for temporal in temporales:
            temporal.unlink(missing_ok=True)
    estados = {n: "creada" for n, _ in pendientes}
    estados.update({n: "existente y coincidente" for n, _ in existentes})
    return [(n, estados[n]) for n in NODOS]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--secrets", required=True, type=Path)
    parser.add_argument("--repo", default=Path.cwd(), type=Path)
    args = parser.parse_args(argv)
    try:
        resultados = preparar(args.secrets, args.repo)
    except (ValueError, OSError) as exc:
        # Los ValueError del validador solo describen la estructura, nunca datos.
        mensaje = str(exc) if isinstance(exc, ValueError) else "No se pudo acceder a las rutas indicadas."
        print(f"ERROR: {mensaje}", file=sys.stderr)
        return 2
    for nodo, estado in resultados:
        print(f"{nodo}: cabecera privada {estado} (modo 600).")
    print("Las tres cabeceras usan el mismo dataset. Ahora reconstruya el firmware.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
