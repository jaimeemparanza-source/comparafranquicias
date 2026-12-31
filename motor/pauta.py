"""Lo que la web le da hecho a la redacción automática (docs/redaccion-automatica.md): a qué páginas puede enlazar
un artículo y, para los días sin noticias, qué análisis tocan, con las cifras del directorio ya contadas.
"""
from __future__ import annotations

import re

from .base import RAIZ, euros, porcentaje, slug
from .sitio import mediana

# Marcas con el dato que necesita un análisis para que comparar tenga sentido, y las que caben en su tabla
MINIMO = 6
FILAS = 12
# Días que tienen que pasar para volver sobre la misma pregunta, ya con otras cifras
REPETIR = 180

# Páginas que no dependen del día y que un artículo puede enlazar
PAGINAS = [
    ("/comparador/", "comparador de franquicias, hasta tres marcas a la vez"),
    ("/calculadora-de-rentabilidad/", "calculadora para hacer los números de un local"),
    ("/asistente/", "asistente que propone marcas según tu presupuesto"),
    ("/guia-del-franquiciado/", "guía del franquiciado, de la idea a la apertura"),
    ("/franquicias-por-provincias/", "franquicias por provincias"),
    ("/franquicias-baratas/", "franquicias baratas"),
    ("/franquicias-sin-local/", "franquicias sin local"),
    ("/franquicias-sin-canon/", "franquicias sin canon de entrada"),
    ("/franquicias-internacionales/", "franquicias internacionales"),
    ("/franquicias/", "directorio completo"),
]

# Por cada análisis: la pregunta que responde, la sección, el interés y las columnas de su tabla
ANGULOS = {
    "inversion": ("¿Cuánto cuesta abrir una franquicia de {nombre}?", "oportunidades", 3.0,
                  ("inversion", "canon", "royalty", "local")),
    "sin-canon": ("¿Qué franquicias de {nombre} no cobran canon de entrada?", "oportunidades", 2.6,
                  ("inversion", "royalty", "local")),
    "local-pequeno": ("¿Qué franquicias de {nombre} caben en un local de hasta 60 m²?", "oportunidades", 2.4,
                      ("local", "inversion", "canon")),
    "royalty": ("¿Cuánto se paga cada mes en las franquicias de {nombre}?", "inversion", 1.8,
                ("royalty", "publicidad", "canon")),
    "contrato": ("¿Cuántos años dura el contrato en las franquicias de {nombre}?", "inversion", 1.2,
                 ("contrato", "inversion", "royalty")),
}
COLUMNAS = {
    "inversion": ("Inversión", lambda f: f["_inv_txt"]),
    "canon": ("Canon de entrada", lambda f: f["_canon_txt"]),
    "royalty": ("Royalty", lambda f: f["royalty"]),
    "publicidad": ("Publicidad", lambda f: f["publicidad"]),
    "local": ("Local", lambda f: f["superficie"] or ("No hace falta" if f["_sin_local"] else None)),
    "contrato": ("Contrato", lambda f: f["duracion"]),
}
TRAMOS = [(30000, "hasta 30.000 €"), (60000, "de 30.001 a 60.000 €"), (120000, "de 60.001 a 120.000 €"),
          (250000, "de 120.001 a 250.000 €"), (None, "más de 250.000 €")]


def _anios(f) -> int | None:
    m = re.match(r"\D*(\d+)(?:\s*\+\s*\d+)?\s*años?", f["duracion"] or "")
    return int(m.group(1)) if m else None


# Marcas de un grupo que sirven para cada análisis y orden en que se enseñan
FILTROS = {
    "inversion": (lambda f: f["inversion"] is not None, lambda f: f["inversion"]),
    "sin-canon": (lambda f: f["canon_entrada"] == 0, lambda f: f["inversion"] or 10**9),
    "local-pequeno": (lambda f: f["_m2"] is not None and f["_m2"] <= 60, lambda f: f["_m2"]),
    "royalty": (lambda f: f["_royalty_num"] is not None or f.get("royalty_fijo"), lambda f: f["_royalty_num"] or 0),
    "contrato": (lambda f: _anios(f) is not None, lambda f: _anios(f)),
}


