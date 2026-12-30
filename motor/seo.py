"""Datos estructurados (schema.org), sitemap, RSS, robots, manifest y llms.txt."""
from __future__ import annotations

import datetime as dt
import json
from email.utils import format_datetime
from urllib.parse import urlsplit

from .base import esc, euros
from .diario import DIARIO, etiqueta
from .sitio import CATEGORIAS, COLECCIONES


def fecha_hora_madrid(fecha: dt.date, hora: str = "08:00") -> dt.datetime:
    h, m = (int(x) for x in hora.split(":"))
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime(fecha.year, fecha.month, fecha.day, h, m, tzinfo=ZoneInfo("Europe/Madrid"))
    except Exception:
        def ultimo_domingo(mes):
            d = dt.date(fecha.year, mes, 31)
            return d - dt.timedelta(days=(d.weekday() + 1) % 7)
        verano = ultimo_domingo(3) <= fecha < ultimo_domingo(10)
        return dt.datetime(fecha.year, fecha.month, fecha.day, h, m,
                           tzinfo=dt.timezone(dt.timedelta(hours=2 if verano else 1)))


def _editor(S) -> dict:
    return {"@type": "Organization", "name": S.nombre, "url": S.absoluta("/"),
            "logo": {"@type": "ImageObject", "url": S.absoluta("/assets/img/icono-512.png"), "width": 512, "height": 512}}


def organizacion(S) -> dict:
    c = S.cfg["contacto"]
    punto = {"@type": "ContactPoint", "contactType": "customer support", "email": c["email"],
             "areaServed": "ES", "availableLanguage": "es"}
    if c.get("telefono"):
        punto["telephone"] = c["telefono"]
    d = {"@context": "https://schema.org", "@type": "Organization", "@id": S.absoluta("/#organizacion"),
         "name": S.nombre, "url": S.absoluta("/"), "logo": S.absoluta("/assets/img/icono-512.png"),
         "description": S.cfg.get("descripcion", ""), "email": c["email"], "contactPoint": [punto]}
    redes = [u for u in S.cfg.get("redes", {}).values() if u]
    if redes:
        d["sameAs"] = redes
    return d


def sitio_web(S) -> dict:
    return {"@context": "https://schema.org", "@type": "WebSite", "@id": S.absoluta("/#web"),
            "name": S.nombre, "url": S.absoluta("/"), "inLanguage": "es-ES",
            "publisher": {"@id": S.absoluta("/#organizacion")},
            "potentialAction": {"@type": "SearchAction",
                                "target": {"@type": "EntryPoint", "urlTemplate": S.absoluta("/buscar/") + "?q={search_term_string}"},
                                "query-input": "required name=search_term_string"}}


def migas(S, items) -> dict:
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": S.absoluta(r)}
                                for i, (n, r) in enumerate(items, 1)]}


def lista(S, nombre, franquicias, vistas=None) -> dict:
    """Lista de marcas. vistas: las que van pintadas en la página, si no son todas."""
    return {"@context": "https://schema.org", "@type": "ItemList", "name": nombre,
            "numberOfItems": len(franquicias),
            "itemListElement": [{"@type": "ListItem", "position": i, "url": S.absoluta(f["_url"]), "name": f["nombre"]}
                                for i, f in enumerate(vistas or franquicias, 1)]}


def coleccion(S, nombre, ruta, descripcion, items) -> dict:
    """Página que agrupa otras páginas (p. ej. /sectores/). items: lista de (nombre, ruta)."""
    return {"@context": "https://schema.org", "@type": "CollectionPage", "name": nombre, "url": S.absoluta(ruta),
            "description": descripcion, "inLanguage": "es-ES", "isPartOf": {"@id": S.absoluta("/#web")},
            "mainEntity": {"@type": "ItemList", "numberOfItems": len(items),
                           "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "url": S.absoluta(r)}
                                               for i, (n, r) in enumerate(items, 1)]}}


def servicio_asesoria(S, ruta, titulo, descripcion) -> dict:
    """La página de asesoramiento describe un servicio que presta la consultora de config.json, no este portal."""
    a = S.asesoria
    partes = urlsplit(a.get("url") or "")
    proveedor = {"@type": "Organization", "name": a.get("nombre") or ""}
    if partes.scheme and partes.netloc:
        proveedor["url"] = f"{partes.scheme}://{partes.netloc}/"
    return {"@context": "https://schema.org", "@type": "WebPage", "name": titulo, "url": S.absoluta(ruta),
            "description": descripcion, "inLanguage": "es-ES", "isPartOf": {"@id": S.absoluta("/#web")},
            "about": {"@type": "Service", "name": "Asesoramiento para invertir en una franquicia",
                      "serviceType": "Asesoramiento a inversores en franquicias",
                      "areaServed": {"@type": "Country", "name": "España"}, "provider": proveedor}}


