"""Componentes HTML compartidos: iconos, documento, cabecera, pie, tarjetas, asesoramiento y mapa."""
from __future__ import annotations

import hashlib
import json
from urllib.parse import quote

from .base import esc, euros, fecha_corta, miles
from . import diario, pictos
from .sitio import CATEGORIAS, COLECCIONES, RANGOS


def recortar(texto: str, n: int = 160) -> str:
    """Acorta un texto por la última palabra completa que cabe (para la meta description)."""
    texto = " ".join(str(texto).split())
    if len(texto) <= n:
        return texto
    corte = texto[: n - 1].rsplit(" ", 1)[0].rstrip(",;:.—-–")
    return corte + "…"

ICONOS = {
    "buscar": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "cerrar": '<path d="M6 6l12 12M18 6 6 18"/>',
    "flecha": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "chevron": '<path d="m6 9 6 6 6-6"/>',
    "izquierda": '<path d="m15 6-6 6 6 6"/>',
    "derecha": '<path d="m9 6 6 6-6 6"/>',
    "check": '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    "mas": '<path d="M12 5v14M5 12h14"/>',
    "telefono": '<path d="M6.6 3.5h3l1.6 4.4-2 1.3a11 11 0 0 0 5.6 5.6l1.3-2 4.4 1.6v3a2 2 0 0 1-2.2 2A16.5 16.5 0 0 1 4.6 5.7a2 2 0 0 1 2-2.2z"/>',
    "correo": '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m3.5 7 8.5 6 8.5-6"/>',
    "pin": '<path d="M12 21s-6.5-5.8-6.5-11a6.5 6.5 0 0 1 13 0c0 5.2-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/>',
    "calendario": '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "compartir": '<circle cx="18" cy="5.5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="18.5" r="2.5"/><path d="m8.3 13.2 7.4 4.1M15.7 6.7l-7.4 4.1"/>',
    "columnas": '<rect x="3.5" y="4" width="7" height="16" rx="1.5"/><rect x="13.5" y="4" width="7" height="16" rx="1.5"/>',
    "calculadora": '<rect x="5" y="3" width="14" height="18" rx="2.5"/><path d="M8.5 7h7M8.5 11.5h.01M12 11.5h.01M15.5 11.5h.01M8.5 15h.01M12 15h.01M15.5 15h.01M8.5 18h.01M12 18h3.5"/>',
    "brujula": '<circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2.2 4.8-4.8 2.2 2.2-4.8z"/>',
    "subida": '<path d="m3 17 6-6 4 4 8-8"/><path d="M14 7h7v7"/>',
    "enlace": '<path d="M10 14a4 4 0 0 0 5.66 0l3-3a4 4 0 0 0-5.66-5.66l-1 1"/><path d="M14 10a4 4 0 0 0-5.66 0l-3 3a4 4 0 0 0 5.66 5.66l1-1"/>',
    "externo": '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18.5 13.5v5a1.5 1.5 0 0 1-1.5 1.5H5.5A1.5 1.5 0 0 1 4 18.5V7a1.5 1.5 0 0 1 1.5-1.5h5"/>',
    "local": '<path d="M4 10h16M5 10V20h14V10M3.5 10 5 4h14l1.5 6M10 20v-5h4v5"/>',
    "usuario": '<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5a7.5 7.5 0 0 1 15 0"/>',
    "documento": '<path d="M6 3h8.5L19 7.5V21H6z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
    "escudo": '<path d="M12 3 4.5 6v5.5c0 4.5 3.2 8.2 7.5 9.5 4.3-1.3 7.5-5 7.5-9.5V6z"/><path d="m8.8 12 2.2 2.2 4.4-4.4"/>',
    "grafico": '<path d="M4 20h16"/><rect x="5.5" y="11" width="3" height="6" rx="1"/><rect x="10.5" y="7" width="3" height="10" rx="1"/><rect x="15.5" y="4" width="3" height="13" rx="1"/>',
    "filtro": '<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>',
    "reloj": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "lista": '<path d="M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01"/>',
    "estrella": '<path d="m12 3.5 2.6 5.3 5.8.8-4.2 4.1 1 5.8L12 16.8l-5.2 2.7 1-5.8-4.2-4.1 5.8-.8z"/>',
    "euro": '<path d="M17.5 6.5a7 7 0 1 0 0 11M4 10.5h9M4 13.5h9"/>',
    "sol": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.6 4.6 6 6M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4"/>',
    "luna": '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
    "linkedin": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 10.5v6M8 7.5v.01M12 16.5v-3.5a2 2 0 0 1 4 0v3.5M12 10.5v6"/>',
    "linkedin-marca": ('<path fill="currentColor" stroke="none" fill-rule="evenodd" d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414'
                       'v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 0 1-2.063-2.065 2.064 2.064 0 1 1 2.063 2.065zm1.782 13.019H3.555V9h3.564v11.452z'
                       'M22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/>'),
    "instagram": '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><path d="M17.3 6.7h.01"/>',
    "x": '<path d="M4 4l16 16M20 4 4 20"/>',
    "facebook": '<path d="M14.5 21v-7.5h2.6l.4-3.2h-3V8.4c0-.9.3-1.6 1.6-1.6h1.6V4a21 21 0 0 0-2.4-.1c-2.4 0-4 1.4-4 4.1v2.3H8.6v3.2h2.7V21"/>',
    "whatsapp": '<path d="M4 20.5 5.3 16A8.5 8.5 0 1 1 8.2 19z"/><path d="M9 8.6c0 3.3 3 6.4 6.4 6.4l1.1-1.6-2.2-1.1-1 .9a4.6 4.6 0 0 1-2.5-2.5l.9-1-1.1-2.2z"/>',
    "youtube": '<rect x="2.5" y="5.5" width="19" height="13" rx="4"/><path d="m10 9 5 3-5 3z"/>',
    "rss": '<path d="M5 19.5h.01M5 12.5a7 7 0 0 1 7 7M5 5.5a14 14 0 0 1 14 14"/>',
}


def icono(nombre: str, clase: str = "ico") -> str:
    return f'<svg class="{clase}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{ICONOS[nombre]}</svg>'


def version(*rutas) -> str:
    h = hashlib.sha1()
    for r in rutas:
        h.update(r.read_bytes())
    return h.hexdigest()[:10]


# ── Piezas pequeñas ──────────────────────────────────────────────────────

