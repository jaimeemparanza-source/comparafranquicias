"""Utilidades comunes del generador."""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import unicodedata
from pathlib import Path


def ruta_larga(p: Path) -> Path:
    """En Windows añade el prefijo \\\\?\\ para admitir rutas de más de 260 caracteres."""
    if os.name != "nt":
        return p
    s = str(Path(p).absolute())
    if s.startswith("\\\\?\\"):
        return Path(s)
    if s.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + s[2:])
    return Path("\\\\?\\" + s)


RAIZ = ruta_larga(Path(__file__).resolve().parent.parent)

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

_VACIAS = {"la", "el", "los", "las", "de", "del", "y", "en", "&"}


def esc(valor) -> str:
    return html.escape("" if valor is None else str(valor), quote=True)


def slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii")
    return t.lower()


def miles(n) -> str:
    if isinstance(n, float) and not n.is_integer():
        entero, dec = f"{n:,.1f}".split(".")
        return entero.replace(",", ".") + "," + dec
    return f"{int(round(n)):,}".replace(",", ".")


def porcentaje(n) -> str:
    """7.25 -> «7,25 %»; 5.0 -> «5 %»."""
    return f"{round(float(n), 2):g}".replace(".", ",") + "\u00a0%"


def minuscula(texto: str) -> str:
    """Pone en minúscula la primera letra, salvo que empiece por una sigla."""
    if not texto or texto[:2].isupper():
        return texto or ""
    return texto[0].lower() + texto[1:]


def frase_inversion(texto: str) -> str:
    """«inversión» seguida del importe, con la preposición que le corresponde: «inversión de unos 190.000 €»."""
    importe = minuscula(texto)
    if importe.startswith("sin inversión"):
        return importe
    return f"inversión {'de ' if re.match(r'(unos|unas|menos de|más de) ', importe) else ''}{importe}"


def euros(n) -> str:
    return f"{miles(n)}\u00a0€"


def unir_unidades(texto):
    """Pone un espacio de no separación entre una cifra y su unidad («54.000 €», «6 %»)
    para que el navegador no las parta al final de una línea."""
    if not isinstance(texto, str):
        return texto
    return re.sub(r"(\d) (€|%)", "\\1\u00a0\\2", texto)


def fecha_larga(d: dt.date) -> str:
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def fecha_corta(d: dt.date) -> str:
    return f"{d.day} {MESES_CORTOS[d.month - 1]} {d.year}"


def leer_json(ruta: Path):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def escribir(ruta: Path, contenido) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(contenido, (bytes, bytearray)):
        ruta.write_bytes(bytes(contenido))
    else:
        ruta.write_text(contenido, encoding="utf-8", newline="\n")


def ahora_madrid() -> dt.datetime:
    """Fecha y hora de Madrid. Sin base de datos de zonas horarias calcula el horario de verano europeo."""
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("Europe/Madrid"))
    except Exception:
        utc = dt.datetime.now(dt.timezone.utc)

        def ultimo_domingo(mes: int) -> dt.datetime:
            d = dt.datetime(utc.year, mes, 31, 1, tzinfo=dt.timezone.utc)
            return d - dt.timedelta(days=(d.weekday() + 1) % 7)

        verano = ultimo_domingo(3) <= utc < ultimo_domingo(10)
        return utc.astimezone(dt.timezone(dt.timedelta(hours=2 if verano else 1)))


def iniciales(nombre: str) -> str:
    palabras = [p for p in re.split(r"\s+", nombre) if p and p.lower() not in _VACIAS]
    if not palabras:
        return nombre[:2].upper()
    if len(palabras) == 1:
        return palabras[0][:2].upper()
    segunda = palabras[1] if palabras[1].isdigit() else palabras[1][0]
    return (palabras[0][0] + segunda).upper()


def tiempo_lectura(texto: str) -> int:
    return max(1, round(len(re.findall(r"\w+", texto)) / 200))
