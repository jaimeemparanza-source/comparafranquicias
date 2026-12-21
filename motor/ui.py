"""Componentes HTML compartidos: iconos, documento, cabecera, pie, tarjetas, formularios y mapa."""
from __future__ import annotations

import hashlib
import json
import math
from urllib.parse import quote

from .base import esc, euros, fecha_corta, miles
from .sitio import CATEGORIAS, COLECCIONES, PERFILES, RANGOS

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
    "local": '<path d="M4 10h16M5 10V20h14V10M3.5 10 5 4h14l1.5 6M10 20v-5h4v5"/>',
    "usuario": '<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5a7.5 7.5 0 0 1 15 0"/>',
    "documento": '<path d="M6 3h8.5L19 7.5V21H6z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
    "estrella": '<path d="m12 3.5 2.6 5.3 5.8.8-4.2 4.1 1 5.8L12 16.8l-5.2 2.7 1-5.8-4.2-4.1 5.8-.8z"/>',
    "euro": '<path d="M17.5 6.5a7 7 0 1 0 0 11M4 10.5h9M4 13.5h9"/>',
    "sol": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.6 4.6 6 6M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4"/>',
    "luna": '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
    "linkedin": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 10.5v6M8 7.5v.01M12 16.5v-3.5a2 2 0 0 1 4 0v3.5M12 10.5v6"/>',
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


def no_pub(texto: str = "No publicado") -> str:
    """Hueco de un dato que la marca no publica en su web."""
    return f'<span class="no-pub">{texto}</span>'


def dato(valor, vacio: str = "No publicado") -> str:
    return esc(valor) if valor not in (None, "") else no_pub(vacio)


def insignias(f, max_n: int = 3) -> list:
    res = []
    if f["canon_entrada"] == 0:
        res.append('<span class="insignia">Sin canon</span>')
    if f["_sin_royalty"]:
        res.append('<span class="insignia">Sin royalty</span>')
    if f["_internacional"]:
        res.append('<span class="insignia">Internacional</span>')
    return res[:max_n]


def url_asesoria(S, f) -> str:
    """Enlace al servicio de asesoramiento de config.json para una franquicia. Vacío si no hay servicio.

    Lleva las UTM de config.json (asesoria.utm_*) con utm_content = slug de la ficha, así que vale
    para todas las fichas, también las que se añadan, sin tocar nada. Aparte van el nombre de la
    franquicia y la URL de su ficha, que la landing de IA Franquicias guarda con el formulario.
    El botón concreto que se pulsó no va en la URL: lo mide el evento click_advisory (button_location)."""
    a = S.asesoria
    base = (a.get("url") or "").strip()
    if not base:
        return ""
    base, _, ancla = base.partition("#")
    params = [("utm_source", a.get("utm_source") or "compara_franquicias"),
              ("utm_medium", a.get("utm_medium") or "referral"),
              ("utm_campaign", a.get("utm_campaign") or "asesoramiento_inversores"),
              ("utm_content", f["slug"]),
              ("franquicia", f["nombre"]),
              ("ficha", S.absoluta(f["_url"]))]
    q = "&".join(f"{k}={quote(str(v), safe='')}" for k, v in params)
    return base + ("&" if "?" in base else "?") + q + (f"#{ancla}" if ancla else "")


def datos_asesoria(f, ubicacion: str) -> str:
    """Atributos de los enlaces de asesoramiento que lee app.js para el evento click_advisory."""
    return (f' data-asesoria="{ubicacion}" data-franquicia="{esc(f["slug"])}"'
            f' data-franquicia-nombre="{esc(f["nombre"])}" data-franquicia-sector="{esc(f["_sector"]["nombre"])}"')