def _grupos(S) -> list:
    """Tipos de negocio y sectores sobre los que se puede escribir: (clave, nombre, sector, dirección, marcas)."""
    grupos = [(t["id"], t["nombre"], t["sector"], t["url"], t["marcas"]) for t in S.tipos]
    grupos += [(f"sector-{s['id']}", s["nombre"].lower(), s["id"], s["url"], s["marcas"]) for s in S.sectores]
    return grupos


def _hechos(angulo: str, nombre: str, todas: list, con: list) -> list:
    """Las cifras del grupo en frases: son las únicas que puede usar el artículo, además de las de su tabla."""
    n = len(con)
    h = [f"El directorio reúne {len(todas)} franquicias de {nombre}."]
    if angulo == "inversion":
        orden = sorted(con, key=lambda f: f["inversion"])
        a, b = orden[0], orden[-1]
        h += [f"De {n} de ellas conocemos la inversión.",
              f"La inversión más baja empieza en {euros(a['inversion'])} ({a['nombre']}) y la más alta, en {euros(b['inversion'])} ({b['nombre']}).",
              f"La mitad de esas {n} marcas empieza en {euros(mediana([f['inversion'] for f in con]))} o menos."]
        desde = 0
        for tope, texto in TRAMOS:
            en = [f["nombre"] for f in orden if f["inversion"] > desde and (tope is None or f["inversion"] <= tope)]
            desde = tope or desde
            if en:
                h.append(f"Con una inversión {'de ' if texto.startswith('más') else ''}{texto}: {len(en)} ({', '.join(en)}).")
    elif angulo == "sin-canon":
        sin = [f["nombre"] for f in con if f["_sin_royalty"]]
        h.append(f"{n} de ellas no cobran canon de entrada: {', '.join(f['nombre'] for f in con)}.")
        if sin:
            h.append(f"Tampoco cobran royalty: {', '.join(sin)}.")
        invs = [f for f in con if f["inversion"] is not None]
        if invs:
            a = min(invs, key=lambda f: f["inversion"])
            h.append(f"De {len(invs)} conocemos también la inversión; la más baja empieza en {euros(a['inversion'])} ({a['nombre']}).")
    elif angulo == "local-pequeno":
        h += [f"{n} de ellas admiten un local de hasta 60 m²: {', '.join(f['nombre'] for f in con)}.",
              f"La que menos espacio pide parte de {min(f['_m2'] for f in con)} m²."]
    elif angulo == "royalty":
        pct = [f["_royalty_num"] for f in con if f["_royalty_num"]]
        sin = [f["nombre"] for f in con if f["_sin_royalty"]]
        fijo = [f["nombre"] for f in con if f.get("royalty_fijo") and not f["_sin_royalty"]]
        h.append(f"De {n} de ellas conocemos el royalty.")
        if pct:
            h.append(f"Cobran un porcentaje {len(pct)}: del {porcentaje(min(pct))} al {porcentaje(max(pct))}.")
        if fijo:
            h.append(f"Cobran una cuota fija al mes {len(fijo)}: {', '.join(fijo)}.")
        if sin:
            h.append(f"No cobran royalty {len(sin)}: {', '.join(sin)}.")
    else:
        cuenta: dict = {}
        for f in con:
            cuenta.setdefault(_anios(f), []).append(f["nombre"])
        h.append(f"De {n} de ellas conocemos la duración del contrato.")
        h += [f"{'Un año' if a == 1 else f'{a} años'}: {len(x)} ({', '.join(x)})." for a, x in sorted(cuenta.items())]
    h += ["Las cifras son orientativas y cambian con el tamaño y el estado del local.",
          "«Sin datos» quiere decir que esa condición no la conocemos, no que no exista."]
    return h