def logo(S, clase: str = "logo") -> str:
    return (f'<a class="{clase}" href="{S.url("/")}" aria-label="{esc(S.nombre)}: inicio">'
            '<svg class="logo-marca" viewBox="0 0 40 40" aria-hidden="true" focusable="false">'
            '<rect width="40" height="40" rx="11" class="logo-fondo"/>'
            '<rect x="10" y="17" width="8" height="14" rx="2.5" class="logo-barra"/>'
            '<rect x="22" y="9" width="8" height="22" rx="2.5" class="logo-barra logo-barra--senal"/></svg>'
            '<span class="logo-texto"><span class="logo-l1">Compara</span>'
            '<span class="logo-l2">Franquicias</span></span></a>')


def migas(S, items) -> str:
    partes = []
    for i, (nombre, ruta) in enumerate(items):
        if i == len(items) - 1:
            partes.append(f'<li aria-current="page">{esc(nombre)}</li>')
        else:
            partes.append(f'<li><a href="{S.url(ruta)}">{esc(nombre)}</a></li>')
    return f'<nav class="migas" aria-label="Ruta de navegación"><ol>{"".join(partes)}</ol></nav>'


def cabecera_pagina(S, *, titulo, intro="", eyebrow="", ruta_migas=None, extra="", clase="") -> str:
    m = migas(S, ruta_migas) if ruta_migas else ""
    ey = f'<p class="eyebrow">{eyebrow}</p>' if eyebrow else ""
    it = f'<p class="pcab-intro">{intro}</p>' if intro else ""
    return (f'<section class="pcab {clase}"><div class="contenedor pcab-in">{m}{ey}'
            f'<h1 class="pcab-titulo">{titulo}</h1>{it}{extra}</div></section>')


def seccion_cab(titulo, texto="", enlace=None, nivel=2, ident="") -> str:
    idattr = f' id="{ident}"' if ident else ""
    t = f"<p>{texto}</p>" if texto else ""
    e = (f'<a class="enlace-flecha" href="{enlace[1]}">{enlace[0]} {icono("flecha")}</a>' if enlace else "")
    return f'<div class="seccion-cab"><div><h{nivel}{idattr}>{titulo}</h{nivel}>{t}</div>{e}</div>'


def no_pub(texto: str = "Sin datos") -> str:
    """Hueco de un dato que no tenemos."""
    return f'<span class="no-pub">{texto}</span>'


def dato(valor, vacio: str = "Sin datos") -> str:
    return esc(valor) if valor not in (None, "") else no_pub(vacio)


def insignias(f, max_n: int = 3) -> list:
    res = []
    if f["canon_entrada"] == 0:
        res.append('<span class="insignia">Sin canon</span>')
    if f["_sin_royalty"]:
        res.append('<span class="insignia">Sin royalty</span>')
    if f["_sin_local"]:
        res.append('<span class="insignia">Sin local</span>')
    if f["_internacional"]:
        res.append('<span class="insignia">Internacional</span>')
    return res[:max_n]


# ── Asesoramiento (IA Franquicias) ───────────────────────────────────────
# Parámetros del enlace: docs/integracion-ia-franquicias.md. Son los que lee la landing de IA Franquicias.

AREAS_ANALISIS = [
    ("La marca y su central", "Trayectoria, equipo y solvencia de quien franquicia."),
    ("Los números", "Inversión desglosada, cuotas y cuentas de franquiciados reales."),
    ("La red", "Cuántos locales abren y cierran, y qué cuentan los franquiciados."),
    ("El contrato", "Duración, exclusividad, renovación y salida."),
    ("Tu zona", "Local, población y competencia donde quieres abrir."),
]


def url_asesoria(S, *, origen: str, f=None, franquicias=None, sector=None, provincia=None) -> str:
    """Enlace al asesoramiento para inversores de config.json. Vacío si no hay servicio configurado.

    Lleva las UTM de config.json (asesoria.utm_*). Si el enlace trata de marcas concretas, utm_content
    lleva su slug (o sus slugs, separados por comas), franquicia su nombre (o sus nombres) y ficha la
    URL de su ficha si es una sola: la landing de IA Franquicias guarda esos datos con el formulario.
    Sin marcas, utm_content dice el tipo de página (inicio, guia…) y, en sectores y provincias, cuál.
    El botón pulsado no va en la URL: lo mide el evento click_advisory (button_location).
    Nunca lleva datos personales. Los parámetros sin valor no se envían."""
    a = S.asesoria
    base = (a.get("url") or "").strip()
    if not base:
        return ""
    base, _, ancla = base.partition("#")
    marcas = list(franquicias or ([f] if f else []))[:3]
    contenido = (",".join(m["slug"] for m in marcas) if marcas
                 else "-".join(x for x in (origen, sector, provincia) if x))
    params = [("utm_source", a.get("utm_source") or "compara_franquicias"),
              ("utm_medium", a.get("utm_medium") or "referral"),
              ("utm_campaign", a.get("utm_campaign") or "asesoramiento_inversores"),
              ("utm_content", contenido),
              ("franquicia", ", ".join(m["nombre"] for m in marcas)),
              ("ficha", S.absoluta(marcas[0]["_url"]) if len(marcas) == 1 else "")]
    q = "&".join(f"{k}={quote(str(v), safe='')}" for k, v in params if v)
    return base + ("&" if "?" in base else "?") + q + (f"#{ancla}" if ancla else "")


def enlace_asesoria(S, texto: str, *, clase: str = "btn btn-senal", origen: str, ubicacion: str = "", f=None,
                    franquicias=None, sector=None, provincia=None, sr: str = "", externo: bool = True,
                    extra_attr: str = "") -> str:
    """Botón o enlace hacia el asesoramiento. Lleva lo que lee app.js para el evento click_advisory:
    data-asesoria (button_location: la posición en la ficha, «tarjeta» o, si no se indica, el tipo de
    página) y la marca o marcas del enlace (data-franquicia, -nombre y -sector)."""
    url = url_asesoria(S, origen=origen, f=f, franquicias=franquicias, sector=sector, provincia=provincia)
    if not url:
        return ""
    consultora = esc(S.asesoria.get("nombre") or "")
    marcas = list(franquicias or ([f] if f else []))[:3]
    datos = f' data-asesoria="{esc(ubicacion or origen)}"'
    if marcas:
        datos += (f' data-franquicia="{esc(",".join(m["slug"] for m in marcas))}"'
                  f' data-franquicia-nombre="{esc(", ".join(m["nombre"] for m in marcas))}"')
        sectores = {m["_sector"]["nombre"] for m in marcas}
        if len(sectores) == 1:
            datos += f' data-franquicia-sector="{esc(sectores.pop())}"'
    ext = icono("externo", "ico ico-ext") if externo else ""
    # «sr» continúa el texto visible para los lectores de pantalla («Asesoramiento» + « para invertir en…»)
    # sponsored: es un enlace comercial y Google pide marcarlo así. No cambia nada para quien lo pulsa
    return (f'<a class="{clase}" href="{esc(url)}" target="_blank" rel="sponsored noopener"{datos}{extra_attr}>{texto}{ext}'
            f'<span class="sr">{esc(sr)} (en la web de {consultora}, se abre en otra pestaña)</span></a>')