def tarjeta(S, f, nivel: int = 3) -> str:
    s = f["_sector"]
    url = S.url(f["_url"])
    nombre = esc(f["nombre"])
    perfiles = " ".join(f["perfiles"])
    inv = "" if f["inversion"] is None else f["inversion"]
    locales = "" if f["establecimientos"] is None else f["establecimientos"]
    inv_html = euros(f["inversion"]) if f["inversion"] is not None else no_pub("No publica")
    fuente = "Datos de su web oficial" + (f" · {fecha_corta(f['_consultado'])}" if f["_consultado"] else "")
    asesoria = url_asesoria(S, f)
    if asesoria:
        web = (f'<a class="btn btn-linea btn-sm" href="{esc(asesoria)}" target="_blank" rel="noopener"{datos_asesoria(f, "tarjeta")}>Asesoramiento'
               f'<span class="sr"> para invertir en {nombre}, de {esc(S.asesoria.get("nombre") or "")} '
               '(se abre en otra pestaña)</span></a>')
    else:
        web = (f'<a class="btn btn-linea btn-sm" href="{esc(f["web"])}" target="_blank" rel="noopener">Web oficial'
               f'<span class="sr"> de {nombre} (se abre en otra pestaña)</span></a>') if f["web"] else ""
    return f'''<article class="tarjeta" data-slug="{f['slug']}" data-sector="{f['sector']}" data-subsector="{f['_sub_slug']}" data-inversion="{inv}" data-establecimientos="{locales}" data-perfiles="{perfiles}" data-nombre="{nombre}" style="--marca-f:{f['color']}">
  <div class="tarjeta-banda"><button type="button" class="btn-add btn-add--banda" data-add="{f['slug']}" data-nombre="{nombre}" aria-pressed="false">{icono('mas', 'ico ico-add')}{icono('check', 'ico ico-ok')}<span>Añadir</span><span class="sr"> {nombre} a tu selección</span></button><span class="monograma" aria-hidden="true">{esc(f['_iniciales'])}</span><span class="tarjeta-insignias">{''.join(insignias(f, 2))}</span></div>
  <div class="tarjeta-cuerpo">
    <h{nivel} class="tarjeta-nombre"><a href="{url}">{nombre}</a></h{nivel}>
    <p class="tarjeta-sub">{esc(f['subsector'])} · {esc(s['corto'])}</p>
    <dl class="tarjeta-datos">
      <div><dt>Inversión desde</dt><dd>{inv_html}</dd></div>
      <div><dt>Canon</dt><dd>{dato(f['_canon_corto'], 'No publica')}</dd></div>
      <div><dt>Royalty</dt><dd>{dato(f['_royalty_corto'], 'No publica')}</dd></div>
    </dl>
    <p class="tarjeta-linea">{icono('documento')}<span>{fuente}</span></p>
  </div>
  <div class="tarjeta-acciones">
    <a class="btn btn-senal btn-sm" href="{url}">Ver ficha</a>
    {web}
  </div>
</article>'''


def rejilla(S, lista, extra_clase="") -> str:
    return f'<div class="rejilla rejilla--tarjetas {extra_clase}">{"".join(tarjeta(S, f) for f in lista)}</div>'


def cubierta(S, p) -> str:
    cat = CATEGORIAS[p["categoria"]]
    codigo = S.sector[p["sector"]]["codigo"] if p["sector"] else ""
    cod = f'<span class="cubierta-cod">{codigo}</span>' if codigo else ""
    return (f'<span class="cubierta cubierta--{p["categoria"]}" aria-hidden="true">'
            f'<span class="cubierta-cat">{cat["singular"]}</span>{cod}'
            f'<span class="cubierta-dest">{esc(p["destacado"])}</span>'
            f'<span class="cubierta-fecha">{fecha_corta(p["fecha"])}</span></span>')


def tarjeta_post(S, p, *, grande=False, nivel=3) -> str:
    cat = CATEGORIAS[p["categoria"]]
    url = S.url(p["url"])
    clase = "post post--grande" if grande else "post"
    pat = '<span class="post-patro">Patrocinado</span>' if p.get("patrocinado") else ""
    if p["fecha"] == S.hoy:
        pat = '<span class="post-hoy">Hoy</span>' + pat
    return f'''<article class="{clase}">
  <a class="post-img" href="{url}" tabindex="-1" aria-hidden="true">{cubierta(S, p)}</a>
  <div class="post-cuerpo">
    <p class="post-meta"><a class="post-cat" href="{S.url('/actualidad/' + p['categoria'] + '/')}">{cat['nombre']}</a><time datetime="{p['fecha'].isoformat()}">{fecha_corta(p['fecha'])}</time>{pat}</p>
    <h{nivel} class="post-titulo"><a href="{url}">{esc(p['titulo'])}</a></h{nivel}>
    <p class="post-resumen">{esc(p['resumen'])}</p>
  </div>
</article>'''


