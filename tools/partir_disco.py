# -*- coding: utf-8 -*-
"""Parte el disco en trozos para subirlo a la consola (melee-xbox, Recompilaciones).

Uso:  py -3 -X utf8 tools\\partir_disco.py <disco> [carpeta de salida] [--mib=250]

El Device Portal contestó 500 al disco entero (1,06 GiB) y también a partes de 900 MiB; en partes de
250 MiB entró sin fallos. El juego las une la primera vez que arranca (src/uwp/entrada_uwp.cpp).
Las partes se llaman siempre «melee.<extensión>.parte1», «.parte2»…, se llame como se llame el disco.
Sin carpeta de salida, las deja junto al disco. El disco no se toca. Solo biblioteca estándar.
"""
import hashlib
import os
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
EXTENSIONES = (".rvz", ".iso", ".gcm", ".ciso")     # las que busca src/uwp/entrada_uwp.cpp


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    disco = Path(args[0])
    if not disco.is_file():
        raise SystemExit(f"no existe {disco}")
    if disco.suffix.lower() not in EXTENSIONES:
        raise SystemExit(f"{disco.name}: el juego solo busca {', '.join(EXTENSIONES)}")
    carpeta = Path(args[1]) if len(args) > 1 else disco.parent
    mib = next((int(a.split("=", 1)[1]) for a in sys.argv[1:] if a.startswith("--mib=")), 250)
    carpeta.mkdir(parents=True, exist_ok=True)
    suma, partes = hashlib.sha1(), []
    with open(disco, "rb") as f:
        while datos := f.read(mib * 1024 * 1024):
            suma.update(datos)
            parte = carpeta / f"melee{disco.suffix.lower()}.parte{len(partes) + 1}"
            tmp = parte.with_name(parte.name + ".tmp")
            tmp.write_bytes(datos)
            os.replace(tmp, parte)
            partes.append(parte)
            print(f"{parte}: {len(datos)} bytes")
    print(f"{len(partes)} partes; SHA-1 del disco {suma.hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