def bloque_asesoria(S, *, origen: str, titulo: str, texto: str, ubicacion: str = "",
                    boton: str = "Solicitar asesoramiento", f=None, franquicias=None, sector=None, provincia=None,
                    nivel: int = 2, clase: str = "", areas: bool = True, como_funciona: bool = True,
                    extra_attr: str = "") -> str:
    """Bloque que explica el asesoramiento y lleva a la web de la consultora con el contexto de la página."""
    enlace = enlace_asesoria(S, boton, clase="btn btn-senal", origen=origen, ubicacion=ubicacion, f=f,
                             franquicias=franquicias, sector=sector, provincia=provincia, extra_attr=extra_attr)
    if not enlace:
        return ""
    consultora = esc(S.asesoria.get("nombre") or "")
    info = (f'<a class="enlace-flecha" href="{S.url("/asesoramiento/")}">Cómo funciona {icono("flecha")}</a>'
            if como_funciona else "")
    areas_html = ""
    if areas:
        lis = "".join(f"<li><strong>{t}</strong><span>{d}</span></li>" for t, d in AREAS_ANALISIS)
        areas_html = f'<ul class="asesoria-areas" aria-label="Qué se revisa">{lis}</ul>'
    return f'''<div class="asesoria {clase}">
  <div class="asesoria-texto">
    <p class="eyebrow">Asesoramiento para inversores</p>
    <h{nivel} class="asesoria-titulo">{titulo}</h{nivel}>
    <p>{texto}</p>
    <div class="asesoria-acciones">{enlace}{info}</div>
    <p class="nota">El asesoramiento lo presta {consultora}, no las marcas del directorio ni {esc(S.nombre)}. Se abre en su web.</p>
  </div>
  {areas_html}
</div>'''


# ── Tarjetas ─────────────────────────────────────────────────────────────

def boton_comparar(f, clase: str = "btn-add", extra: str = "") -> str:
    nombre = esc(f["nombre"])
    return (f'<button type="button" class="{clase}" data-add="{f["slug"]}" data-nombre="{nombre}" aria-pressed="false"{extra}>'
            f'{icono("mas", "ico ico-add")}{icono("check", "ico ico-ok")}'
            '<span class="t-off" aria-hidden="true">Comparar</span><span class="t-on" aria-hidden="true">Añadida</span>'
            f'<span class="sr">Comparar {nombre}</span></button>')


def tarjeta(S, f, nivel: int = 3, nota: str | None = None) -> str:
    s = f["_sector"]
    url = S.url(f["_url"])
    nombre = esc(f["nombre"])
    perfiles = " ".join(f["perfiles"])
    inv = "" if f["inversion"] is None else f["inversion"]
    locales = "" if f["establecimientos"] is None else f["establecimientos"]
    inv_html = euros(f["inversion"]) if f["inversion"] is not None else no_pub()
    if nota is None:
        nota = f"Datos revisados el {fecha_corta(f['_consultado'])}" if f["_consultado"] else "Datos orientativos"
    alta = f["_alta"].isoformat() if f["_alta"] else ""
    marca_si = lambda v: "1" if v else ""  # noqa: E731
    accion = enlace_asesoria(S, "Asesoramiento", clase="btn btn-linea btn-sm", origen="tarjeta",
                             f=f, sr=f" para invertir en {f['nombre']}", externo=False)
    if not accion and f["web"]:
        accion = (f'<a class="btn btn-linea btn-sm" href="{esc(f["web"])}" target="_blank" rel="noopener">Web oficial'
                  f'<span class="sr"> de {nombre} (se abre en otra pestaña)</span></a>')
    ins = insignias(f, 3)
    ins_html = f'<p class="tarjeta-insignias">{"".join(ins)}</p>' if ins else ""
    return f'''<article class="tarjeta" data-slug="{f['slug']}" data-sector="{f['sector']}" data-subsector="{f['_sub_slug']}" data-inversion="{inv}" data-establecimientos="{locales}" data-perfiles="{perfiles}" data-nombre="{nombre}" data-texto="{esc(f['_texto'])}" data-alta="{alta}" data-sinlocal="{marca_si(f['_sin_local'])}" data-sincanon="{marca_si(f['canon_entrada'] == 0)}" data-sinroyalty="{marca_si(f['_sin_royalty'])}" data-internacional="{marca_si(f['_internacional'])}" style="--marca-f:{f['color']}">
  <a class="tarjeta-logo" href="{url}" tabindex="-1" aria-hidden="true">{pictos.logo(f, " marca-logo--tarjeta") or pictos.emblema(f)}</a>
  <div class="tarjeta-cab">
    <div class="tarjeta-tit">
      <h{nivel} class="tarjeta-nombre"><a href="{url}">{nombre}</a></h{nivel}>
      <p class="tarjeta-sub">{esc(f['subsector'])} · {esc(s['corto'])}</p>
    </div>
  </div>
  <p class="tarjeta-lema">{esc(f['lema'])}</p>
  <dl class="tarjeta-datos">
    <div><dt>Inversión desde</dt><dd>{inv_html}</dd></div>
    <div><dt>Canon</dt><dd>{dato(f['_canon_corto'])}</dd></div>
    <div><dt>Royalty</dt><dd>{dato(f['_royalty_corto'])}</dd></div>
  </dl>
  {ins_html}
  <p class="tarjeta-linea">{icono('documento')}<span>{esc(nota)}</span></p>
  <div class="tarjeta-acciones">
    <a class="btn btn-marca btn-sm" href="{url}">Ver ficha<span class="sr"> de {nombre}</span></a>
    {accion}
    {boton_comparar(f, "btn-add btn-add--tarjeta")}
  </div>
</article>'''


def rejilla(S, lista, extra_clase="", notas=None) -> str:
    notas = notas or {}
    return (f'<div class="rejilla rejilla--tarjetas {extra_clase}">'
            f'{"".join(tarjeta(S, f, nota=notas.get(f["slug"])) for f in lista)}</div>')