def ficha(S, f) -> dict:
    # Sin la web de la marca, por decisión del titular (README, «Datos de las marcas»)
    marca = {"@type": "Organization", "name": f["nombre"]}
    if f.get("_logo"):
        marca["logo"] = f["_logo"]["abs"]
    if f.get("fundacion"):
        marca["foundingDate"] = str(f["fundacion"])
    if f.get("empresa"):
        marca["parentOrganization"] = {"@type": "Organization", "name": f["empresa"]}
    d = {"@context": "https://schema.org", "@type": "WebPage", "name": f"Franquicia {f['nombre']}",
         "url": S.absoluta(f["_url"]), "inLanguage": "es-ES", "description": f["lema"], "about": marca}
    if f.get("_consultado"):
        d["dateModified"] = f["_consultado"].isoformat()
    return d


def momento(p) -> dt.datetime:
    """Fecha y hora de Madrid en que se publica."""
    return fecha_hora_madrid(p["fecha"], p["hora"])


def cambio(p) -> dt.datetime:
    """Última vez que cambió lo que dice la página: si no estaba confirmada, el día en que se supo en qué quedó."""
    return momento(p["desenlace_post"]) if p["desenlace_post"] else momento(p)


def articulo(S, p, imagen) -> dict:
    d = {"@context": "https://schema.org", "@type": "NewsArticle" if p["categoria"] in DIARIO and p["estado"] != "analisis" else "Article",
         "headline": p["titulo"][:110], "description": p["resumen"], "datePublished": momento(p).isoformat(),
         "dateModified": cambio(p).isoformat(), "inLanguage": "es-ES", "articleSection": CATEGORIAS[p["categoria"]]["nombre"],
         "image": [S.absoluta(imagen)],
         "mainEntityOfPage": S.absoluta(p["url"]), "isAccessibleForFree": True,
         "author": {"@type": "Organization", "name": f"Redacción de {S.nombre}", "url": S.absoluta("/politica-editorial/")},
         "publisher": {**_editor(S), "publishingPrinciples": S.absoluta("/politica-editorial/")}}
    if p["marcas"]:
        d["about"] = [{"@type": "Organization", "name": f["nombre"], "url": S.absoluta(f["_url"])} for f in p["marcas"]]
    return d


def sitemap_noticias(S) -> str:
    """Mapa del sitio para noticias: solo admite las de los dos últimos días. Sin las que no están confirmadas."""
    filas = "".join(
        f"  <url><loc>{esc(S.absoluta(p['url']))}</loc><news:news><news:publication><news:name>{esc(S.nombre)}</news:name>"
        f"<news:language>es</news:language></news:publication><news:publication_date>{momento(p).isoformat()}</news:publication_date>"
        f"<news:title>{esc(p['titulo'])}</news:title></news:news></url>\n"
        for p in S.publicadas if p["categoria"] in DIARIO and p["estado"] != "sin-confirmar" and (S.hoy - p["fecha"]).days <= 1)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n'
            + filas + "</urlset>\n")


def faq(S, faqs) -> dict:
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": x["p"], "acceptedAnswer": {"@type": "Answer", "text": x["r"]}}
                           for x in faqs]}


def sitemap(S, entradas) -> str:
    filas = "".join(f"  <url><loc>{esc(S.absoluta(r))}</loc><lastmod>{d.isoformat()}</lastmod></url>\n"
                    for r, d in entradas)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + filas + "</urlset>\n")


def _absolutizar(S, html: str) -> str:
    return html.replace('href="/', f'href="{S.dominio}/').replace("]]>", "]]]]><![CDATA[>")


