"""Validacion pura del dataset Thread compartida por central y preparacion.

No lee archivos, ejecuta comandos ni incluye valores del dataset en errores.
Los canales admitidos corresponden a la radio IEEE 802.15.4 del ESP32-C6.
"""

import re


def validar_dataset_hex(value: object) -> str:
    """Devuelve hexadecimal normalizado o ValueError sin material secreto.

    Se exigen los campos necesarios para identificar y reconstruir la red local.
    PSKc, politica de seguridad y mascara de canal se comprueban si estan presentes;
    se conservan los TLV desconocidos bien formados para permitir extensiones.
    """
    if not isinstance(value, str):
        raise ValueError("dataset_hex debe ser una cadena hexadecimal.")
    normalizado = "".join(value.split()).lower()
    if (not normalizado or len(normalizado) % 2
            or re.fullmatch(r"[0-9a-f]+", normalizado) is None):
        raise ValueError("dataset_hex debe contener hexadecimal completo, no una plantilla.")
    if len(normalizado) > 508:
        raise ValueError("El dataset Thread no puede superar 254 bytes.")

    raw = bytes.fromhex(normalizado)
    campos = {}
    pos = 0
    while pos < len(raw):
        if pos + 2 > len(raw):
            raise ValueError("El dataset Thread contiene una cabecera TLV truncada.")
        tipo, longitud = raw[pos:pos + 2]
        pos += 2
        if pos + longitud > len(raw):
            raise ValueError("El dataset Thread contiene un valor TLV truncado.")
        if tipo in campos:
            raise ValueError("El dataset Thread contiene tipos TLV repetidos.")
        campos[tipo] = raw[pos:pos + longitud]
        pos += longitud

    requeridos = {0: 3, 1: 2, 2: 8, 5: 16, 7: 8, 14: 8}
    if not set(requeridos).union({3}).issubset(campos):
        raise ValueError("El dataset Thread no contiene todos los campos obligatorios.")
    if any(len(campos[tipo]) != longitud for tipo, longitud in requeridos.items()):
        raise ValueError("El dataset Thread contiene un campo obligatorio de longitud incorrecta.")
    if campos[0][0] != 0 or not 11 <= int.from_bytes(campos[0][1:], "big") <= 26:
        raise ValueError("El canal Thread debe ser de la pagina 0 y estar entre 11 y 26.")
    if campos[1] == b"\xff" * 2:
        raise ValueError("El PAN ID Thread no puede ser el identificador de difusion.")
    if campos[2] in (b"\x00" * 8, b"\xff" * 8):
        raise ValueError("El Extended PAN ID Thread no es valido.")
    if campos[5] == b"\x00" * 16:
        raise ValueError("La Network Key Thread no puede ser la plantilla de ceros.")
    if campos[7][0] != 0xfd:
        raise ValueError("El prefijo mesh-local Thread debe ser un prefijo local fd/8.")

    if not 1 <= len(campos[3]) <= 16:
        raise ValueError("El nombre de red Thread debe ocupar entre 1 y 16 bytes.")
    try:
        nombre = campos[3].decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("El nombre de red Thread debe ser UTF-8 valido.") from None
    if any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f for c in nombre):
        raise ValueError("El nombre de red Thread no puede contener caracteres de control.")

    if 4 in campos and len(campos[4]) != 16:
        raise ValueError("El PSKc Thread debe ocupar 16 bytes.")
    if 12 in campos and len(campos[12]) < 3:
        raise ValueError("La politica de seguridad Thread debe ocupar al menos 3 bytes.")
    if 53 in campos:
        mascara = campos[53]
        pos = 0
        paginas = set()
        if not mascara:
            raise ValueError("La mascara de canales Thread no puede estar vacia.")
        while pos < len(mascara):
            if pos + 2 > len(mascara):
                raise ValueError("La mascara de canales Thread esta truncada.")
            pagina, longitud = mascara[pos:pos + 2]
            pos += 2
            if longitud == 0 or pos + longitud > len(mascara):
                raise ValueError("La mascara de canales Thread contiene una entrada invalida.")
            if pagina in paginas or (pagina == 0 and longitud != 4):
                raise ValueError("La mascara de canales Thread contiene una pagina invalida.")
            paginas.add(pagina)
            pos += longitud

    return normalizado
