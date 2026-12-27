# -*- coding: utf-8 -*-
"""Hace la caché de sombreadores que viaja dentro del paquete (melee-xbox, Recompilaciones).

Uso:  py -3 -X utf8 tools\\semilla_dawn.py <carpeta con dawn_cache.db y dawn_cache.db-wal> [salida]

La consola compila los sombreadores una sola vez y los guarda en LocalState\\melee-pc\\dawn_cache.db.
Con el parche de este repositorio, ese archivo vale en cualquier Xbox y con cualquier versión de su
sistema. Para hacerlo:
  1. instala el paquete, ábrelo y espera a que melee.log diga «Known pipelines ready»;
  2. cierra el juego y baja dawn_cache.db y dawn_cache.db-wal a la misma carpeta;
  3. corre este guion y vuelve a empaquetar: empaquetar_uwp.py mete el resultado en el paquete.

El -wal cuenta: sin él faltan los últimos. Hay que rehacerla si cambias de versión de melee-pc o de
uwp-dep: con otra, el juego funciona igual, pero vuelve a compilarlo todo la primera vez.
Los dos archivos bajados no se tocan: se trabaja sobre una copia. Solo biblioteca estándar.
"""
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
SALIDA = Path(__file__).resolve().parent.parent / "package" / "initial_dawn_cache.db"
ESQUEMA = 2          # CACHE_SCHEMA en gpu_cache.cpp


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    origen = Path(sys.argv[1])
    origen = origen / "dawn_cache.db" if origen.is_dir() else origen
    salida = Path(sys.argv[2]) if len(sys.argv) > 2 else SALIDA
    if not origen.is_file():
        raise SystemExit(f"no existe {origen}")
    if not origen.with_name(origen.name + "-wal").is_file():
        print("AVISO: no está dawn_cache.db-wal al lado: puede que falten los últimos sombreadores.")
    with tempfile.TemporaryDirectory() as t:
        copia = Path(t) / origen.name
        for sufijo in ("", "-wal"):
            f = origen.with_name(origen.name + sufijo)
            if f.is_file():
                shutil.copyfile(f, copia.with_name(copia.name + sufijo))
        db = sqlite3.connect(copia)
        esquema = db.execute("SELECT value FROM aurora_schema").fetchall()
        filas = db.execute("SELECT key, value, size, compressed FROM cache ORDER BY key").fetchall()
        db.close()
        if esquema != [(ESQUEMA,)]:
            raise SystemExit(f"esa caché es de otra versión de Aurora (esquema {esquema}, y no {ESQUEMA})")
        nueva = sqlite3.connect(Path(t) / "nueva.db")
        nueva.executescript("PRAGMA journal_mode=DELETE; CREATE TABLE aurora_schema(value INTEGER);"
                            "CREATE TABLE cache (key BLOB PRIMARY KEY NOT NULL, value BLOB NOT NULL,"
                            " size INTEGER NOT NULL, compressed INTEGER NOT NULL);")
        nueva.executemany("INSERT INTO aurora_schema VALUES (?)", esquema)
        nueva.executemany("INSERT INTO cache VALUES (?,?,?,?)", filas)
        nueva.commit()
        nueva.execute("VACUUM")
        estado = nueva.execute("PRAGMA integrity_check").fetchone()[0]
        nueva.close()
        if estado != "ok":
            raise SystemExit(f"la caché nueva no pasa la comprobación de SQLite: {estado}")
        salida.parent.mkdir(parents=True, exist_ok=True)
        tmp = salida.with_name(salida.name + ".tmp")
        shutil.copyfile(Path(t) / "nueva.db", tmp)
        os.replace(tmp, salida)
    print(f"{salida}: {len(filas)} sombreadores, {salida.stat().st_size / 1048576:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