def tile_sector(S, s) -> str:
    n = len(s["marcas"])
    cuenta = f"{n} marca{'s' if n != 1 else ''}" if n else "Próximamente"
    vacio = " sector--vacio" if not n else ""
    return (f'<a class="sector{vacio}" href="{S.url(s["url"])}">'
            f'<span class="sector-cod" aria-hidden="true">{s["codigo"]}</span>'
            f'<span class="sector-nombre">{esc(s["nombre"])}</span>'
            f'<span class="sector-num">{cuenta}</span></a>')


def linea_contacto(tipo: str, valor, envoltorio: str = "p") -> str:
    """Una línea de contacto con su icono; vacía si el dato no está en config.json."""
    if not valor:
        return ""
    if tipo == "correo":
        dato = f'<a href="mailto:{esc(valor)}">{esc(valor)}</a>'
    elif tipo == "telefono":
        dato = f'<a href="tel:{esc(valor.replace(" ", ""))}">{esc(valor)}</a>'
    else:
        dato = f"<span>{esc(valor)}</span>"
    return f"<{envoltorio}>{icono(tipo)}{dato}</{envoltorio}>"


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
    return (f'<div class="campo-check"><input type="checkbox" id="{pref}-priv" name="privacidad" required>'
            f'<label for="{pref}-priv">He leído y acepto la <a href="{S.url("/politica-de-privacidad/")}">política de privacidad</a>.</label></div>')


def formulario_lead(S, *, pref, tipo="solicitud", franquicias="", sector="", boton="Solicitar información",
                    llamada=True, mensaje=False, subsectores=None) -> str:
    llam = ""
    if llamada:
        llam = (f'<div class="campo"><label for="{pref}-franja">¿Te llamamos? <span class="opcional">(opcional)</span></label>'
                f'<select id="{pref}-franja" name="franja"><option value="">Prefiero email</option>'
                '<option>9:00 - 12:00</option><option>12:00 - 15:00</option><option>15:00 - 18:00</option>'
                '<option>18:00 - 21:00</option></select></div>')
    msg = ""
    if mensaje:
        msg = (f'<div class="campo campo--ancho"><label for="{pref}-msg">Mensaje <span class="opcional">(opcional)</span></label>'
               f'<textarea id="{pref}-msg" name="mensaje" rows="3" maxlength="800"></textarea></div>')
    subs = ""
    if subsectores:
        opciones = "".join(
            f'<li><input type="checkbox" id="{pref}-sub-{i}" name="subsectores" value="{esc(n)}">'
            f'<label for="{pref}-sub-{i}">{esc(n)}</label></li>' for i, n in enumerate(subsectores))
        subs = f'<fieldset class="campo-subs"><legend>¿Qué te interesa?</legend><ul class="chips-check">{opciones}</ul></fieldset>'
    return f'''<form class="form" data-form="{tipo}" novalidate>
  <input type="hidden" name="tipo" value="{tipo}"><input type="hidden" name="franquicias" value="{esc(franquicias)}"><input type="hidden" name="sector" value="{esc(sector)}">
  <div class="campos">
    <div class="campo"><label for="{pref}-nombre">Nombre</label><input id="{pref}-nombre" name="nombre" autocomplete="name" required></div>
    <div class="campo"><label for="{pref}-email">Email</label><input id="{pref}-email" name="email" type="email" autocomplete="email" required></div>
    <div class="campo"><label for="{pref}-tel">Teléfono <span class="opcional">(opcional)</span></label><input id="{pref}-tel" name="telefono" type="tel" autocomplete="tel" inputmode="tel" pattern="[0-9 +\\(\\)\\-]{{9,}}"></div>
    <div class="campo"><label for="{pref}-prov">Provincia</label><select id="{pref}-prov" name="provincia" required><option value="">Elige provincia</option>{opciones_provincias(S)}</select></div>
    {llam}{msg}
  </div>
  {subs}
  {check_privacidad(S, pref)}
  <div class="campo-check"><input type="checkbox" id="{pref}-com" name="comunicaciones"><label for="{pref}-com">Quiero recibir novedades de franquicias que encajen conmigo.</label></div>
  <button class="btn btn-senal btn-bloque" type="submit">{boton}</button>
  <p class="form-estado" role="status" aria-live="polite"></p>
</form>'''