def etiquetas_post(p) -> str:
    """Estado (lo confirmado no lleva etiqueta), patrocinio y aviso de inteligencia artificial de una publicación."""
    clase, texto = diario.etiqueta(p)
    partes = [f'<span class="etq etq--{clase}">{texto}</span>'] if texto else []
    if p["patrocinado"]:
        partes.append('<span class="post-patro">Patrocinado</span>')
    if p["ia"]:
        partes.append('<span class="etq etq--ia"><span aria-hidden="true">IA</span>'
                      '<span class="sr">Elaborado con inteligencia artificial</span></span>')
    return "".join(partes)


def cubierta(S, p, *, diferida=True) -> str:
    """Cubierta dibujada de una publicación: su sección, el dato que destaca y el logotipo de las marcas de las que
    trata (hasta dos) o, si no trata de ninguna, el pictograma del sector."""
    cat = CATEGORIAS[p["categoria"]]
    sec = S.sector[p["sector"]] if p["sector"] else None
    logos = [f for f in p["marcas"] if f.get("_logo")][:2]
    if logos:
        cod = '<span class="cubierta-logos">' + "".join(pictos.logo(f, " marca-logo--cubierta", diferida) for f in logos) + "</span>"
    else:
        cod = f'<span class="cubierta-cod">{pictos.svg(sec["_picto"])}</span>' if sec else ""
    fondo = pictos.svg(pictos.CATEGORIA.get(p["categoria"], "periodico"), "ico cubierta-picto")
    con_marca = " cubierta--marca" if logos else ""
    return (f'<span class="cubierta cubierta--{p["categoria"]}{con_marca}" aria-hidden="true">{fondo}'
            f'<span class="cubierta-cat">{cat["singular"]}</span>{cod}'
            f'<span class="cubierta-dest">{esc(p["destacado"])}</span>'
            f'<span class="cubierta-fecha">{fecha_corta(p["fecha"])}</span></span>')


def _meta_post(S, p, seccion=True) -> str:
    hoy = '<span class="post-hoy">Hoy</span>' if p["fecha"] == S.hoy else ""
    cat = f'<a class="post-cat" href="{S.url("/actualidad/" + p["categoria"] + "/")}">{CATEGORIAS[p["categoria"]]["nombre"]}</a>' if seccion else ""
    return (f'<p class="post-meta">{cat}<time datetime="{p["fecha"].isoformat()}">{fecha_corta(p["fecha"])}</time>{hoy}{etiquetas_post(p)}</p>')


def titular(S, p, *, nivel=3, resumen=False, seccion=True) -> str:
    """Una publicación solo con texto, para las columnas del diario."""
    texto = f'<p class="post-resumen">{esc(p["resumen"])}</p>' if resumen else ""
    return (f'<article class="titular">{_meta_post(S, p, seccion)}'
            f'<h{nivel} class="post-titulo"><a href="{S.url(p["url"])}">{esc(p["titulo"])}</a></h{nivel}>{texto}</article>')


def tarjeta_post(S, p, *, grande=False, nivel=3) -> str:
    url = S.url(p["url"])
    clase = "post post--grande" if grande else "post"
    return f'''<article class="{clase}">
  <a class="post-img" href="{url}" tabindex="-1" aria-hidden="true">{cubierta(S, p, diferida=not grande)}</a>
  <div class="post-cuerpo">
    {_meta_post(S, p)}
    <h{nivel} class="post-titulo"><a href="{url}">{esc(p['titulo'])}</a></h{nivel}>
    <p class="post-resumen">{esc(p['resumen'])}</p>
  </div>
</article>'''


def tile_sector(S, s, detalle: bool = False) -> str:
    n = len(s["marcas"])
    cuenta = f"{n} marca{'s' if n != 1 else ''}" if n else "Próximamente"
    vacio = " sector--vacio" if not n else ""
    desde = ""
    if detalle and s.get("inv_min") is not None:
        desde = f'<span class="sector-desde">Desde {euros(s["inv_min"])}</span>'
    return (f'<a class="sector{vacio}" href="{S.url(s["url"])}">'
            f'{pictos.sector(s)}'
            f'<span class="sector-nombre">{esc(s["nombre"])}</span>'
            f'<span class="sector-num">{cuenta}</span>{desde}</a>')


def linea_contacto(tipo: str, valor, envoltorio: str = "p") -> str:
    """Una línea de contacto con su icono; vacía si el dato no está en config.json."""
    if not valor:
        return ""
    if tipo == "correo":
        dato_html = f'<a href="mailto:{esc(valor)}">{esc(valor)}</a>'
    elif tipo == "telefono":
        dato_html = f'<a href="tel:{esc(valor.replace(" ", ""))}">{esc(valor)}</a>'
    else:
        dato_html = f"<span>{esc(valor)}</span>"
    return f"<{envoltorio}>{icono(tipo)}{dato_html}</{envoltorio}>"


def chips(items) -> str:
    return '<ul class="chips">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def tabla_ranking(S, lista, columnas=("sector", "inversion", "establecimientos"), barra=None, cabecera_marca="Marca") -> str:
    defs = {
        "sector": ("Sector", lambda f: esc(f["_sector"]["corto"]), False),
        "subsector": ("Subsector", lambda f: esc(f["subsector"]), False),
        "inversion": ("Inversión desde", lambda f: euros(f["inversion"]) if f["inversion"] is not None else no_pub(), True),
        "canon": ("Canon", lambda f: dato(f["_canon_corto"]), True),
        "royalty": ("Royalty", lambda f: dato(f["_royalty_corto"]), True),
        "establecimientos": ("Locales", lambda f: dato(f["_red_corta"]), True),
    }
    valores = {"inversion": "inversion", "establecimientos": "establecimientos", "canon": "canon_entrada"}
    conocidos = [f[valores[barra]] for f in lista if f[valores[barra]] is not None] if barra else []
    maximo = max(conocidos, default=0)
    th = "".join(('<th scope="col" class="num">' if defs[c][2] else '<th scope="col">') + defs[c][0] + "</th>"
                 for c in columnas)
    filas = []
    for i, f in enumerate(lista, 1):
        celdas = []
        for c in columnas:
            txt = defs[c][1](f)
            if c == barra and maximo and f[valores[c]] is not None:
                v = f[valores[c]] / maximo
                celdas.append(f'<td class="num"><span class="celda-barra"><span class="barra" style="--v:{v:.3f}"></span><span>{txt}</span></span></td>')
            else:
                celdas.append(('<td class="num">' if defs[c][2] else "<td>") + txt + "</td>")
        filas.append(f'<tr><td class="num pos">{i}</td><th scope="row"><a href="{S.url(f["_url"])}">{esc(f["nombre"])}</a></th>{"".join(celdas)}</tr>')
    return (f'<div class="tabla-scroll"><table class="ranking"><thead><tr><th scope="col" class="num">#</th>'
            f'<th scope="col">{cabecera_marca}</th>{th}</tr></thead><tbody>{"".join(filas)}</tbody></table></div>')


