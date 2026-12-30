#!/usr/bin/env python3
"""Avisa a Bing y otros buscadores compatibles (IndexNow) de las páginas publicadas.

Solo actúa si config.json tiene publicacion.indexnow_clave y la web no está en modo de prueba.
La tarea diaria lo ejecuta después de publicar y avisa de la portada, el diario, las noticias
del día y sus secciones. Para avisar de todas las páginas del mapa del sitio (por ejemplo, al
estrenar la web): python avisar_buscadores.py --todas
"""
from __future__ import annotations

import json
import re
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
    if S.demo:
        print("La web está en modo de prueba y no se puede indexar: no se avisa a los buscadores.")
        return 0
    if "--todas" in sys.argv:
        sitemap = (RAIZ / "public" / "sitemap.xml").read_text(encoding="utf-8")
        urls = re.findall(r"<loc>([^<]+)</loc>", sitemap)
    else:
        de_hoy = [p for p in S.publicadas if p["fecha"] == S.hoy]
        rutas = ["/", "/actualidad/", "/rss.xml"] + [p["url"] for p in de_hoy] + [f"/actualidad/{p['categoria']}/" for p in de_hoy]
        # Lo que hoy se confirma o se desmiente cambia también la página de la noticia anterior
        rutas += [p["url"] for p in S.publicadas if p["desenlace_post"] in de_hoy]
        if any(p["estado"] == "sin-confirmar" or p["resuelve"] for p in de_hoy):
            rutas.append("/actualidad/sin-confirmar/")
        urls = [S.absoluta(r) for r in dict.fromkeys(rutas)]
    cuerpo = json.dumps({
        "host": S.dominio.split("://", 1)[-1],
        "key": clave,
        "keyLocation": S.absoluta(f"/{clave}.txt"),
        "urlList": urls,
    }).encode("utf-8")
    peticion = urllib.request.Request("https://api.indexnow.org/indexnow", data=cuerpo,
                                      headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(peticion, timeout=30) as r:
            print(f"IndexNow respondió {r.status} para {len(urls)} direcciones.")
    except Exception as e:  # no debe romper la publicación
        print(f"No se pudo avisar a IndexNow: {e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