def newsletter(S, pref="nl") -> str:
    return f'''<section class="newsletter" aria-labelledby="{pref}-titulo"><div class="contenedor newsletter-in">
  <div class="newsletter-texto"><p class="eyebrow">Cada semana en tu correo</p><h2 id="{pref}-titulo">Suscríbete a la newsletter</h2><p>Las publicaciones de la semana y las fichas nuevas o actualizadas del directorio. Te das de baja con un clic.</p></div>
  <form class="form newsletter-form" data-form="newsletter" novalidate>
    <input type="hidden" name="tipo" value="newsletter">
    <div class="newsletter-fila"><label class="sr" for="{pref}-email">Email</label><input id="{pref}-email" name="email" type="email" autocomplete="email" placeholder="tu@email.com" required><button class="btn btn-senal" type="submit">Suscribirme</button></div>
    {check_privacidad(S, pref)}
    <p class="form-estado" role="status" aria-live="polite"></p>
  </form>
</div></section>'''


# ── Mapa de expansión ────────────────────────────────────────────────────

PULSOS = ["barcelona", "valencia", "sevilla", "bizkaia", "malaga", "a-coruna", "zaragoza", "illes-balears", "las-palmas", "murcia"]


def _xy(p):
    lat, lon = p["lat"], p["lon"]
    if lat < 30:  # Canarias, en recuadro
        return round(30 + (lon + 18.2) * 28, 1), round(410 + (29.5 - lat) * 30, 1)
    return round(24 + (lon + 9.6) * 35.4, 1), round(24 + (43.95 - lat) * 46, 1)


def mapa(S, *, modo="hero", activas=None, marcada=None, enlaces=False, etiqueta="") -> str:
    pts = {p["id"]: _xy(p) for p in S.provincias}
    mx, my = pts["madrid"]
    partes = ['<rect class="mapa-recuadro" x="14" y="400" width="164" height="72" rx="10"/>',
              '<text class="mapa-rotulo" x="24" y="418">Canarias</text>']
    if modo == "hero":
        orden = sorted(S.provincias, key=lambda p: math.dist(pts[p["id"]], (mx, my)))
        for i, p in enumerate(orden):
            if p["id"] == "madrid":
                continue
            x, y = pts[p["id"]]
            dx, dy = x - mx, y - my
            cx, cy = (mx + x) / 2 - dy * 0.18, (my + y) / 2 + dx * 0.18
            largo = round(math.hypot(dx, dy) * 1.07, 1)
            partes.append(f'<path class="ruta" d="M{mx} {my}Q{cx:.1f} {cy:.1f} {x} {y}" style="--l:{largo};--d:{i * 0.03:.2f}s"/>')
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
    if modo == "hero":
        partes.append(f'<circle class="hub-anillo" cx="{mx}" cy="{my}" r="12"/><circle class="hub" cx="{mx}" cy="{my}" r="6"/>')
        for i, pid in enumerate(PULSOS):
            x, y = pts[pid]
            partes.append(f'<circle class="pulso" cx="{x}" cy="{y}" r="5" style="--d:{i * 0.65:.2f}s"/>')
    if marcada:
        x, y = pts[marcada]
        partes.append(f'<circle class="marca-anillo" cx="{x}" cy="{y}" r="13"/>')
        ty = y - 20 if y > 40 else y + 28
        partes.append(f'<text class="mapa-etiqueta" x="{x}" y="{ty}" text-anchor="middle">{esc(S.provincia[marcada]["nombre"])}</text>')
    if modo == "hero":
        attrs = 'aria-hidden="true" focusable="false"'
    else:
        attrs = f'role="img" aria-label="{esc(etiqueta)}"'
    return f'<svg class="mapa mapa--{modo}" viewBox="0 0 500 480" {attrs}>{"".join(partes)}</svg>'