def compartir(S, ruta, texto) -> str:
    url = S.absoluta(ruta)
    u, t = quote(url, safe=""), quote(texto, safe="")
    enlaces = [
        ("LinkedIn", "linkedin", f"https://www.linkedin.com/sharing/share-offsite/?url={u}"),
        ("X", "x", f"https://twitter.com/intent/tweet?text={t}&url={u}"),
        ("Facebook", "facebook", f"https://www.facebook.com/sharer/sharer.php?u={u}"),
        ("WhatsApp", "whatsapp", f"https://wa.me/?text={quote(texto + ' ' + url, safe='')}"),
    ]
    botones = "".join(
        f'<a class="icono-boton" href="{h}" target="_blank" rel="noopener" aria-label="Compartir en {n}">{icono(i)}</a>'
        for n, i, h in enlaces)
    return (f'<div class="compartir"><span class="compartir-t">Compartir</span>{botones}'
            f'<button class="icono-boton" type="button" data-copiar="{esc(url)}" aria-label="Copiar enlace">{icono("enlace")}</button></div>')


# ── Formularios ──────────────────────────────────────────────────────────

def opciones_provincias(S, seleccion="") -> str:
    return "".join(
        f'<option value="{p["id"]}"{" selected" if p["id"] == seleccion else ""}>{esc(p["nombre"])}</option>'
        for p in sorted(S.provincias, key=lambda x: x["nombre"]))


def opciones_sectores(S, seleccion="", solo_con_marcas=False) -> str:
    return "".join(
        f'<option value="{s["id"]}"{" selected" if s["id"] == seleccion else ""}>{esc(s["nombre"])}</option>'
        for s in sorted(S.sectores, key=lambda x: x["nombre"]) if s["marcas"] or not solo_con_marcas)


def opciones_rangos(seleccion="") -> str:
    return "".join(
        f'<option value="{r["param"]}"{" selected" if r["param"] == seleccion else ""}>{r["nombre"]}</option>'
        for r in RANGOS)


def check_privacidad(S, pref) -> str:
    """Aceptación de la política y, oculta, la trampa para robots: una persona no ve ese campo."""
    return (f'<div class="campo-check"><input type="checkbox" id="{pref}-priv" name="privacidad" value="Sí" required>'
            f'<label for="{pref}-priv">He leído y acepto la <a href="{S.url("/politica-de-privacidad/")}">política de privacidad</a>.</label></div>'
            '<div class="trampa" aria-hidden="true"><label>No rellenes este campo '
            '<input name="no_rellenar" tabindex="-1" autocomplete="off"></label></div>')


def destino_form(S, asunto: str) -> str:
    """Destino del formulario cuando app.js no llega a ejecutarse. Sin esto, el navegador lo enviaría
    a la propia página y el nombre, el teléfono y el email acabarían en la URL."""
    endpoint = S.cfg.get("formularios", {}).get("endpoint", "")
    if endpoint:
        return f'method="post" action="{esc(endpoint)}"'
    email = S.cfg.get("contacto", {}).get("email", "")
    return f'method="post" enctype="text/plain" action="mailto:{esc(email)}?subject={quote(asunto, safe="")}"'


def formulario_info(S, f) -> str:
    """Formulario de la ficha para pedir información de la marca. Llega al correo del portal con el
    nombre de la marca (docs/formularios.md): no pasa por IA Franquicias ni por la propia marca."""
    nombre = esc(f["nombre"])
    destino = destino_form(S, f"Quiero más información sobre {f['nombre']}")
    return f'''<section class="caja-info" id="informacion" aria-labelledby="info-t">
      <h2 class="caja-info-t" id="info-t">Recibe más información sobre {nombre}</h2>
      <p class="caja-info-sub">Déjanos tus datos y te contactamos.</p>
      <form class="form" data-form="informacion" {destino} novalidate>
        <input type="hidden" name="tipo" value="informacion">
        <input type="hidden" name="franquicia" value="{nombre}">
        <input type="hidden" name="sector" value="{esc(f['_sector']['nombre'])}">
        <input type="hidden" name="ficha" value="{esc(S.absoluta(f['_url']))}">
        <div class="campos">
          <div class="campo"><label for="info-nombre">Nombre</label><input id="info-nombre" name="nombre" autocomplete="name" maxlength="120" required></div>
          <div class="campo"><label for="info-tel">Teléfono</label><input id="info-tel" name="telefono" type="tel" autocomplete="tel" maxlength="30" pattern="(?:[^0-9]*[0-9]){{9,}}[^0-9]*" required></div>
          <div class="campo"><label for="info-email">Email</label><input id="info-email" name="email" type="email" autocomplete="email" maxlength="160" pattern="[^@]+@[^@]+[.][^@.]+" required></div>
        </div>
        {check_privacidad(S, "info")}
        <p class="form-estado" role="status" aria-live="polite"></p>
        <button class="btn btn-senal btn-bloque" type="submit">Quiero más información</button>
      </form>
    </section>'''


# ── Mapa de provincias ───────────────────────────────────────────────────

# Provincias resaltadas en la imagen social por defecto
PULSOS = ["barcelona", "valencia", "sevilla", "bizkaia", "malaga", "a-coruna", "zaragoza", "illes-balears", "las-palmas", "murcia"]


def _xy(p):
    lat, lon = p["lat"], p["lon"]
    if lat < 30:  # Canarias, en recuadro
        return round(30 + (lon + 18.2) * 28, 1), round(410 + (29.5 - lat) * 30, 1)
    return round(24 + (lon + 9.6) * 35.4, 1), round(24 + (43.95 - lat) * 46, 1)


