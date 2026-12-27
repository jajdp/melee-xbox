# -*- coding: utf-8 -*-
"""Arma y firma el .msix del port de Melee para la consola (melee-xbox, Recompilaciones).

Uso:  py -3 -X utf8 tools\\empaquetar_uwp.py <versión> [--certificado=<huella>]

  <versión>       cuatro números, por ejemplo 1.0.0.0. Tiene que subir en cada paquete nuevo: la
                  consola no cambia un paquete por otro de la misma versión.
  --certificado   la huella (40 cifras) de tu certificado de firma. Sin ella, la de MELEE_CERT.
                  docs/INSTALL.es.md §3.

Qué mete en el paquete:
  * melee.exe, el que deja construir-uwp.bat, y las siete DLL de uwp-dep;
  * resources\\ y la lista de sombreadores conocidos (initial_pipeline_cache.db), que trae melee-pc;
  * initial_dawn_cache.db, los sombreadores ya compilados, si está en package\\ (docs/INSTALL.es.md §8);
  * el manifiesto de package\\, con la versión y con el editor sacado del certificado;
  * los mosaicos de package\\Assets\\. El que falte se hace de color liso (docs/ASSETS.es.md).

El disco NO va dentro: se sube a la consola aparte. Al lado del .msix deja Microsoft.VCLibs, que la
consola pide la primera vez. Solo biblioteca estándar.
"""
import gzip
import os
import re
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

PAQUETE = Path(__file__).resolve().parent.parent / "package"
KITS = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
DLLS = ["SDL3.dll", "webgpu_dawn.dll", "dxcompiler.dll", "dxil.dll", "libpng16.dll", "z.dll", "libuwp.dll"]
MOSAICOS = {"StoreLogo.png": (50, 50), "Square44x44Logo.png": (44, 44),
            "Square150x150Logo.png": (150, 150), "Wide310x150Logo.png": (310, 150),
            "SplashScreen.png": (620, 300)}
COLOR = (27, 27, 31)


def entorno(nombre, que, dentro=""):
    """La ruta de la variable de entorno `nombre`, o un error que dice cuál falta."""
    v = os.environ.get(nombre)
    if not v:
        raise SystemExit(f"falta la variable de entorno {nombre} ({que}). docs/INSTALL.es.md §1.")
    if not Path(v, dentro).exists():
        raise SystemExit(f"{nombre} apunta a algo que no es {que}: no existe {Path(v, dentro)}")
    return Path(v)


def sdk():
    """La carpeta del Windows SDK más nuevo que traiga makeappx y signtool."""
    base = KITS / "Windows Kits" / "10" / "bin"
    for d in sorted(base.glob("10.*"), key=lambda d: [int(n) for n in re.findall(r"\d+", d.name)], reverse=True):
        if (d / "x64" / "makeappx.exe").is_file() and (d / "x64" / "signtool.exe").is_file():
            return d / "x64"
    raise SystemExit(f"no encuentro makeappx.exe en {base}: falta el Windows SDK (docs/INSTALL.es.md §1).")


def huella(args):
    """La huella de TU certificado. Aquí no hay ninguna: un certificado es de quien lo crea."""
    v = next((a.split("=", 1)[1] for a in args if a.startswith("--certificado=")), None)
    v = re.sub(r"[\s:]", "", v or os.environ.get("MELEE_CERT", ""))
    if not re.fullmatch(r"[0-9A-Fa-f]{40}", v):
        raise SystemExit("falta la huella de tu certificado: --certificado=<40 cifras> o la variable "
                         "MELEE_CERT. docs/INSTALL.es.md §3.")
    return v


def editor(hue):
    """El sujeto del certificado, que tiene que ser el Publisher del manifiesto letra por letra.

    Con las clases de .NET y no con la unidad Cert:, que Windows PowerShell no carga cuando se le
    llama desde PowerShell 7."""
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
                        "$a = New-Object Security.Cryptography.X509Certificates.X509Store('My', 'CurrentUser'); "
                        f"$a.Open('ReadOnly'); $a.Certificates | Where-Object Thumbprint -eq '{hue}' | "
                        "ForEach-Object { $_.Subject }"],
                       capture_output=True, encoding="utf-8", errors="replace")
    s = r.stdout.strip()
    if r.returncode != 0 or not s:
        raise SystemExit("ese certificado no está en el almacén de tu usuario (Cert:\\CurrentUser\\My). "
                         "Si lo creaste como administrador, quedó en el del administrador. "
                         "docs/INSTALL.es.md §3.")
    return s


def png_liso(ruta, ancho, alto):
    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))
    fila = b"\0" + bytes(COLOR) * ancho
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n"
                     + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 2, 0, 0, 0))
                     + trozo(b"IDAT", zlib.compress(fila * alto, 9)) + trozo(b"IEND", b""))