# ── Documento ────────────────────────────────────────────────────────────

def _menu(S) -> str:
    sectores = sorted(S.sectores, key=lambda s: s["nombre"])
    lis = "".join(
        f'<li><a href="{S.url(s["url"])}"><span>{esc(s["nombre"])}</span><span class="mega-num">{len(s["marcas"]) or ""}</span></a></li>'
        for s in sectores)
    rangos = "".join(f'<li><a href="{S.url("/franquicias-por-inversion/" + r["id"] + "/")}">{r["nombre"]}</a></li>' for r in RANGOS)
    donde = "".join(f'<li><a href="{S.url(c["ruta"])}"><strong>{c["titulo"]}</strong><span>{c["lema"]}</span></a></li>' for c in COLECCIONES)
    donde += (f'<li><a href="{S.url("/franquicias-por-provincias/")}"><strong>Franquicias por provincias</strong><span>Marcas que buscan franquiciado en tu zona</span></a></li>'
              f'<li><a href="{S.url("/rankings/")}"><strong>Rankings</strong><span>Más locales, menor inversión y menor canon</span></a></li>')
    cats = "".join(f'<li><a href="{S.url("/actualidad/" + k + "/")}">{v["nombre"]}</a></li>' for k, v in CATEGORIAS.items())
    herramientas = [
        ("/asistente/", "brujula", "Asistente", "Te propone marcas según tu inversión, zona y perfil"),
        ("/comparador/", "columnas", "Comparador", "Enfrenta hasta tres franquicias, dato a dato"),
        ("/calculadora-de-rentabilidad/", "calculadora", "Calculadora", "Beneficio mensual y plazo de recuperación"),
    ]
    herr = "".join(f'<li><a href="{S.url(r)}">{icono(i, "ico ico-herr")}<span><strong>{t}</strong><span>{d}</span></span></a></li>' for r, i, t, d in herramientas)
    total = len(S.franquicias)

    def item(ident, texto, panel, clase=""):
        return (f'<li class="nav-item" data-menu><button class="nav-boton" type="button" aria-expanded="false" aria-controls="menu-{ident}">'
                f'{texto}{icono("chevron", "ico ico-chev")}</button><div class="nav-panel {clase}" id="menu-{ident}">{panel}</div></li>')

    mega = (f'<div class="mega"><div class="mega-sectores"><p class="mega-titulo">Por sector</p><ul class="mega-lista">{lis}</ul></div>'
            f'<div class="mega-lado"><p class="mega-titulo">Por inversión</p><ul class="mega-rangos">{rangos}</ul>'
            f'<a class="btn btn-marca btn-sm" href="{S.url("/franquicias/")}">Ver las {total} franquicias</a></div></div>')
    actualidad = (f'<div class="panel-cols"><ul class="panel-lista">'
                  f'<li><a href="{S.url("/actualidad/")}"><strong>Toda la actualidad</strong></a></li>{cats}</ul>'
                  f'<ul class="panel-lista"><li><a href="{S.url("/guia-del-franquiciado/")}">Guía del franquiciado</a></li>'
                  f'<li><a href="{S.url("/preguntas-frecuentes/")}">Preguntas frecuentes</a></li>'
                  f'<li><a href="{S.url("/rankings/")}">Rankings con datos</a></li>'
                  f'<li><a href="{S.url("/franquicias-por-provincias/")}">Expansión por provincias</a></li></ul></div>')
    return ('<ul class="nav-lista">'
            + item("franquicias", "Franquicias", mega, "nav-panel--mega")
            + item("invertir", "Dónde invertir", f'<ul class="panel-lista panel-lista--desc">{donde}</ul>', "nav-panel--medio")
            + item("actualidad", "Actualidad", actualidad, "nav-panel--medio")
            + item("herramientas", "Herramientas", f'<ul class="panel-lista panel-lista--herr">{herr}</ul>')
            + f'<li class="nav-item nav-item--movil"><a class="btn btn-senal btn-bloque" href="{S.url("/anunciate/")}">Anuncia tu franquicia</a></li>'
            + "</ul>")