def rss(S, posts, contenidos) -> str:
    items = []
    for p in posts[:30]:
        url = esc(S.absoluta(p["url"]))
        estado = f"{etiqueta(p)[1]}: " if p["estado"] == "sin-confirmar" else ""
        items.append(
            f"<item><title>{estado}{esc(p['titulo'])}</title><link>{url}</link><guid isPermaLink=\"true\">{url}</guid>"
            f"<pubDate>{format_datetime(momento(p))}</pubDate><category>{CATEGORIAS[p['categoria']]['nombre']}</category>"
            f"<description>{esc(p['resumen'])}</description>"
            f"<content:encoded><![CDATA[{_absolutizar(S, contenidos.get(p['slug'], ''))}]]></content:encoded></item>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">\n'
            "<channel>\n"
            f"<title>Actualidad Franquicias, de {esc(S.nombre)}</title>\n<link>{esc(S.absoluta('/actualidad/'))}</link>\n"
            "<description>Noticias de franquicias en España: marcas, aperturas, inversión y oportunidades, cada mañana.</description>\n"
            "<language>es-es</language>\n"
            f"<lastBuildDate>{format_datetime(S.ahora)}</lastBuildDate>\n"
            f'<atom:link href="{esc(S.absoluta("/rss.xml"))}" rel="self" type="application/rss+xml"/>\n'
            + "\n".join(items) + "\n</channel>\n</rss>\n")


def robots(S) -> str:
    return (f"User-agent: *\nAllow: /\n\nSitemap: {S.absoluta('/sitemap.xml')}\n"
            f"Sitemap: {S.absoluta('/sitemap-noticias.xml')}\n")


def manifest(S) -> str:
    return json.dumps({
        "name": S.nombre, "short_name": "Compara", "lang": "es",
        "start_url": S.url("/"), "scope": S.url("/"), "display": "standalone",
        "background_color": "#f5f7fb", "theme_color": "#0b1b33",
        "icons": [{"src": S.url("/assets/img/icono-192.png"), "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
                  {"src": S.url("/assets/img/icono-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}],
    }, ensure_ascii=False, indent=2)


def llms(S) -> str:
    lineas = [f"# {S.nombre}", "", f"> {S.cfg.get('descripcion', '')}", "", "## Secciones principales",
              f"- [Directorio de franquicias]({S.absoluta('/franquicias/')}): todas las marcas con buscador y filtros por sector, inversión, perfil y condiciones.",
              f"- [Sectores]({S.absoluta('/sectores/')}): los sectores con marcas, cuántas tiene cada uno y su inversión mínima.",
              f"- [Comparador]({S.absoluta('/comparador/')}): hasta tres marcas dato a dato; acepta ?f=marca1,marca2,marca3.",
              f"- [Franquicias por provincias]({S.absoluta('/franquicias-por-provincias/')}): marcas que buscan franquiciado en cada provincia.",
              f"- [Rankings]({S.absoluta('/rankings/')}): listas con criterio explicado.",
              f"- [Actualidad Franquicias]({S.absoluta('/actualidad/')}): diario de noticias de franquicias en España, con una edición cada mañana. Lo que no está confirmado lleva la etiqueta «Sin confirmar».",
              f"- [Política editorial]({S.absoluta('/politica-editorial/')}): qué se publica, cómo se usa la inteligencia artificial y cómo se corrigen los errores.",
              f"- [Guía del franquiciado]({S.absoluta('/guia-del-franquiciado/')}): cómo elegir, financiar y abrir una franquicia.",
              f"- [Preguntas frecuentes]({S.absoluta('/preguntas-frecuentes/')})"]
    lineas += [f"- [{c['titulo']}]({S.absoluta(c['ruta'])}): {c['intro']}" for c in COLECCIONES]
    lineas += ["", "## Franquicias por tipo de negocio"]
    lineas += [f"- [{t['titulo']}]({S.absoluta(t['url'])}): {len(t['marcas'])} marcas"
               + (f", con inversión conocida desde {euros(t['inv_min'])}" if t["inv_min"] is not None else "")
               + ", qué mirar antes de elegir y preguntas frecuentes." for t in S.tipos_por_marcas]
    lineas += ["", "## Cómo leer los datos",
               f"- Cada ficha indica la fecha de la última revisión de sus datos.",
               "- «Sin datos» significa que no tenemos ese dato: no es un cero ni una estimación.",
               "- Son datos orientativos que las marcas no han validado, y no son una previsión de rentabilidad.",
               f"- Datos en bruto: {S.absoluta('/datos/franquicias.json')}"]
    if S.asesoria.get("url"):
        lineas += ["", "## Asesoramiento",
                   f"- [Asesoramiento para invertir]({S.absoluta('/asesoramiento/')}): los botones de asesoramiento llevan al servicio "
                   f"para inversores de {S.asesoria.get('nombre', '')}, que no presta este portal ni las marcas."]
    lineas += ["", "## Publicaciones recientes"]
    lineas += [f"- [{p['titulo']}]({S.absoluta(p['url'])}){f' ({etiqueta(p)[1].lower()})' if etiqueta(p)[1] else ''}: {p['resumen']}"
               for p in S.publicadas[:25]]
    return "\n".join(lineas) + "\n"