def _usados(S) -> list:
    """Análisis escritos en los últimos meses, del más nuevo al más antiguo: (fecha, ángulo, clave del grupo)."""
    usados = []
    for p in sorted(S.posts, key=lambda x: x["fecha"], reverse=True):
        if (S.hoy - p["fecha"]).days > REPETIR:
            break
        for angulo in ANGULOS:
            if p["tema"].startswith(f"analisis-{angulo}-"):
                usados.append((p["fecha"], angulo, p["tema"][len(f"analisis-{angulo}-"):]))
    return usados


def analisis(S, cuantos: int = 4) -> list:
    """Los próximos análisis: no repite uno ya escrito, ni otro casi igual, y va cambiando de pregunta y de sector."""
    grupos = {g[0]: g for g in _grupos(S)}
    usados = _usados(S)
    hechos = [(a, {f["slug"] for f in grupos[c][4] if FILTROS[a][0](f)}) for _, a, c in usados if c in grupos]
    ultimos = [a for _, a, _ in usados][:2]
    recientes = {p["sector"] for p in S.posts if p["sector"] and abs((S.hoy - p["fecha"]).days) <= 4}
    salida = []
    while len(salida) < cuantos:
        mejor = None
        for clave, nombre, sector, url, todas in grupos.values():
            for angulo, (pregunta, seccion, interes, columnas) in ANGULOS.items():
                vale, orden = FILTROS[angulo]
                con = [f for f in todas if vale(f)]
                ids = {f["slug"] for f in con}
                if len(con) < MINIMO or len(con) > 3 * FILAS:
                    continue
                if any(a == angulo and len(ids & x) >= 0.6 * min(len(ids), len(x)) for a, x in hechos if x):
                    continue
                puntos = interes * min(len(con), FILAS) - 12 * ultimos.count(angulo) - (8 if sector in recientes else 0)
                if mejor is None or puntos > mejor[0]:
                    mejor = (puntos, angulo, clave, nombre, sector, url, todas, sorted(con, key=orden), ids, pregunta, seccion, columnas)
        if mejor is None:
            break
        _, angulo, clave, nombre, sector, url, todas, con, ids, pregunta, seccion, columnas = mejor
        hechos.append((angulo, ids))
        ultimos = [angulo, *ultimos][:2]
        recientes = {sector, *recientes}
        visibles = con
        if len(con) > FILAS:
            # Las que más datos tienen, sin perder la primera ni la última
            medio = sorted(con[1:-1], key=lambda f: -f["_completo"])[:FILAS - 2]
            visibles = [f for f in con if f in medio or f is con[0] or f is con[-1]]
        hermanos = [t for t in S.tipos_por_marcas if t["sector"] == sector and t["url"] != url][:4]
        salida.append({
            "tema": f"analisis-{angulo}-{clave}", "pregunta": pregunta.format(nombre=nombre), "seccion": seccion,
            "sector": sector, "url": url, "hechos": _hechos(angulo, nombre, todas, con),
            "columnas": ["Marca", *(COLUMNAS[c][0] for c in columnas)],
            "filas": [[f["nombre"], f["_url"], *(COLUMNAS[c][1](f) or "Sin datos" for c in columnas)] for f in visibles],
            "enlaces": [[url, f"franquicias de {nombre}"], *([t["url"], f"franquicias de {t['nombre']}"] for t in hermanos)],
        })
    return salida


def pauta(S) -> dict:
    """Lo que acompaña a la lista de publicaciones en /datos/actualidad.json."""
    return {
        "sectores": [{"id": s["id"], "nombre": s["nombre"], "url": s["url"]} for s in S.sectores],
        "tipos": [{"id": t["id"], "nombre": t["nombre"], "url": t["url"], "sector": t["sector"],
                   "sub": [f"{a}/{slug(b)}" for a, b in t["incluye"]]} for t in S.tipos],
        "paginas": [{"url": u, "para": p} for u, p in PAGINAS],
        "analisis": analisis(S),
        "reserva": len(list((RAIZ / "contenido" / "reserva").glob("*.md"))),
    }
