#!/usr/bin/env python3
"""Avisa a Bing y otros buscadores compatibles (IndexNow) de las páginas publicadas hoy.

Solo actúa si config.json tiene publicacion.indexnow_clave. Lo ejecuta la tarea diaria
después de publicar; también se puede lanzar a mano: python avisar_buscadores.py
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from motor.base import RAIZ  # noqa: E402
from motor.sitio import Sitio  # noqa: E402


def main() -> int:
    S = Sitio(RAIZ)
    clave = S.cfg.get("publicacion", {}).get("indexnow_clave", "")
    if not clave:
        print("Sin clave de IndexNow en config.json: no se avisa a los buscadores.")
        return 0
    urls = [S.absoluta("/"), S.absoluta("/actualidad/"), S.absoluta("/rss.xml")]
    urls += [S.absoluta(p["url"]) for p in S.publicadas if p["fecha"] == S.hoy]
    cuerpo = json.dumps({
        "host": S.dominio.split("://", 1)[-1],
        "key": clave,
        "keyLocation": S.absoluta(f"/{clave}.txt"),
        "urlList": urls,
    }).encode("utf-8")
    peticion = urllib.request.Request("https://api.indexnow.org/indexnow", data=cuerpo,
                                      headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(peticion, timeout=20) as r:
            print(f"IndexNow respondió {r.status} para {len(urls)} direcciones.")
    except Exception as e:  # no debe romper la publicación
        print(f"No se pudo avisar a IndexNow: {e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
