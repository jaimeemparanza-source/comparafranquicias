#!/usr/bin/env python3
"""Publica un artículo de reserva si hoy no ha salido la edición del diario.

La edición la escribe una tarea de Claude cada mañana (docs/redaccion-automatica.md). Si un día falla, este programa
pasa el primer artículo de contenido/reserva a contenido/actualidad con la fecha de hoy, para que el diario salga.
Lo ejecutan las tareas «Recibir la edición del día» y «Publicar la web» de GitHub:
    python reserva.py           a partir de las 08:00 de Madrid (red de seguridad de la tarea programada)
    python reserva.py --ahora   sin mirar la hora (en el repaso de las 08:20 o a mano)
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from motor import diario  # noqa: E402
from motor.base import RAIZ, ahora_madrid  # noqa: E402
from motor.sitio import Sitio  # noqa: E402

POCOS = 3  # por debajo de estos artículos, avisa


def preparar(texto: str, momento: dt.datetime) -> str:
    """Pone la fecha y la hora de publicación en la cabecera del artículo."""
    hora = max(momento.strftime("%H:%M"), "07:59")
    _, cabecera, cuerpo = texto.replace("\r\n", "\n").split("---\n", 2)
    cabecera = re.sub(r"(?m)^(fecha|hora):.*\n", "", cabecera)
    return f"---\nfecha: {momento.date().isoformat()}\nhora: {hora}\n{cabecera}---\n{cuerpo}"


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    momento = ahora_madrid()
    if "--ahora" not in sys.argv and momento.hour < 8:
        print("Todavía no son las 08:00 en Madrid: la edición aún puede salir.")
        return 0
    S = Sitio(RAIZ, hoy=momento.date())
    de_hoy = [p["titulo"] for p in S.publicadas if p["fecha"] == S.hoy]
    if de_hoy:
        print("La edición de hoy ya ha salido: " + " · ".join(de_hoy))
        return 0
    carpeta = RAIZ / "contenido" / "reserva"
    reserva = sorted(carpeta.glob("*.md"))
    usados = {p["slug"] for p in S.posts}
    for ruta in reserva:
        ident = re.sub(r"^\d+-", "", ruta.stem)
        if ident in usados:
            print(f"::warning::{ruta.name}: ya hay una publicación con esa dirección; se salta.")
            continue
        destino = RAIZ / "contenido" / "actualidad" / f"{S.hoy.isoformat()}-{ident}.md"
        destino.write_text(preparar(ruta.read_text(encoding="utf-8"), momento), encoding="utf-8", newline="\n")
        avisos: list = []
        if not diario.leer(destino, S.sector, {f["slug"]: f for f in S.franquicias}, avisos):
            destino.unlink()
            print("::warning::" + " ".join(avisos))
            continue
        ruta.unlink()
        quedan = len(reserva) - 1
        print(f"Publicado el artículo de reserva «{ident}». Quedan {quedan}.")
        if quedan < POCOS:
            print(f"::warning::Quedan {quedan} artículos en contenido/reserva: conviene escribir más.")
        return 0
    print("::error::Hoy no ha salido la edición y no queda ningún artículo de reserva que se pueda publicar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
