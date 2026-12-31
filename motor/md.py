"""Markdown mínimo y front matter, sin dependencias externas.

Admite: titulares ## a ####, párrafos, listas con viñetas y numeradas, listas de tareas
(- [ ] / - [x]), citas (>), tablas con barras verticales, separadores (---), negrita,
cursiva, código en línea, enlaces y bloques especiales en una línea: {{nombre clave=valor}}.
"""
from __future__ import annotations

import json
import re

from .base import esc, slug, unir_unidades

_FM = re.compile(r"^---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", re.S)
_NUM = re.compile(r"^[\s\d.,€%+\-−×÷]+$")


def front_matter(texto: str):
    """Datos de cabecera («clave: valor», uno por línea) y cuerpo. Una lista va entre corchetes; si es JSON
    (["uno, con coma", "dos"] o [{"titulo": "…"}]) se lee como tal."""
    texto = texto.lstrip("﻿")
    m = _FM.match(texto)
    if not m:
        return {}, texto
    meta = {}
    for linea in m.group(1).splitlines():
        if not linea.strip() or ":" not in linea:
            continue
        clave, _, valor = linea.partition(":")
        valor = valor.strip()
        if valor.startswith("[") and valor.endswith("]"):
            try:
                valor = json.loads(valor)
            except ValueError:
                valor = [v.strip().strip("'\"") for v in valor[1:-1].split(",") if v.strip()]
        elif len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "'\"":
            valor = valor[1:-1]
        meta[clave.strip()] = valor
    return meta, texto[m.end():]


def inline(texto: str, url=None) -> str:
    url = url or (lambda h: h)
    t = esc(unir_unidades(texto))
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)

    def enlace(m):
        etiqueta, destino = m.group(1), m.group(2)
        if destino.startswith(("http://", "https://")):
            return f'<a href="{destino}" rel="noopener" target="_blank">{etiqueta}</a>'
        return f'<a href="{url(destino)}">{etiqueta}</a>'

    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", enlace, t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    return t


def _es_numero(valor: str) -> bool:
    limpio = valor.replace("*", "").strip()
    return bool(limpio) and bool(_NUM.match(limpio)) and any(c.isdigit() for c in limpio)


def _tabla(filas, url) -> str:
    celdas = [[c.strip() for c in f.strip().strip("|").split("|")] for f in filas]
    cabecera = celdas[0]
    cuerpo = [c for c in celdas[1:] if not all(re.fullmatch(r":?-{2,}:?", x.strip()) for x in c)]
    numericas = []
    for i in range(len(cabecera)):
        valores = [fila[i] for fila in cuerpo if i < len(fila)]
        numericas.append(bool(valores) and all(_es_numero(v) for v in valores))
    num = ' class="num"'

    def clase(i):
        return num if i < len(numericas) and numericas[i] else ""

    th = "".join(f'<th scope="col"{clase(i)}>{inline(c, url)}</th>' for i, c in enumerate(cabecera))
    tr = "".join(
        "<tr>" + "".join(f"<td{clase(i)}>{inline(c, url)}</td>" for i, c in enumerate(fila)) + "</tr>"
        for fila in cuerpo)
    return f'<div class="tabla-scroll"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def _item(texto: str, url) -> str:
    m = re.match(r"^\[( |x|X)\]\s+(.*)$", texto)
    if m:
        hecha = " hecha" if m.group(1).lower() == "x" else ""
        return f'<li class="tarea{hecha}"><span class="casilla" aria-hidden="true"></span>{inline(m.group(2), url)}</li>'
    return f"<li>{inline(texto, url)}</li>"


def _parametros(texto: str):
    partes = texto.split()
    nombre, params = (partes[0] if partes else ""), {}
    for p in partes[1:]:
        clave, _, valor = p.partition("=")
        params[clave] = valor
    return nombre, params


def markdown(texto: str, url=None, bloque=None):
    """Convierte Markdown en HTML. Devuelve (html, indice) con los titulares ## para el índice."""
    url = url or (lambda h: h)
    salida, indice = [], []
    parrafo, items, cita, filas = [], [], [], []
    tipo = [None]

    def volcar():
        if parrafo:
            salida.append(f"<p>{inline(' '.join(parrafo), url)}</p>")
            parrafo.clear()
        if items:
            etiqueta = tipo[0] or "ul"
            clase = ' class="lista-tareas"' if all(re.match(r"^\[( |x|X)\]\s", i) for i in items) else ""
            salida.append(f"<{etiqueta}{clase}>" + "".join(_item(i, url) for i in items) + f"</{etiqueta}>")
            items.clear()
        tipo[0] = None
        if cita:
            salida.append("<blockquote><p>" + inline(" ".join(cita), url) + "</p></blockquote>")
            cita.clear()
        if filas:
            salida.append(_tabla(filas, url))
            filas.clear()

    for bruta in texto.replace("\r\n", "\n").split("\n"):
        s = bruta.strip()
        if not s:
            volcar()
            continue
        if s.startswith("{{") and s.endswith("}}"):
            volcar()
            if bloque:
                salida.append(bloque(*_parametros(s[2:-2].strip())))
            continue
        m = re.match(r"^(#{2,4})\s+(.*)$", s)
        if m:
            volcar()
            nivel, titulo = len(m.group(1)), m.group(2).strip()
            ident = slug(re.sub(r"^\d+\.\s*", "", titulo)) or f"seccion-{len(indice) + 1}"
            if nivel == 2:
                indice.append((ident, titulo))
            salida.append(f'<h{nivel} id="{ident}">{inline(titulo, url)}</h{nivel}>')
            continue
        if re.fullmatch(r"(-{3,}|\*{3,})", s):
            volcar()
            salida.append("<hr>")
            continue
        if s.startswith("|"):
            if parrafo or items or cita:
                volcar()
            filas.append(s)
            continue
        m = re.match(r"^[-*]\s+(.*)$", s)
        if m:
            if parrafo or cita or filas or tipo[0] == "ol":
                volcar()
            tipo[0] = "ul"
            items.append(m.group(1))
            continue
        m = re.match(r"^\d+[.)]\s+(.*)$", s)
        if m:
            if parrafo or cita or filas or tipo[0] == "ul":
                volcar()
            tipo[0] = "ol"
            items.append(m.group(1))
            continue
        if s.startswith(">"):
            if parrafo or items or filas:
                volcar()
            cita.append(s.lstrip(">").strip())
            continue
        if items and bruta.startswith(("  ", "\t")):
            items[-1] += " " + s
            continue
        if items or cita or filas:
            volcar()
        parrafo.append(s)
    volcar()
    return "\n".join(salida), indice
