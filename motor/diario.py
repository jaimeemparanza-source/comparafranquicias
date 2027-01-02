"""Actualidad Franquicias: secciones del diario, lectura y control de cada publicación y vida de lo no confirmado.

Cómo se escribe una publicación, y quién lo hace cada mañana: docs/redaccion-automatica.md.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from .base import unir_unidades
from .md import front_matter

# Las que llevan «diario» son las secciones de noticias; las demás, contenido que no depende del día.
# «noticias» conserva su clave y su dirección (/actualidad/noticias/), pero se llama Mercado.
CATEGORIAS = {
    "aperturas": {"nombre": "Aperturas", "singular": "Aperturas", "diario": True, "titulo": "Aperturas de franquicias en España",
                  "desc": "Qué marcas abren, dónde y con cuántos locales. También los cierres y los cambios de local."},
    "marcas": {"nombre": "Marcas", "singular": "Marcas", "diario": True, "titulo": "Noticias de marcas de franquicia",
               "desc": "Planes de expansión, formatos nuevos y movimientos de las marcas que franquician en España."},
    "inversion": {"nombre": "Inversión", "singular": "Inversión", "diario": True, "titulo": "Inversión en franquicias: operaciones y capital",
                  "desc": "Compras, ventas, entrada de socios, financiación y condiciones para invertir en una franquicia."},
    "oportunidades": {"nombre": "Oportunidades", "singular": "Oportunidades", "diario": True, "titulo": "Oportunidades de franquicia en España",
                      "desc": "Marcas que buscan franquiciados, zonas con hueco y modelos para empezar."},
    "noticias": {"nombre": "Mercado", "singular": "Mercado", "diario": True, "titulo": "El mercado de la franquicia: datos, normas y ferias",
                 "desc": "Datos del sector, normas, ferias y tendencias que afectan a quien tiene o busca una franquicia."},
    "reportajes": {"nombre": "Reportajes", "singular": "Reportaje", "titulo": "Reportajes de franquicias",
                   "desc": "Análisis de sectores, tendencias y oportunidades de inversión."},
    "rankings": {"nombre": "Rankings", "singular": "Ranking", "titulo": "Artículos con rankings de franquicias",
                 "desc": "Listas elaboradas con los datos del directorio, siempre con el criterio explicado."},
    "guias": {"nombre": "Guías", "singular": "Guía", "titulo": "Guías de franquicias",
              "desc": "Conceptos, trámites y consejos prácticos para elegir y abrir una franquicia."},
    "entrevistas": {"nombre": "Entrevistas", "singular": "Entrevista", "titulo": "Entrevistas de franquicias",
                    "desc": "Fundadores y directores de expansión explican su modelo, sus cifras y sus planes."},
    "historias": {"nombre": "Historias", "singular": "Historia", "titulo": "Historias de franquicias",
                  "desc": "Franquiciados que cuentan cómo abrieron su negocio y qué aprendieron por el camino."},
}
DIARIO = [k for k, v in CATEGORIAS.items() if v.get("diario")]

# Texto de la etiqueta de cada estado. Lo confirmado no lleva: es lo normal.
ESTADOS = {"confirmada": "", "sin-confirmar": "Sin confirmar", "analisis": "Análisis"}
DESENLACES = {"confirmado": "Confirmado", "desmentido": "Desmentido"}
# Días que lo no confirmado sigue en la sección si no hay novedades
DIAS_RUMOR = 60
AVISO_IA = "Texto elaborado con inteligencia artificial y publicado sin revisión humana previa."
# Caracteres, entre todos sus párrafos, del resumen para LinkedIn
LARGO_LINKEDIN = (180, 750)

# Direcciones dentro de /actualidad/ que no puede usar una publicación
RESERVADOS = set(CATEGORIAS) | {"sin-confirmar", "archivo"}

_ENLACE = re.compile(r"\[[^\]]*\]\([^)]*\)")


def _si(valor) -> bool:
    return str(valor or "").strip().lower() in ("si", "sí", "true", "1")


def _lista(valor) -> list:
    if isinstance(valor, list):
        return valor
    return [x.strip() for x in str(valor or "").split(",") if x.strip()]


def _breves(valor, marcas: dict) -> list:
    """Noticias cortas de la edición: título, una o dos frases y, si la hay, la marca con ficha."""
    salida = []
    for b in valor if isinstance(valor, list) else []:
        if not isinstance(b, dict) or not b.get("titulo") or not b.get("texto"):
            continue
        estado = b.get("estado") if b.get("estado") in ("confirmada", "sin-confirmar") else "confirmada"
        salida.append({"titulo": unir_unidades(str(b["titulo"]).strip()), "texto": unir_unidades(str(b["texto"]).strip()),
                       "estado": estado, "marca": marcas.get(str(b.get("marca") or ""))})
    return salida


def _linkedin(valor) -> tuple:
    """Resumen para LinkedIn: (párrafos, por qué no vale). Lo que lo acompaña lo pone texto_linkedin."""
    parrafos = [unir_unidades(" ".join(str(x).split())) for x in (valor if isinstance(valor, list) else [valor or ""]) if str(x).strip()]
    largo, (minimo, maximo) = sum(map(len, parrafos)), LARGO_LINKEDIN
    if not parrafos:
        return [], ""
    if len(parrafos) > 3 or not minimo <= largo <= maximo:
        return [], f"tiene {len(parrafos)} párrafos y {largo} caracteres, y debe tener hasta tres párrafos y de {minimo} a {maximo} caracteres"
    if any(re.search(r"<\s*/?\s*[a-z][^>]*>|https?://|www\.|\]\(|\*\*|(?:^|\s)#\w", x, re.I) for x in parrafos):
        return [], "lleva código, enlaces, negritas o hashtags"
    if any(not re.match(r"[«¿¡]*[A-ZÁÉÍÓÚÜÑ\d]", x) or not re.search(r"[.?!]»?$", x) for x in parrafos):
        return [], "cada párrafo debe llevar frases completas, de mayúscula a punto"
    return parrafos, ""


def _defecto(p) -> str:
    """Por qué una publicación automática no puede salir. Vacío si está bien."""
    if not p["resumen"]:
        return "falta el resumen"
    if len(p["titulo"]) > 160:
        return "el título es demasiado largo"
    if len(re.findall(r"\w+", p["cuerpo"])) < 120:
        return "el texto es demasiado corto"
    textos = [p["titulo"], p["resumen"], p["cuerpo"], *p["claves"], *(b["titulo"] + b["texto"] for b in p["breves"])]
    if any(re.search(r"<\s*/?\s*[a-z][^>]*>", t, re.I) for t in textos):
        return "lleva código HTML"
    if any(re.search(r"https?://|www\.", t, re.I) for t in textos):
        return "enlaza o cita direcciones de otras webs"
    return ""


def leer(ruta: Path, sectores: dict, marcas: dict, avisos: list) -> dict | None:
    """Lee un archivo de contenido/actualidad. Si no se puede publicar, lo anota en avisos y devuelve None:
    una publicación mal hecha no debe impedir que salga el resto de la web."""
    meta, cuerpo = front_matter(ruta.read_text(encoding="utf-8"))
    try:
        fecha = dt.date.fromisoformat(str(meta.get("fecha", ""))[:10])
    except ValueError:
        avisos.append(f"{ruta.name}: falta la fecha o no tiene el formato AAAA-MM-DD; se omite.")
        return None
    if not meta.get("titulo"):
        avisos.append(f"{ruta.name}: falta el título; se omite.")
        return None
    categoria = meta.get("categoria", "noticias")
    if categoria not in CATEGORIAS:
        avisos.append(f"{ruta.name}: categoría desconocida '{categoria}', se usa 'noticias'.")
        categoria = "noticias"
    sector = meta.get("sector") or None
    if sector and sector not in sectores:
        avisos.append(f"{ruta.name}: sector desconocido '{sector}'.")
        sector = None
    estado = meta.get("estado") or "confirmada"
    if estado not in ESTADOS:
        # Ante la duda, la etiqueta más prudente
        avisos.append(f"{ruta.name}: estado desconocido '{estado}', se marca como 'sin-confirmar'.")
        estado = "sin-confirmar"
    fichas = []
    for s in _lista(meta.get("marcas")):
        if s in marcas and marcas[s] not in fichas:
            fichas.append(marcas[s])
        elif s not in marcas:
            avisos.append(f"{ruta.name}: la marca '{s}' no está en el directorio.")
    claves = meta.get("claves") or []
    linkedin, motivo = _linkedin(meta.get("linkedin"))
    if motivo:
        avisos.append(f"{ruta.name}: el resumen para LinkedIn no vale: {motivo}.")
    hora = str(meta.get("hora") or "")
    ident = meta.get("slug") or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", ruta.stem)
    p = {
        "slug": ident,
        "archivo": ruta.name,
        "titulo": unir_unidades(meta["titulo"]),
        "titulo_seo": meta.get("titulo_seo") or "",
        "fecha": fecha,
        "hora": hora if re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", hora) else "",
        "categoria": categoria,
        "sector": sector,
        "estado": estado,
        "resumen": unir_unidades(meta.get("resumen", "")),
        "gancho": meta.get("gancho") or meta.get("resumen", ""),
        "destacado": meta.get("destacado") or CATEGORIAS[categoria]["singular"],
        "claves": [unir_unidades(str(x).strip()) for x in (claves if isinstance(claves, list) else [claves]) if str(x).strip()],
        "linkedin": linkedin,
        "breves": _breves(meta.get("breves"), marcas),
        "marcas": fichas,
        "ambito": meta.get("ambito") or "espana",
        "tema": meta.get("tema") or "",
        "ia": _si(meta.get("ia")),
        "portada": _si(meta.get("portada")),
        "fuentes": [x for x in (meta.get("fuentes") if isinstance(meta.get("fuentes"), list) else [])
                    if isinstance(x, dict) and str(x.get("url", "")).startswith("https://")],
        "resuelve": meta.get("resuelve") or "",
        "desenlace": meta.get("desenlace") or "",
        "correccion": unir_unidades(meta.get("correccion") or ""),
        "autor": meta.get("autor") or "Redacción",
        "patrocinado": _si(meta.get("patrocinado")),
        "cuerpo": cuerpo,
        "url": f"/actualidad/{ident}/",
        # Los rellena seguir(): en qué quedó lo que se publicó sin confirmar
        "desenlace_post": None,
        "caducado": False,
    }
    if p["ia"]:
        motivo = _defecto(p)
        if motivo:
            avisos.append(f"{ruta.name}: no se publica porque {motivo}.")
            return None
    return p


def seguir(S) -> None:
    """Relaciona lo publicado sin confirmar con la noticia que lo confirma o lo desmiente, y caduca lo que lleva
    demasiado tiempo sin novedades. Deja en S.rumores los que siguen abiertos."""
    por_slug = {p["slug"]: p for p in S.publicadas}
    for q in S.publicadas:
        r = por_slug.get(q["resuelve"])
        if r and r is not q and r["estado"] == "sin-confirmar" and q["desenlace"] in DESENLACES and q["fecha"] >= r["fecha"]:
            r["desenlace_post"] = q
    for p in S.publicadas:
        vieja = (S.hoy - p["fecha"]).days > DIAS_RUMOR
        if vieja:
            p["breves"] = [b for b in p["breves"] if b["estado"] != "sin-confirmar"]
        p["caducado"] = p["estado"] == "sin-confirmar" and not p["desenlace_post"] and vieja
        if p["desenlace_post"] or p["caducado"]:
            p["titulo_seo"] = ""  # el título para buscadores suele acabar en «sin confirmar», y eso ya no es verdad
    S.rumores = [p for p in S.publicadas if p["estado"] == "sin-confirmar" and not p["desenlace_post"] and not p["caducado"]]


def etiqueta(p) -> tuple:
    """(clase, texto) de la etiqueta de estado de una publicación; ("", "") si no lleva."""
    if p["estado"] == "sin-confirmar":
        if p["desenlace_post"]:
            d = p["desenlace_post"]["desenlace"]
            return ("si" if d == "confirmado" else "no", DESENLACES[d])
        return ("no", "No se confirmó") if p["caducado"] else ("rumor", ESTADOS["sin-confirmar"])
    return ("analisis", ESTADOS["analisis"]) if p["estado"] == "analisis" else ("", "")


def con_enlaces(p) -> str:
    """Texto de la publicación con la primera mención de cada marca enlazada a su ficha."""
    lineas = p["cuerpo"].split("\n")
    for f in sorted(p["marcas"], key=lambda x: -len(x["nombre"])):
        if f"]({f['_url']})" in p["cuerpo"]:
            continue
        patron = re.compile(r"(?<![\w/\[-])" + re.escape(f["nombre"]) + r"(?![\w\]-])")
        for i, linea in enumerate(lineas):
            if not linea.strip() or linea.lstrip()[0] in "#|{>":
                continue
            ocupado = [m.span() for m in _ENLACE.finditer(linea)]
            m = next((m for m in patron.finditer(linea) if not any(a <= m.start() < b for a, b in ocupado)), None)
            if m:
                lineas[i] = f"{linea[:m.start()]}[{m.group(0)}]({f['_url']}){linea[m.end():]}"
                break
    return "\n".join(lineas)


def texto_linkedin(S, p) -> str:
    """La publicación de LinkedIn, lista para enviar: titular, resumen, dirección de la noticia y avisos.
    Si no hay un resumen escrito para LinkedIn, lleva el de la web y las claves."""
    titulo = f"{ESTADOS['sin-confirmar']}: {p['titulo']}" if p["estado"] == "sin-confirmar" else p["titulo"]
    resumen = p["linkedin"] or [p["resumen"], "\n".join(f"• {c}" for c in p["claves"])]
    que = "Análisis completo" if p["estado"] == "analisis" else "Noticia completa" if p["categoria"] in DIARIO else "Artículo completo"
    avisos = ["Contenido patrocinado." if p["patrocinado"] else "", AVISO_IA if p["ia"] else ""]
    return "\n\n".join(x for x in (titulo, *resumen, f"{que}: {S.absoluta(p['url'])}", *avisos) if x)


def json_actualidad(S, pauta: dict) -> str:
    """Lo publicado en los últimos meses, para que la redacción automática no se repita y siga lo no confirmado, y la
    pauta que le prepara la web (motor/pauta.py). Lo de los últimos días lleva además lo que se publica en LinkedIn."""
    items = [{"slug": p["slug"], "titulo": p["titulo"], "fecha": p["fecha"].isoformat(), "seccion": p["categoria"],
              "estado": p["estado"], "abierto": p in S.rumores, "sector": p["sector"] or "", "tema": p["tema"],
              "marcas": [f["slug"] for f in p["marcas"]], "resumen": p["resumen"], "url": S.absoluta(p["url"]),
              "breves": [b["titulo"] for b in p["breves"]],
              **({"linkedin": texto_linkedin(S, p), "imagen": S.absoluta(S.og.get(p["slug"], "/assets/img/og-por-defecto.png"))}
                 if (S.hoy - p["fecha"]).days < 3 else {})}
             for p in S.publicadas[:120]]
    return json.dumps({"hoy": S.hoy.isoformat(), "publicaciones": items, **pauta}, ensure_ascii=False, separators=(",", ":"))