def cabecera(S) -> str:
    return f'''<header class="cabecera" id="cabecera">
  <div class="contenedor cabecera-in">
    {logo(S)}
    <nav class="nav" id="nav" aria-label="Principal">{_menu(S)}</nav>
    <div class="cabecera-acciones">
      <button class="icono-boton" type="button" data-abrir-busqueda aria-label="Buscar" aria-controls="busqueda" aria-expanded="false">{icono('buscar')}</button>
      <a class="btn btn-senal btn-sm cabecera-cta" href="{S.url('/anunciate/')}">Anuncia tu franquicia</a>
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
    redes = "".join(
        f'<li><a class="icono-boton" href="{esc(u)}" target="_blank" rel="noopener" aria-label="{n.capitalize()}">{icono(n)}</a></li>'
        for n, u in S.cfg.get("redes", {}).items() if u and n in ICONOS)
    redes_html = f'<ul class="pie-redes">{redes}</ul>' if redes else ""

    def col(titulo, enlaces):
        lis = "".join(f'<li><a href="{S.url(r)}">{t}</a></li>' for t, r in enlaces)
        return f'<div><h2 class="pie-titulo">{titulo}</h2><ul>{lis}</ul></div>'

    franq = [("Todas las franquicias", "/franquicias/")] + [(x["titulo"], x["ruta"]) for x in COLECCIONES] + [("Por provincias", "/franquicias-por-provincias/")]
    actual = [("Toda la actualidad", "/actualidad/")] + [(v["nombre"], f"/actualidad/{k}/") for k, v in CATEGORIAS.items()] + [("Guía del franquiciado", "/guia-del-franquiciado/"), ("Preguntas frecuentes", "/preguntas-frecuentes/")]
    herr = [("Asistente", "/asistente/"), ("Comparador", "/comparador/"), ("Calculadora de rentabilidad", "/calculadora-de-rentabilidad/"), ("Rankings", "/rankings/"), ("Buscador", "/buscar/")]
    marcas = [("Anuncia tu franquicia", "/anunciate/"), ("Registra tu franquicia", "/registra-tu-franquicia/"), ("Quiénes somos", "/quienes-somos/"), ("Contacto", "/contacto/")]
    demo = ('<div class="contenedor"><p class="pie-demo">Versión de prueba: los formularios todavía no envían datos. '
            'Los datos de cada marca proceden de su web oficial, con la fuente y la fecha en su ficha, y no están verificados por la marca.</p></div>'
            if S.demo else "")
    return f'''<footer class="pie">
  <div class="contenedor pie-in">
    <div class="pie-marca">
      {logo(S, "logo logo--pie")}
      <p>{esc(S.cfg.get("lema", ""))}. Fichas comparables, rankings con criterio y una publicación nueva cada día.</p>
      <ul class="pie-contacto">
        {linea_contacto('correo', c.get('email'), 'li')}{linea_contacto('telefono', c.get('telefono'), 'li')}{linea_contacto('pin', c.get('direccion'), 'li')}
      </ul>
      {redes_html}
    </div>
    <nav class="pie-cols" aria-label="Mapa del sitio">
      {col("Franquicias", franq)}{col("Actualidad", actual)}{col("Herramientas", herr)}{col("Para marcas", marcas)}
    </nav>
  </div>
  <div class="pie-legal"><div class="contenedor pie-legal-in">
    <p>© {S.anio} {esc(S.nombre)}</p>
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
    <p>Usamos cookies técnicas para que la web funcione y, solo si las aceptas, cookies analíticas para medir las visitas. <a href="{S.url('/politica-de-cookies/')}">Más información</a></p>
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
    <div class="opcion-cookie"><div><p class="opcion-t">Técnicas</p><p>Recuerdan tu elección de cookies, el tema de color y tu selección de franquicias.</p></div><span class="chip-estado">Siempre activas</span></div>
    <div class="opcion-cookie"><div><p class="opcion-t"><label for="ck-analitica">Analíticas</label></p><p>Nos dicen qué contenidos interesan, con datos agregados.</p></div><input class="interruptor" type="checkbox" id="ck-analitica" role="switch"></div>
    <div class="modal-pie"><button class="btn btn-marca" type="button" data-cookies="guardar">Guardar preferencias</button></div>
  </div>
