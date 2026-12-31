#!/usr/bin/env python3
"""Crea el borrador de una publicación escrita a mano para Actualidad Franquicias.

La edición diaria la escribe una tarea de Claude (docs/redaccion-automatica.md). El día que ya hay una
publicación con esa fecha no escribe otra: solo pide que salga a su hora.

Uso:
    python nueva_publicacion.py "Título de la publicación" --categoria guias --sector hosteleria
    python nueva_publicacion.py "Título" --fecha 2026-12-15

Sin --fecha busca el primer día libre a partir de mañana.
Crea contenido/actualidad/AAAA-MM-DD-titulo.md. Los campos que admite están en el README.
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from motor.base import RAIZ, ahora_madrid, leer_json, slug  # noqa: E402
from motor.sitio import CATEGORIAS  # noqa: E402


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="Crea el borrador de la siguiente publicación.")
    ap.add_argument("titulo")
    ap.add_argument("--categoria", default="guias", choices=list(CATEGORIAS))
    ap.add_argument("--sector", default="", help="Identificador del sector (ver datos/sectores.json), opcional.")
    ap.add_argument("--fecha", help="Día de publicación (AAAA-MM-DD). Por defecto, el primer día libre.")
    a = ap.parse_args()

    sectores = {s["id"] for s in leer_json(RAIZ / "datos" / "sectores.json")}
    if a.sector and a.sector not in sectores:
        print(f"Sector desconocido: {a.sector}. Opciones: {', '.join(sorted(sectores))}")
        return 1
    carpeta = RAIZ / "contenido" / "actualidad"
    ocupadas = {p.name[:10] for p in carpeta.glob("*.md")}
    if a.fecha:
        fecha = dt.date.fromisoformat(a.fecha)
    else:
        fecha = ahora_madrid().date() + dt.timedelta(days=1)
        while fecha.isoformat() in ocupadas:
            fecha += dt.timedelta(days=1)

    ruta = carpeta / f"{fecha.isoformat()}-{slug(a.titulo)[:70].strip('-')}.md"
    if ruta.exists():
        print(f"Ya existe: {ruta.relative_to(RAIZ)}")
        return 1
    ruta.write_text(f"""---
titulo: {a.titulo}
fecha: {fecha.isoformat()}
categoria: {a.categoria}
sector: {a.sector}
resumen: Resume la noticia en una o dos frases. Aparece en Google y en las tarjetas de la web.
destacado: Texto corto para la portada
---

Primer párrafo: el contexto en dos o tres frases.

## Primera idea

Desarrolla la idea con ejemplos concretos.

## Segunda idea

- Punto clave
- Punto clave
- Punto clave

## Siguiente paso

Termina con una acción y un enlace del portal, por ejemplo la [calculadora](/calculadora-de-rentabilidad/).
""", encoding="utf-8", newline="\n")
    print(f"Creada {ruta.relative_to(RAIZ)}: se publicará el {fecha.isoformat()}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