def medida(ruta):
    """El ancho y el alto de un PNG, o None si no lo es."""
    b = ruta.read_bytes()[:24]
    return struct.unpack(">II", b[16:24]) if b[:8] == b"\x89PNG\r\n\x1a\n" else None


def corre(nombre, orden):
    r = subprocess.run([str(x) for x in orden], capture_output=True, text=True, errors="replace")
    print(f"{nombre}: {'bien' if r.returncode == 0 else 'FALLA'}")
    if r.returncode != 0:
        print(r.stdout[-1500:] + r.stderr[-1500:])
        raise SystemExit(1)


def main():
    args = sys.argv[1:]
    ver = next((a for a in args if not a.startswith("-")), "")
    if not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", ver):
        print(__doc__)
        return 2
    hue = huella(args)
    src = entorno("MELEE_SRC", "el árbol de melee-pc", "CMakeLists.txt")
    dep = entorno("MELEE_UWP_DEP", "la copia de uwp-dep", r"x64\bin\webgpu_dawn.dll") / "x64" / "bin"
    trabajo = entorno("MELEE_TRABAJO", "una carpeta de trabajo")
    exe = src / "build-uwp" / "melee.exe"
    if not exe.is_file():
        raise SystemExit(f"no existe {exe}: falta compilar (docs/INSTALL.es.md §4).")
    manifiesto = (PAQUETE / "Package.appxmanifest").read_text(encoding="utf-8")
    if "CHANGE-ME" in re.sub(r"<!--.*?-->", "", manifiesto, flags=re.S):
        raise SystemExit("package\\Package.appxmanifest lleva todavía algún CHANGE-ME: pon ahí tu nombre "
                         "(docs/INSTALL.es.md §3).")
    herramientas = sdk()

    salida = trabajo / "salida"
    raiz = salida / "contenido"
    if raiz.exists():
        shutil.rmtree(raiz)          # la crea este guion y se rehace entera en cada paquete
    (raiz / "Assets").mkdir(parents=True)
    shutil.copy2(exe, raiz / "melee.exe")
    for d in DLLS:
        shutil.copy2(dep / d, raiz / d)
    shutil.copytree(src / "resources", raiz / "resources")
    with gzip.open(src / "tools" / "initial_pipeline_cache.db.gz", "rb") as g, \
            open(raiz / "initial_pipeline_cache.db", "wb") as o:
        shutil.copyfileobj(g, o)
    semilla = PAQUETE / "initial_dawn_cache.db"
    if semilla.is_file():
        shutil.copy2(semilla, raiz / semilla.name)
        print(f"sombreadores ya compilados: van en el paquete ({semilla.stat().st_size / 1048576:.1f} MB)")
    else:
        print("sombreadores ya compilados: no hay package\\initial_dawn_cache.db. El primer arranque "
              "tardará más (docs/INSTALL.es.md §8).")
    for nombre, (ancho, alto) in MOSAICOS.items():
        propio = PAQUETE / "Assets" / nombre
        if not propio.is_file():
            png_liso(raiz / "Assets" / nombre, ancho, alto)
            print(f"mosaico {nombre}: liso, porque no está en package\\Assets\\")
        elif medida(propio) != (ancho, alto):
            raise SystemExit(f"{propio} tiene que ser un PNG de {ancho} × {alto} (docs/ASSETS.es.md).")
        else:
            shutil.copy2(propio, raiz / "Assets" / nombre)
    sujeto = editor(hue).replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
    (raiz / "AppxManifest.xml").write_text(
        manifiesto.replace("@VERSION@", ver).replace("@PUBLISHER@", sujeto), encoding="utf-8")

    archivos = [p for p in raiz.rglob("*") if p.is_file()]
    print(f"contenido: {len(archivos)} archivos, {sum(p.stat().st_size for p in archivos) / 1048576:.1f} MB")
    msix = salida / f"melee-xbox_{ver}_x64.msix"
    corre("makeappx", [herramientas / "makeappx.exe", "pack", "/o", "/d", raiz, "/p", msix])
    corre("signtool", [herramientas / "signtool.exe", "sign", "/fd", "SHA256", "/sha1", hue, "/s", "My", msix])
    vclibs = (KITS / "Microsoft SDKs" / "Windows Kits" / "10" / "ExtensionSDKs" / "Microsoft.VCLibs" / "14.0"
              / "Appx" / "Retail" / "x64" / "Microsoft.VCLibs.x64.14.00.appx")
    if vclibs.is_file():
        shutil.copy2(vclibs, salida / vclibs.name)
    print(f"\n{msix}  ({msix.stat().st_size / 1048576:.1f} MB)")
    print(f"{salida / vclibs.name}" if vclibs.is_file() else "no encuentro Microsoft.VCLibs.x64.14.00.appx "
          "en el Windows SDK: falta el componente de C++ para UWP de Visual Studio (docs/INSTALL.es.md §1).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