def mapa(S, *, modo="indice", activas=None, marcada=None, enlaces=False, etiqueta="") -> str:
    pts = {p["id"]: _xy(p) for p in S.provincias}
    partes = ['<rect class="mapa-recuadro" x="14" y="400" width="164" height="72" rx="10"/>',
              '<text class="mapa-rotulo" x="24" y="418">Canarias</text>']
    for p in S.provincias:
        x, y = pts[p["id"]]
        clase = "punto"
        r = 3.6
        if activas is not None:
            if p["id"] in activas:
                clase += " activo"
                r = 5
            else:
                clase += " apagado"
                r = 3.2
        if p["id"] == marcada:
            clase += " marcado"
            r = 6
        circ = f'<circle class="{clase}" cx="{x}" cy="{y}" r="{r}"><title>{esc(p["nombre"])}</title></circle>'
        if enlaces:
            circ = f'<a href="{S.url("/franquicias-en/" + p["id"] + "/")}" tabindex="-1">{circ}</a>'
        partes.append(circ)
    if marcada:
        x, y = pts[marcada]
        partes.append(f'<circle class="marca-anillo" cx="{x}" cy="{y}" r="13"/>')
        ty = y - 20 if y > 40 else y + 28
        partes.append(f'<text class="mapa-etiqueta" x="{x}" y="{ty}" text-anchor="middle">{esc(S.provincia[marcada]["nombre"])}</text>')
    return f'<svg class="mapa mapa--{modo}" viewBox="0 0 500 480" role="img" aria-label="{esc(etiqueta)}">{"".join(partes)}</svg>'


# ── Documento ────────────────────────────────────────────────────────────

def _menu(S) -> str:
    total = len(S.franquicias)
    donde = "".join(f'<li><a href="{S.url(c["ruta"])}"><strong>{c["titulo"]}</strong><span>{c["lema"]}</span></a></li>'
                    for c in COLECCIONES)
    rangos = "".join(f'<li><a href="{S.url("/franquicias-por-inversion/" + r["id"] + "/")}">{r["nombre"]}</a></li>' for r in RANGOS)
    mas = (f'<li><a href="{S.url("/sectores/#tipos-de-negocio")}">Por tipo de negocio</a></li>'
           f'<li><a href="{S.url("/franquicias/?orden=recientes")}">Nuevas incorporaciones</a></li>'
           f'<li><a href="{S.url("/franquicias-por-provincias/")}">Por provincias</a></li>'
           f'<li><a href="{S.url("/rankings/")}">Rankings con datos</a></li>')
    franq = (f'<div class="mega"><div><p class="mega-titulo">Dónde invertir</p><ul class="panel-lista panel-lista--desc panel-lista--dos">{donde}</ul></div>'
             f'<div class="mega-lado"><p class="mega-titulo">Por inversión</p><ul class="mega-rangos">{rangos}</ul>'
             f'<p class="mega-titulo">Más formas de buscar</p><ul class="mega-rangos">{mas}</ul>'
             f'<a class="btn btn-marca btn-sm" href="{S.url("/franquicias/")}">Ver las {miles(total)} franquicias</a></div></div>')
    lis = "".join(
        f'<li><a href="{S.url(s["url"])}">{pictos.mini(s)}<span class="mega-nombre">{esc(s["nombre"])}</span><span class="mega-num">{len(s["marcas"])}</span></a></li>'
        for s in S.sectores_activos)
    tipos = "".join(f'<li><a href="{S.url(t["url"])}">{esc(t["corto"])}</a></li>' for t in S.tipos_por_marcas[:10])
    sectores = (f'<div class="mega"><div><p class="mega-titulo">Sectores con marcas en el directorio</p><ul class="mega-lista">{lis}</ul></div>'
                f'<div class="mega-lado"><p class="mega-titulo">Tipos de negocio con más marcas</p><ul class="mega-rangos">{tipos}'
                f'<li><a href="{S.url("/sectores/#tipos-de-negocio")}"><strong>Los {len(S.tipos)} tipos de negocio</strong></a></li></ul>'
                f'<a class="btn btn-marca btn-sm" href="{S.url("/sectores/")}">Todos los sectores</a></div></div>')
    cats = [(f"/actualidad/{k}/", v["nombre"]) for k, v in CATEGORIAS.items() if any(p["categoria"] == k for p in S.publicadas)]
    if S.rumores:
        cats.append(("/actualidad/sin-confirmar/", "Sin confirmar"))
    cats.append(("/actualidad/archivo/", "Archivo"))
    actualidad = (f'<ul class="panel-lista panel-lista--diario"><li><a href="{S.url("/actualidad/")}"><strong>Portada del diario</strong></a></li>'
                  + "".join(f'<li><a href="{S.url(r)}">{t}</a></li>' for r, t in cats)
                  + "</ul>")
    guias = [("/guia-del-franquiciado/", "documento", "Guía del franquiciado", "Cómo elegir, financiar y abrir una franquicia"),
             ("/actualidad/guias/", "lista", "Guías prácticas", "Canon, royalty, contrato, local y financiación"),
             ("/preguntas-frecuentes/", "brujula", "Preguntas frecuentes", "Las dudas más habituales, resueltas"),
             ("/asistente/", "filtro", "Asistente", "Marcas según tu inversión, tu zona y tu perfil"),
             ("/calculadora-de-rentabilidad/", "calculadora", "Calculadora", "Beneficio mensual y plazo de recuperación")]
    guias_html = ('<ul class="panel-lista panel-lista--herr">'
                  + "".join(f'<li><a href="{S.url(r)}">{icono(i, "ico ico-herr")}<span><strong>{t}</strong><span>{d}</span></span></a></li>'
                            for r, i, t, d in guias) + "</ul>")

    def item(ident, texto, panel, clase=""):
        return (f'<li class="nav-item" data-menu><button class="nav-boton" type="button" aria-expanded="false" aria-controls="menu-{ident}">'
                f'{texto}{icono("chevron", "ico ico-chev")}</button><div class="nav-panel {clase}" id="menu-{ident}">{panel}</div></li>')

    return ('<ul class="nav-lista">'
            + item("franquicias", "Franquicias", franq, "nav-panel--mega")
            + item("sectores", "Sectores", sectores, "nav-panel--mega")
            + f'<li class="nav-item"><a class="nav-enlace" href="{S.url("/comparador/")}">Comparador</a></li>'
            + item("actualidad", "Actualidad", actualidad, "nav-panel--medio")
            + item("guias", "Guías", guias_html, "nav-panel--medio")
            + f'<li class="nav-item nav-item--movil"><a class="btn btn-senal btn-bloque" href="{S.url("/asesoramiento/")}">Asesoramiento para invertir</a></li>'
            + "</ul>")


