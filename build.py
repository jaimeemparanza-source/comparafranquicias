#!/usr/bin/env python3
"""Genera el sitio estático de Compara Franquicias en la carpeta public/.

Uso:
    python build.py                       publica todo lo que tenga fecha de hoy o anterior
    python build.py --fecha 2026-12-07    simula otro día (para revisar lo programado)
    python build.py --salida dist         cambia la carpeta de salida (por defecto, public)

Las publicaciones con fecha futura quedan programadas: aparecen solas el día que toca
en cuanto se vuelve a generar el sitio (la tarea diaria de GitHub Actions lo hace cada mañana).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from motor import diario, imagenes, paginas, pauta, pictos, seo, ui  # noqa: E402
from motor.base import RAIZ, escribir  # noqa: E402
from motor.sitio import Sitio  # noqa: E402


def archivo_de(ruta: str) -> str:
    if ruta == "/":
        return "index.html"
    if ruta.endswith((".html", ".xml", ".txt", ".json")):
        return ruta.lstrip("/")
    return ruta.strip("/") + "/index.html"


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="Genera el sitio estático.")
    ap.add_argument("--fecha", help="Día a simular (AAAA-MM-DD). Por defecto, hoy en Madrid.")
    ap.add_argument("--salida", default="public", help="Carpeta de salida dentro del proyecto.")
    args = ap.parse_args()
    inicio = time.time()
    S = Sitio(RAIZ, dt.date.fromisoformat(args.fecha) if args.fecha else None)

    nombre_salida = Path(args.salida)
    if nombre_salida.is_absolute() or ".." in nombre_salida.parts or not nombre_salida.parts:
        print("La carpeta de salida debe ser una subcarpeta del proyecto, por ejemplo: public", file=sys.stderr)
        return 1
    salida = RAIZ / nombre_salida
    if salida.exists():
        shutil.rmtree(salida)

    estaticos = RAIZ / "estaticos"
    creadas = imagenes.asegurar_estaticas(S, estaticos / "img")
    shutil.copytree(estaticos, salida / "assets")
    shutil.copyfile(estaticos / "img" / "favicon.svg", salida / "favicon.svg")
    S.version_css = ui.version(estaticos / "css" / "estilos.css")
    S.version_js = ui.version(estaticos / "js" / "app.js")
    sprite = pictos.sprite()
    escribir(salida / "assets" / "img" / "pictos.svg", sprite)
    S.url_pictos = f"{S.url('/assets/img/pictos.svg')}?v={hashlib.sha1(sprite.encode()).hexdigest()[:10]}"
    S.og = imagenes.imagenes_publicaciones(S, salida / "og")
    marcas = paginas.json_franquicias(S)
    escribir(salida / "datos" / "franquicias.json", marcas)
    S.url_marcas = f"{S.url('/datos/franquicias.json')}?v={hashlib.sha1(marcas.encode()).hexdigest()[:10]}"

    lista = paginas.todas(S)
    for pg in lista:
        escribir(salida / archivo_de(pg["ruta"]), pg["html"])

    indexables = sorted(((pg["ruta"], pg["lastmod"]) for pg in lista if pg["indexable"]), key=lambda x: x[0])
    escribir(salida / "sitemap.xml", seo.sitemap(S, indexables))
    escribir(salida / "sitemap-noticias.xml", seo.sitemap_noticias(S))
    escribir(salida / "robots.txt", seo.robots(S))
    escribir(salida / "rss.xml", seo.rss(S, S.publicadas, S.contenidos))
    escribir(salida / "manifest.webmanifest", seo.manifest(S))
    escribir(salida / "llms.txt", seo.llms(S))
    escribir(salida / "datos" / "buscador.json", paginas.json_buscador(S))
    escribir(salida / "datos" / "actualidad.json", diario.json_actualidad(S, pauta.pauta(S)))
    clave = S.cfg.get("publicacion", {}).get("indexnow_clave", "")
    if clave:
        escribir(salida / f"{clave}.txt", clave)

    # Informe
    print(f"OK  {len(lista)} páginas generadas en {salida.relative_to(RAIZ)}/ en {time.time() - inicio:.1f} s (día {S.hoy.isoformat()})")
    print(f"    Publicaciones: {len(S.publicadas)} publicadas, {len(S.programadas)} programadas, {len(S.rumores)} sin confirmar")
    if S.programadas:
        print(f"    Próxima programada: {S.programadas[0]['fecha'].isoformat()} · {S.programadas[0]['titulo']}")
    de_hoy = [p["titulo"] for p in S.publicadas if p["fecha"] == S.hoy]
    print("    Edición de hoy: " + (" · ".join(de_hoy) if de_hoy else "todavía no ha salido (la publica n8n: docs/redaccion-automatica.md)"))
    if creadas:
        print("    Imágenes creadas:", ", ".join(creadas))
    for aviso in S.avisos:
        print("AVISO ", aviso)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