</dialog>
{extra}
<div class="bandeja" id="bandeja" hidden>
  <div class="contenedor bandeja-in">
    <p class="bandeja-txt"><strong data-bandeja-n>0</strong> <span data-bandeja-label>seleccionadas</span></p>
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
        "endpoint": form.get("endpoint", ""),
        "endpointNewsletter": form.get("endpoint_newsletter", "") or form.get("endpoint", ""),
        "demo": S.demo,
        "email": S.cfg.get("contacto", {}).get("email", ""),
        "ga4": S.cfg.get("analitica", {}).get("ga4_id", ""),
        "sectores": [{"id": s["id"], "nombre": s["nombre"], "url": S.url(s["url"]),
                      "subs": [{"n": x["nombre"], "s": x["slug"]} for x in s["subs"]]}
                     for s in sorted(S.sectores, key=lambda x: x["nombre"])],
    }
    return json_seguro(datos)


def json_seguro(datos) -> str:
    """JSON listo para incrustar en una etiqueta <script> sin cerrarla por accidente."""
    return json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def documento(S, *, ruta, titulo, descripcion, cuerpo, titulo_seo=None, jsonld=(), imagen=None,
              tipo_og="website", noindex=False, clase="", publicado=None, extra="", version_css="", version_js="") -> str:
    tseo = titulo_seo or f"{titulo} | {S.nombre}"
    canon = S.absoluta(ruta)
    img = S.absoluta(imagen or "/assets/img/og-por-defecto.png")
    an = S.cfg.get("analitica", {})
    verif = ""
    if an.get("google_site_verification"):
        verif += f'<meta name="google-site-verification" content="{esc(an["google_site_verification"])}">\n'
    if an.get("bing_site_verification"):
        verif += f'<meta name="msvalidate.01" content="{esc(an["bing_site_verification"])}">\n'
    articulo = ""
    if publicado:
        articulo = (f'<meta property="article:published_time" content="{publicado}">\n'
                    f'<meta property="article:modified_time" content="{publicado}">\n')
    # En modo de prueba (datos legales sin rellenar) ninguna página se indexa
    robots = ('<meta name="robots" content="noindex, follow">\n' if noindex or S.demo
              else '<meta name="robots" content="index, follow, max-image-preview:large">\n')
    ld = "".join('<script type="application/ld+json">' + json_seguro(x) + "</script>\n" for x in jsonld if x)
    aviso = ('<div class="aviso-demo"><div class="contenedor">Versión de prueba · Datos tomados de la web oficial de cada marca, sin verificar por ellas</div></div>'
             if S.demo else "")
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
<meta name="theme-color" content="#0b4f42">
{verif}<link rel="icon" href="{S.url('/favicon.svg')}" type="image/svg+xml">
<link rel="apple-touch-icon" href="{S.url('/assets/img/apple-touch-icon.png')}">
<link rel="manifest" href="{S.url('/manifest.webmanifest')}">
<link rel="alternate" type="application/rss+xml" title="{esc(S.nombre)}" href="{S.url('/rss.xml')}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Schibsted+Grotesk:wght@500;700;800;900&display=swap">
<link rel="stylesheet" href="{S.url('/assets/css/estilos.css')}?v={version_css}">
<script>try{{var t=localStorage.getItem("fex-tema");if(t)document.documentElement.setAttribute("data-theme",t)}}catch(e){{}}</script>
<script type="application/json" id="fex-config">{config_js(S)}</script>
{ld}<script src="{S.url('/assets/js/app.js')}?v={version_js}" defer></script>
</head>
<body class="{clase}">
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