def cabecera(S) -> str:
    return f'''<header class="cabecera" id="cabecera">
  <div class="contenedor cabecera-in">
    {logo(S)}
    <nav class="nav" id="nav" aria-label="Principal">{_menu(S)}</nav>
    <div class="cabecera-acciones">
      <button class="icono-boton" type="button" data-abrir-busqueda aria-label="Buscar" aria-controls="busqueda" aria-expanded="false">{icono('buscar')}</button>
      <a class="btn btn-senal btn-sm cabecera-cta" href="{S.url('/asesoramiento/')}">Asesoramiento</a>
      <button class="icono-boton nav-toggle" type="button" aria-expanded="false" aria-controls="nav" aria-label="Abrir menú">{icono('menu', 'ico ico-menu')}{icono('cerrar', 'ico ico-cerrar')}</button>
    </div>
  </div>
  <div class="busqueda" id="busqueda" hidden>
    <form class="contenedor busqueda-form" action="{S.url('/buscar/')}" method="get" role="search">
      <label class="sr" for="busqueda-q">Buscar en el portal</label>
      {icono('buscar')}<input id="busqueda-q" name="q" type="search" placeholder="Busca una marca, un sector o un tema" autocomplete="off">
      <button class="btn btn-marca btn-sm" type="submit">Buscar</button>
    </form>
  </div>
</header>'''


def pie(S) -> str:
    c = S.cfg["contacto"]
    escritas = {"linkedin": "LinkedIn", "youtube": "YouTube"}
    redes = "".join(
        f'<li><a class="icono-boton" href="{esc(u)}" target="_blank" rel="noopener" '
        f'aria-label="{esc(S.nombre)} en {escritas.get(n, n.capitalize())} (se abre en otra pestaña)">'
        f'{icono(f"{n}-marca" if f"{n}-marca" in ICONOS else n)}</a></li>'
        for n, u in S.cfg.get("redes", {}).items() if u and n in ICONOS)
    redes_html = f'<ul class="pie-redes">{redes}</ul>' if redes else ""

    def col(titulo, enlaces):
        lis = "".join(f'<li><a href="{S.url(r)}">{t}</a></li>' for t, r in enlaces)
        return f'<div><h2 class="pie-titulo">{titulo}</h2><ul>{lis}</ul></div>'

    franq = ([("Todas las franquicias", "/franquicias/"), ("Nuevas incorporaciones", "/franquicias/?orden=recientes")]
             + [(x["titulo"], x["ruta"]) for x in COLECCIONES] + [("Por provincias", "/franquicias-por-provincias/")])
    sect = ([(s["corto"], s["url"]) for s in S.sectores_activos[:8]]
            + [("Todos los sectores", "/sectores/"), ("Tipos de negocio", "/sectores/#tipos-de-negocio")])
    actual = [("Noticias de hoy", "/actualidad/"), ("Archivo de noticias", "/actualidad/archivo/"), ("Guías prácticas", "/actualidad/guias/"),
              ("Guía del franquiciado", "/guia-del-franquiciado/"), ("Preguntas frecuentes", "/preguntas-frecuentes/"),
              ("Rankings", "/rankings/"), ("Política editorial", "/politica-editorial/")]
    herr = [("Comparador", "/comparador/"), ("Asistente", "/asistente/"), ("Calculadora de rentabilidad", "/calculadora-de-rentabilidad/"),
            ("Buscador", "/buscar/"), ("Asesoramiento", "/asesoramiento/")]
    marcas = [("Anuncia tu franquicia", "/anunciate/"), ("Registra tu franquicia", "/registra-tu-franquicia/"),
              ("Quiénes somos", "/quienes-somos/"), ("Contacto", "/contacto/")]
    demo = ('<div class="contenedor"><p class="pie-demo">Versión de prueba: los formularios todavía no envían datos. '
            'Los datos de cada marca son orientativos, llevan la fecha de revisión en su ficha y la marca no los ha validado.</p></div>'
            if S.demo else "")
    return f'''<footer class="pie">
  <div class="contenedor pie-in">
    <div class="pie-marca">
      {logo(S, "logo logo--pie")}
      <p>Directorio y comparador de franquicias en España, con un diario de noticias del sector cada mañana.</p>
      <ul class="pie-contacto">
        {linea_contacto('correo', c.get('email'), 'li')}{linea_contacto('telefono', c.get('telefono'), 'li')}{linea_contacto('pin', c.get('direccion'), 'li')}
      </ul>
      {redes_html}
    </div>
    <nav class="pie-cols" aria-label="Mapa del sitio">
      {col("Franquicias", franq)}{col("Sectores", sect)}{col("Actualidad y guías", actual)}{col("Herramientas", herr)}{col("Para marcas", marcas)}
    </nav>
  </div>
  <div class="pie-legal"><div class="contenedor pie-legal-in">
    <p>© {S.anio} {esc(S.nombre)}. Las marcas y logotipos de las franquicias pertenecen a sus titulares.</p>
    <ul>
      <li><a href="{S.url('/aviso-legal/')}">Aviso legal</a></li>
      <li><a href="{S.url('/politica-de-privacidad/')}">Privacidad</a></li>
      <li><a href="{S.url('/politica-de-cookies/')}">Cookies</a></li>
      <li><button class="btn-texto" type="button" data-config-cookies>Configurar cookies</button></li>
      <li><a href="{S.url('/rss.xml')}">{icono('rss')} RSS</a></li>
      <li><button class="btn-texto tema-boton" type="button" data-tema aria-label="Cambiar tema de color">{icono('sol', 'ico ico-sol')}{icono('luna', 'ico ico-luna')}<span data-tema-texto>Tema automático</span></button></li>
    </ul>
  </div>{demo}</div>
</footer>'''


def globales(S, extra="") -> str:
    return f'''<div class="cookies" id="cookies" role="region" aria-label="Aviso de cookies" hidden>
  <div class="cookies-in">
    <p>Usamos cookies técnicas para que la web funcione y, solo si las aceptas, analíticas para medir las visitas. <a href="{S.url('/politica-de-cookies/')}">Política de cookies</a></p>
    <div class="cookies-botones">
      <button class="btn btn-marca btn-sm" type="button" data-cookies="rechazar">Rechazar</button>
      <button class="btn btn-linea btn-sm" type="button" data-cookies="configurar">Configurar</button>
      <button class="btn btn-marca btn-sm" type="button" data-cookies="aceptar">Aceptar</button>
    </div>
  </div>
</div>
<dialog class="modal" id="modal-cookies" aria-labelledby="cookies-titulo">
  <div class="modal-caja">
    <button class="icono-boton modal-cerrar" type="button" data-cerrar-modal aria-label="Cerrar">{icono('cerrar')}</button>
    <h2 class="modal-titulo" id="cookies-titulo">Configurar cookies</h2>
    <div class="opcion-cookie"><div><p class="opcion-t">Técnicas</p><p>Recuerdan tu elección de cookies, el tema de color y las franquicias que eliges para comparar.</p></div><span class="chip-estado">Siempre activas</span></div>
    <div class="opcion-cookie"><div><p class="opcion-t"><label for="ck-analitica">Analíticas</label></p><p>Nos dicen qué contenidos interesan, con datos agregados.</p></div><input class="interruptor" type="checkbox" id="ck-analitica" role="switch"></div>
    <div class="modal-pie"><button class="btn btn-marca" type="button" data-cookies="guardar">Guardar preferencias</button></div>
  </div>
</dialog>
{extra}
<div class="bandeja" id="bandeja" hidden>
  <div class="contenedor bandeja-in">
    <p class="bandeja-txt"><strong data-bandeja-n>0</strong> <span data-bandeja-label>para comparar</span></p>
    <ul class="bandeja-lista" data-bandeja-lista></ul>
    <div class="bandeja-acciones">
      <a class="btn btn-senal btn-sm" href="{S.url('/comparador/')}" data-bandeja-comparar>{icono('columnas')} Comparar</a>
      <button class="btn-texto" type="button" data-bandeja-vaciar>Vaciar</button>
    </div>
  </div>
</div>
<div class="toast" id="toast" role="status" aria-live="polite" hidden></div>'''


def config_js(S) -> str:
    form = S.cfg.get("formularios", {})
    datos = {
        "base": S.prefijo,
        "dominio": S.dominio,
        "endpoint": form.get("endpoint", ""),
        "endpointNewsletter": form.get("endpoint_newsletter", "") or form.get("endpoint", ""),
        "demo": S.demo,
        "email": S.cfg.get("contacto", {}).get("email", ""),
        "ga4": S.cfg.get("analitica", {}).get("ga4_id", ""),
        "pictos": getattr(S, "url_pictos", ""),
        "marcas": getattr(S, "url_marcas", "") or S.url("/datos/franquicias.json"),
        "asesoria": url_asesoria(S, origen="tarjeta"),
        "consultora": S.asesoria.get("nombre") or "",
        "sectores": [{"id": s["id"], "nombre": s["nombre"], "url": S.url(s["url"]),
                      "subs": [{"n": x["nombre"], "s": x["slug"]} for x in s["subs"]]}
                     for s in sorted(S.sectores, key=lambda x: x["nombre"])],
    }
    return json_seguro(datos)


def json_seguro(datos) -> str:
    """JSON listo para incrustar en una etiqueta <script> sin cerrarla por accidente."""
    return json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def documento(S, *, ruta, titulo, descripcion, cuerpo, titulo_seo=None, jsonld=(), imagen=None,
              tipo_og="website", noindex=False, clase="", publicado=None, modificado=None, extra="", version_css="", version_js="",
              datos_pagina=None) -> str:
    # El nombre del portal solo se añade si el título sigue cabiendo en los resultados de búsqueda
    tseo = titulo_seo or (f"{titulo} | {S.nombre}" if len(titulo) + len(S.nombre) + 3 <= 65 else titulo)
    descripcion = recortar(descripcion, 160)
    canon = S.absoluta(ruta)
    img = S.absoluta(imagen or "/assets/img/og-por-defecto.png")
    an = S.cfg.get("analitica", {})
    verif = ""
    if an.get("google_site_verification"):
        verif += f'<meta name="google-site-verification" content="{esc(an["google_site_verification"])}">\n'
    if an.get("bing_site_verification"):
        verif += f'<meta name="msvalidate.01" content="{esc(an["bing_site_verification"])}">\n'
    # Si aún no ha decidido sobre las cookies, el aviso sale con el primer pintado y no cuando llega app.js:
    # suele ser el texto más grande de la pantalla y retrasaba la medida de velocidad de toda la página (LCP)
    pide = 'if(!localStorage.getItem("fex-cookies"))document.documentElement.classList.add("pide-cookies")' if an.get("ga4_id") else ""
    articulo = ""
    if publicado:
        articulo = (f'<meta property="article:published_time" content="{publicado}">\n'
                    f'<meta property="article:modified_time" content="{modificado or publicado}">\n')
    # En modo de prueba (datos legales sin rellenar) ninguna página se indexa
    robots = ('<meta name="robots" content="noindex, follow">\n' if noindex or S.demo
              else '<meta name="robots" content="index, follow, max-image-preview:large">\n')
    ld = "".join('<script type="application/ld+json">' + json_seguro(x) + "</script>\n" for x in jsonld if x)
    aviso = ('<div class="aviso-demo"><div class="contenedor">Versión de prueba · Datos orientativos, sin validar por las marcas</div></div>'
             if S.demo else "")
    # Datos de la página para la analítica (tipo de página, marca, sector); nunca datos personales
    pagina = f' data-pagina="{esc(json.dumps(datos_pagina, ensure_ascii=False))}"' if datos_pagina else ""
    return f'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(tseo)}</title>
<meta name="description" content="{esc(descripcion)}">
<link rel="canonical" href="{canon}">
{robots}<meta property="og:type" content="{tipo_og}">
<meta property="og:site_name" content="{esc(S.nombre)}">
<meta property="og:locale" content="es_ES">
<meta property="og:title" content="{esc(titulo)}">
<meta property="og:description" content="{esc(descripcion)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(titulo)}">
{articulo}<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(titulo)}">
<meta name="twitter:description" content="{esc(descripcion)}">
<meta name="twitter:image" content="{img}">
<meta name="theme-color" content="#0b1b33">
{verif}<link rel="icon" href="{S.url('/favicon.svg')}" type="image/svg+xml">
<link rel="apple-touch-icon" href="{S.url('/assets/img/apple-touch-icon.png')}">
<link rel="manifest" href="{S.url('/manifest.webmanifest')}">
<link rel="alternate" type="application/rss+xml" title="Actualidad Franquicias" href="{S.url('/rss.xml')}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap">
<link rel="stylesheet" href="{S.url('/assets/css/estilos.css')}?v={version_css}">
<script>document.documentElement.classList.add("js");try{{var t=localStorage.getItem("fex-tema");if(t)document.documentElement.setAttribute("data-theme",t);{pide}}}catch(e){{}}</script>
<script type="application/json" id="fex-config">{config_js(S)}</script>
{ld}<script src="{S.url('/assets/js/app.js')}?v={version_js}" defer></script>
</head>
<body class="{clase}"{pagina}>
<a class="saltar" href="#contenido">Saltar al contenido</a>
{aviso}
{cabecera(S)}
<main id="contenido">
{cuerpo}
</main>
{pie(S)}
{globales(S, extra)}
</body>
</html>
'''
