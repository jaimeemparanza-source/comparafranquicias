"""Plantillas de página. Cada función devuelve un dict con ruta, html, fecha y si se indexa."""
from __future__ import annotations

import datetime as dt
import json
import re
from urllib.parse import quote

from . import pictos, seo, ui
from .base import DIAS, esc, euros, fecha_corta, fecha_larga, frase_inversion, miles, minuscula, normalizar, porcentaje, tiempo_lectura
from .md import markdown
from .sitio import CATEGORIAS, COLECCIONES, PASOS_UNIRSE, PERFILES, RANGOS, SINONIMOS, sinonimos_sub
from .ui import dato, icono

ORDENES = [("relevancia", "Más datos"), ("recientes", "Más recientes"), ("inversion-asc", "Menor inversión"),
           ("inversion-desc", "Mayor inversión"), ("establecimientos", "Más locales"), ("nombre", "Nombre (A-Z)")]

# Casillas del directorio: parámetro de la URL (?sin-canon=1) y texto visible
CASILLAS = [("sin-local", "Sin local"), ("sin-canon", "Sin canon"), ("sin-royalty", "Sin royalty"),
            ("internacional", "Internacional"), ("con-inversion", "Con inversión conocida")]


def _consulta(S) -> str:
    """Cuándo se revisaron los datos: «el 3 de diciembre de 2026» o «entre el 2 y el 3 de diciembre de 2026»."""
    fin = S.consulta or S.hoy
    ini = S.consulta_min or fin
    if ini == fin:
        return f"el {fecha_larga(fin)}"
    if (ini.year, ini.month) == (fin.year, fin.month):
        return f"entre el {ini.day} y el {fecha_larga(fin)}"
    return f"entre el {fecha_larga(ini)} y el {fecha_larga(fin)}"


TITULOS_SECTOR = {"online": "Franquicias online", "ecologicas": "Franquicias ecológicas",
                  "inmobiliarias": "Franquicias inmobiliarias"}


def _pg(S, ruta, html, lastmod=None, indexable=True):
    return {"ruta": ruta, "html": html, "lastmod": lastmod or S.hoy, "indexable": indexable}


def _doc(S, **kw):
    return ui.documento(S, version_css=getattr(S, "version_css", ""), version_js=getattr(S, "version_js", ""), **kw)


def titulo_sector(s) -> str:
    return TITULOS_SECTOR.get(s["id"], "Franquicias de " + s["nombre"][0].lower() + s["nombre"][1:])


def _rango_sector(s) -> str:
    """Inversión de las marcas del sector: «De 6.500 a 950.000 €», «Desde 50.000 €» o vacío."""
    if s.get("inv_min") is None:
        return ""
    if s["inv_min"] == s["inv_max"]:
        return f"Desde {euros(s['inv_min'])}"
    return f"De {miles(s['inv_min'])} a {euros(s['inv_max'])}"


def _consultora(S) -> str:
    return esc(S.asesoria.get("nombre") or "")


def _md(S, texto):
    def bloque(nombre, params):
        return bloque_franquicias(S, params) if nombre == "franquicias" else ""
    return markdown(texto, url=S.url, bloque=bloque)


def _ruta_lista(S, params) -> str:
    """Listado del directorio con las mismas marcas que una tabla de un artículo."""
    if params.get("filtro") == "sin-canon":
        return "/franquicias-sin-canon/"
    if params.get("filtro"):
        return f"/franquicias/?{params['filtro']}=1"
    if params.get("sector"):
        return S.sector[params["sector"]]["url"] + (f"?subsector={params['subsector']}" if params.get("subsector") else "")
    return "/franquicias/"


def bloque_franquicias(S, params) -> str:
    lista = list(S.franquicias)
    if params.get("sector"):
        lista = [f for f in lista if f["sector"] == params["sector"]]
    if params.get("subsector"):
        # Se indica con el slug del subsector, p. ej. subsector=cuidado-de-mayores
        lista = [f for f in lista if f["_sub_slug"] == params["subsector"]]
    if params.get("max"):
        lista = [f for f in lista if f["inversion"] is not None and f["inversion"] <= int(params["max"])]
    if params.get("min"):
        lista = [f for f in lista if f["inversion"] is not None and f["inversion"] > int(params["min"])]
    if params.get("filtro") == "sin-local":
        lista = [f for f in lista if f["_sin_local"]]
    if params.get("filtro") == "sin-canon":
        lista = [f for f in lista if f["canon_entrada"] == 0]
    if params.get("filtro") == "sin-royalty":
        lista = [f for f in lista if f["_sin_royalty"]]
    orden = params.get("orden", "inversion")
    claves = {"inversion": ("inversion", False), "establecimientos": ("establecimientos", True),
              "canon": ("canon_entrada", False), "royalty": ("_royalty_num", False)}
    if orden not in claves:
        orden = "inversion"
    campo, desc = claves[orden]
    if orden != "inversion":
        # Un ranking por locales, canon o royalty solo incluye a las marcas de las que tenemos ese dato
        lista = [f for f in lista if f[campo] is not None]
    con_dato = sorted([f for f in lista if f[campo] is not None], key=lambda f: f[campo], reverse=desc)
    sin_dato = sorted([f for f in lista if f[campo] is None], key=lambda f: normalizar(f["nombre"]))
    lista = con_dato + sin_dato
    total, resumen = len(lista), ""
    if params.get("limite"):
        lista = lista[:int(params["limite"])]
    elif total > 30 and not params.get("max"):
        # Con cientos de marcas, la tabla entera no ayuda: van las primeras con ese dato y un enlace al resto
        lista = (con_dato if len(con_dato) >= 5 else lista)[:20]
        cuales = f"{len(lista)} de"
        if orden == "inversion" and con_dato:
            cuales = f"Las {len(lista)} con {'menor ' if len(con_dato) > len(lista) else ''}inversión conocida, de"
        resumen = f'{cuales} {miles(total)} marcas. <a href="{S.url(_ruta_lista(S, params))}">Ver todas en el directorio</a>. '
    if not lista:
        return ('<p class="nota">Todavía no hay marcas en el directorio que cumplan este criterio. '
                'Las iremos incorporando a medida que conozcamos sus condiciones.</p>')
    columnas = {"inversion": ("sector", "inversion", "canon", "royalty"),
                "establecimientos": ("sector", "establecimientos", "inversion"),
                "canon": ("sector", "canon", "royalty", "inversion"),
                "royalty": ("sector", "royalty", "canon", "inversion")}[orden]
    barra = {"inversion": "inversion", "establecimientos": "establecimientos"}.get(orden)
    return (f'<figure class="figura-ranking">{ui.tabla_ranking(S, lista, columnas, barra=barra)}'
            f'<figcaption>{resumen}Investigación propia de {esc(S.nombre)}, con datos revisados {_consulta(S)}. '
            '«Sin datos» indica que no tenemos ese dato.</figcaption></figure>')


# ── Bloques reutilizables ────────────────────────────────────────────────

def buscador(S, pref) -> str:
    """Buscador de la portada: texto libre, sector e inversión. Sin JavaScript envía a /franquicias/."""
    return f'''<form class="buscador" action="{S.url('/franquicias/')}" method="get" role="search" data-buscador>
  <div class="buscador-campo buscador-campo--q"><label for="{pref}-q">Qué buscas</label><input id="{pref}-q" name="q" type="search" placeholder="Marca, actividad o sector" autocomplete="off" enterkeyhint="search"></div>
  <div class="buscador-campo"><label for="{pref}-sector">Sector</label><select id="{pref}-sector" name="sector"><option value="">Todos los sectores</option>{ui.opciones_sectores(S, solo_con_marcas=True)}</select></div>
  <div class="buscador-campo"><label for="{pref}-inv">Inversión</label><select id="{pref}-inv" name="inversion"><option value="">Cualquier inversión</option>{ui.opciones_rangos()}</select></div>
  <button class="btn btn-senal buscador-boton" type="submit">{icono('buscar')}<span>Buscar</span></button>
</form>'''


# Tarjetas que un listado largo lleva ya en la página. Las demás las pinta app.js con /datos/franquicias.json al
# bajar o al filtrar: con todas dentro, el directorio y las 52 provincias pesarían varios megas cada una.
EN_PAGINA = 24


def en_pagina(lista) -> list:
    """Marcas que van pintadas en la página: todas si son pocas; si no, las primeras."""
    return lista if len(lista) <= EN_PAGINA + 6 else lista[:EN_PAGINA]


def indice_marcas(S, lista, titulo: str, *, letras: bool = False) -> str:
    """Enlaces a todas las marcas de un listado largo, por orden alfabético: sirven sin JavaScript y a los buscadores."""
    grupos = {}
    for f in sorted(lista, key=lambda x: normalizar(x["nombre"])):
        inicial = normalizar(f["nombre"])[:1].upper()
        grupos.setdefault((inicial if inicial.isalpha() else "0-9") if letras else "", []).append(
            f'<li><a href="{S.url(f["_url"])}">{esc(f["nombre"])}</a></li>')
    bloques = "".join((f'<h3 class="az-letra">{k}</h3>' if k else "") + f'<ul class="az-lista">{"".join(v)}</ul>'
                      for k, v in grupos.items())
    return (f'<details class="az" id="de-la-a-a-la-z"><summary>{titulo} <span class="az-n">{miles(len(lista))}</span></summary>'
            f'<div class="az-cuerpo">{bloques}</div></details>')


def listado(S, lista, *, pref="ls", sector_fijo=None, regla="", indice="", letras=False) -> str:
    """Listado con filtros. regla dice a app.js qué marcas son («todas», «sector:id» o «provincia:id»); si no se
    da, la página lleva la lista de sus slugs. indice es el título del índice alfabético de los listados largos."""
    if sector_fijo:
        campo_sector = f'<input type="hidden" name="sector" value="{sector_fijo["id"]}">'
        subs = "".join(f'<option value="{x["slug"]}">{esc(x["nombre"])}</option>' for x in sector_fijo["subs"]
                       if any(f["_sub_slug"] == x["slug"] for f in lista))
        attr_sub = "data-subsector-fijo"
    else:
        campo_sector = (f'<div class="filtro"><label for="{pref}-sector">Sector</label><select id="{pref}-sector" name="sector" data-sector-select>'
                        f'<option value="">Todos</option>{ui.opciones_sectores(S, solo_con_marcas=True)}</select></div>')
        subs = ""
        attr_sub = "data-subsector-select"
    perfiles = "".join(f'<option value="{k}">{v["nombre"]}</option>' for k, v in PERFILES.items())
    ordenes = "".join(f'<option value="{k}">{t}</option>' for k, t in ORDENES)
    # Solo se ofrecen las casillas que dejan alguna marca en esta lista
    cuenta = {"sin-local": sum(1 for f in lista if f["_sin_local"]),
              "sin-canon": sum(1 for f in lista if f["canon_entrada"] == 0),
              "sin-royalty": sum(1 for f in lista if f["_sin_royalty"]),
              "internacional": sum(1 for f in lista if f["_internacional"]),
              "con-inversion": sum(1 for f in lista if f["inversion"] is not None)}
    casillas = "".join(f'<label class="chip-check"><input type="checkbox" name="{k}" value="1"><span>{t} <small>{cuenta[k]}</small></span></label>'
                       for k, t in CASILLAS if cuenta[k])
    casillas_html = (f'<fieldset class="filtro filtro--casillas"><legend>Condiciones</legend><div class="chips-check">{casillas}</div></fieldset>'
                     if casillas else "")
    n = len(lista)
    vistas = en_pagina(lista)
    resto = attrs = ""
    if len(vistas) < n:
        attrs = f' data-total="{n}" data-lista="{regla or " ".join(f["slug"] for f in lista)}"'
        resto = (f'<div class="listado-mas" data-mas hidden><p data-mas-texto>Ves {len(vistas)} de {miles(n)} franquicias</p>'
                 '<button class="btn btn-linea" type="button" data-mas-boton>Ver más franquicias</button></div>'
                 + (indice_marcas(S, lista, indice, letras=letras) if indice else ""))
    return f'''<div class="listado" data-listado{attrs}>
  <h2 class="sr">Listado de franquicias</h2>
  <form class="filtros" data-filtros aria-label="Buscar y filtrar franquicias">
    <div class="filtros-fila">
      <div class="filtro filtro--q"><label for="{pref}-q">Buscar en el listado</label><div class="campo-icono">{icono('buscar')}<input id="{pref}-q" name="q" type="search" placeholder="Marca, actividad o sector: cafetería, gimnasio…" autocomplete="off" enterkeyhint="search"></div></div>
      <button class="btn btn-linea filtros-toggle" type="button" data-filtros-toggle aria-expanded="false" aria-controls="{pref}-mas">{icono('filtro')}<span>Filtros</span><span class="filtros-n" data-filtros-n hidden></span></button>
    </div>
    <div class="filtros-mas" id="{pref}-mas" data-filtros-mas>
      {campo_sector}
      <div class="filtro"><label for="{pref}-sub">Subsector</label><select id="{pref}-sub" name="subsector" {attr_sub}><option value="">Todos</option>{subs}</select></div>
      <div class="filtro"><label for="{pref}-inv">Inversión</label><select id="{pref}-inv" name="inversion"><option value="">Cualquiera</option>{ui.opciones_rangos()}</select></div>
      <div class="filtro"><label for="{pref}-perfil">Perfil</label><select id="{pref}-perfil" name="perfil"><option value="">Todos</option>{perfiles}</select></div>
      <div class="filtro"><label for="{pref}-orden">Ordenar por</label><select id="{pref}-orden" name="orden">{ordenes}</select></div>
      {casillas_html}
    </div>
  </form>
  <div class="listado-barra"><p class="listado-conteo" data-conteo aria-live="polite"><strong>{miles(n)}</strong> {'franquicia' if n == 1 else 'franquicias'}</p><ul class="activos" data-activos aria-label="Filtros activos" hidden></ul><button class="btn-texto" type="button" data-limpiar hidden>Quitar filtros</button></div>
  <div class="rejilla rejilla--tarjetas" data-rejilla>{"".join(ui.tarjeta(S, f) for f in vistas)}</div>
  <div class="vacio" data-vacio hidden><p class="vacio-t">Ninguna franquicia cumple todos los filtros</p><p>Prueba con otra palabra u otro rango de inversión, o quita algún filtro. Si no sabes por dónde empezar, el asistente te propone marcas según tu inversión y tu zona.</p><div class="vacio-acciones"><button class="btn btn-marca btn-sm" type="button" data-limpiar>Quitar filtros</button><a class="btn btn-linea btn-sm" href="{S.url('/asistente/')}">Probar el asistente</a></div></div>
  {resto}
</div>'''


def pasos_unirse() -> str:
    items = "".join(f'<li><p class="paso-t">{t}</p><p>{d}</p></li>' for t, d in PASOS_UNIRSE)
    return f'<ol class="pasos">{items}</ol>'


def posts_relacionados(S, sector=None, excluir=None, n=3) -> list:
    lista = [p for p in S.publicadas if p["slug"] != excluir]
    del_sector = [p for p in lista if sector and p["sector"] == sector]
    resto = [p for p in lista if p not in del_sector]
    return (del_sector + resto)[:n]


def _seccion(contenido: str, clase: str = "") -> str:
    """Envuelve un bloque en una sección; vacío si no hay contenido (p. ej. sin asesoramiento configurado)."""
    if not contenido:
        return ""
    return f'<section class="seccion {clase}"><div class="contenedor">{contenido}</div></section>'


# ── Portada ──────────────────────────────────────────────────────────────

def _trio_portada(S) -> list:
    """Tres marcas de sectores distintos con inversión, canon y royalty conocidos: la comparativa de la portada."""
    elegidas, vistos = [], set()
    for f in sorted(S.coleccion("condiciones"), key=lambda x: (-x["_completo"], normalizar(x["nombre"]))):
        if f["sector"] not in vistos:
            elegidas.append(f)
            vistos.add(f["sector"])
        if len(elegidas) == 3:
            break
    return elegidas


def _comparativa_portada(S, trio) -> str:
    if len(trio) < 2:
        return ""
    filas = [("Inversión desde", lambda f: euros(f["inversion"]) if f["inversion"] is not None else ui.no_pub()),
             ("Canon de entrada", lambda f: dato(f["_canon_corto"])),
             ("Royalty", lambda f: dato(f["_royalty_corto"])),
             ("Locales", lambda f: dato(f["_red_corta"]))]
    cab = "".join(
        f'<th scope="col"><a href="{S.url(f["_url"])}">{pictos.marca(f, "xs")}'
        f'<span>{esc(f["nombre"])}</span></a><span class="hero-comp-sub">{esc(f["_sector"]["corto"])}</span></th>'
        for f in trio)
    cuerpo = "".join(f'<tr><th scope="row">{t}</th>' + "".join(f"<td>{fn(f)}</td>" for f in trio) + "</tr>" for t, fn in filas)
    url = S.url("/comparador/?f=" + ",".join(f["slug"] for f in trio))
    return f'''<figure class="hero-comp">
  <figcaption class="hero-comp-cab"><span class="hero-comp-eyebrow">{icono('columnas')} Comparativa con datos reales</span><span class="hero-comp-t">Tres marcas, los mismos datos</span></figcaption>
  <div class="hero-comp-tabla"><table><thead><tr><th scope="col"><span class="sr">Dato</span></th>{cab}</tr></thead><tbody>{cuerpo}</tbody></table></div>
  <div class="hero-comp-pie"><span>{icono('documento')} Investigación propia de {esc(S.nombre)}</span><a class="enlace-flecha" href="{url}">Abrir en el comparador {icono('flecha')}</a></div>
</figure>'''


def inicio(S):
    F = S.franquicias
    n_sect = len(S.sectores_activos)
    con_inv = sum(1 for f in F if f["inversion"] is not None)
    atajos = [("Hasta 60.000 €", "/franquicias-baratas/"), ("Sin canon de entrada", "/franquicias-sin-canon/"),
              ("Sin local", "/franquicias/?sin-local=1"), ("Condiciones a la vista", "/franquicias-con-condiciones-publicadas/"),
              ("Nuevas incorporaciones", "/franquicias/?orden=recientes")]
    atajos_html = "".join(f'<li><a class="chip chip--hero" href="{S.url(r)}">{t}</a></li>' for t, r in atajos)
    hero = f'''<section class="hero">
  <div class="contenedor hero-in">
    <div class="hero-texto">
      <p class="hero-eyebrow">Directorio y comparador de franquicias en España</p>
      <h1 class="hero-titulo">Compara franquicias con datos que investigamos marca a marca</h1>
      <p class="hero-sub">{miles(len(F))} franquicias investigadas una a una, con la inversión, el canon y el royalty cuando los conocemos. Busca, filtra y compara gratis, sin registrarte.</p>
      {buscador(S, "h")}
      <ul class="hero-atajos" aria-label="Búsquedas rápidas">{atajos_html}</ul>
    </div>
    {_comparativa_portada(S, _trio_portada(S))}
  </div>
</section>'''

    ultima = fecha_corta(S.consulta) if S.consulta else "—"
    franja = f'''<section class="franja" aria-label="El directorio en cifras">
  <div class="contenedor franja-in">
    <dl class="franja-datos">
      <div><dt>franquicias en el directorio</dt><dd>{miles(len(F))}</dd></div>
      <div><dt>sectores con marcas</dt><dd>{n_sect}</dd></div>
      <div><dt>con inversión conocida</dt><dd>{con_inv}</dd></div>
      <div><dt>última revisión de datos</dt><dd>{ultima}</dd></div>
    </dl>
    <p class="franja-nota">{icono('escudo')}<span>Investigamos cada marca una a una y resumimos sus condiciones con nuestras palabras. Si no tenemos un dato, lo verás como «Sin datos»: nunca lo estimamos.</span></p>
  </div>
</section>'''

    destacadas = S.coleccion("condiciones")
    sec_destacadas = f'''<section class="seccion">
  <div class="contenedor">
    {ui.seccion_cab("Marcas con las condiciones a la vista", "Conocemos su inversión, su canon de entrada y su royalty: los tres datos básicos para comparar.", ("Ver la lista", S.url("/franquicias-con-condiciones-publicadas/")))}
    <div class="carrusel" data-carrusel>
      <div class="carrusel-pista" data-carrusel-pista tabindex="0" role="region" aria-label="Marcas con las condiciones a la vista">{"".join(ui.tarjeta(S, f) for f in destacadas)}</div>
      <div class="carrusel-ctrl"><button class="icono-boton" type="button" data-carrusel-prev aria-label="Ver anteriores">{icono('izquierda')}</button><button class="icono-boton" type="button" data-carrusel-next aria-label="Ver siguientes">{icono('derecha')}</button></div>
    </div>
  </div>
</section>'''

    rangos = []
    for r in RANGOS:
        lista = S.por_rango(r["id"])
        lo = r["min"]
        hi = r["max"] or max([f["inversion"] for f in lista] + [400000])
        puntos = "".join(f'<span class="tira-punto" style="--x:{(f["inversion"] - lo) / (hi - lo) * 100:.1f}%"></span>' for f in lista)
        rangos.append(f'''<a class="rango" href="{S.url('/franquicias-por-inversion/' + r['id'] + '/')}">
  <span class="rango-t">{r['nombre']}</span>
  <span class="rango-n"><strong>{miles(len(lista))}</strong> franquicias</span>
  <span class="tira" aria-hidden="true">{puntos}</span>
  <span class="tira-escala" aria-hidden="true"><span>{euros(lo)}</span><span>{euros(hi)}</span></span>
  <span class="rango-cta">Ver franquicias {icono('flecha')}</span>
</a>''')
    sec_inversion = f'''<section class="seccion seccion--alt">
  <div class="contenedor">
    {ui.seccion_cab("¿Cuánto quieres invertir?", "Cada punto es una marca colocada según su inversión inicial. Las marcas sin este dato no aparecen aquí.")}
    <div class="rangos">{"".join(rangos)}</div>
  </div>
</section>'''

    principales = S.sectores_activos[:11]
    tiles = "".join(ui.tile_sector(S, s, detalle=True) for s in principales)
    tiles += (f'<a class="sector sector--todos" href="{S.url("/sectores/")}"><span class="picto sector-cod" style="--em:#4A5A72" aria-hidden="true">{icono("lista")}</span>'
              f'<span class="sector-nombre">Todos los sectores</span><span class="sector-num">{n_sect} con marcas</span></a>')
    sec_sectores = f'''<section class="seccion">
  <div class="contenedor">
    {ui.seccion_cab("Elige un sector", "Los sectores con más marcas en el directorio y su inversión mínima.", ("Ver todos los sectores", S.url("/sectores/")))}
    <div class="rejilla-sectores">{tiles}</div>
  </div>
</section>'''

    nuevas = S.nuevas[:6]
    notas = {f["slug"]: f"Añadida al directorio el {fecha_corta(f['_alta'])}" for f in nuevas if f["_alta"]}
    sec_nuevas = f'''<section class="seccion seccion--alt">
  <div class="contenedor">
    {ui.seccion_cab("Nuevas incorporaciones", "Las últimas marcas que hemos investigado y añadido al directorio.", ("Ver por fecha de alta", S.url("/franquicias/?orden=recientes")))}
    {ui.rejilla(S, nuevas, notas=notas)}
  </div>
</section>'''

    consultora = _consultora(S)
    sec_asesoria = _seccion(ui.bloque_asesoria(
        S, origen="inicio", titulo="¿Quieres que alguien revise contigo una franquicia antes de invertir?",
        texto=f"{consultora}, consultora de franquicias, te ayuda a analizar la marca que te interesa —sus números, su red y su contrato— y a contrastarla antes de firmar."))

    publican = [("La inversión", lambda f: f["inversion"] is not None),
                ("El canon de entrada", lambda f: f["_canon_txt"] is not None),
                ("El royalty", lambda f: f["royalty"] is not None),
                ("La superficie del local", lambda f: f["superficie"] is not None),
                ("El tamaño de su red", lambda f: f["_red_corta"] is not None),
                ("La duración del contrato", lambda f: f["duracion"] is not None)]
    total = len(F) or 1
    filas = "".join(
        f'<li><div class="exp-fila"><span class="exp-nombre">{t}<small>{miles(k)} de {miles(len(F))} marcas</small></span>'
        f'<span class="exp-barra" style="--v:{k / total:.3f}"><span></span></span><span class="exp-num">{round(k / total * 100)} %</span></div></li>'
        for t, k in ((t, sum(1 for f in F if cond(f))) for t, cond in publican))
    sec_metodo = f'''<section class="seccion seccion--oscura">
  <div class="contenedor exp-in">
    <div class="exp-texto">
      <p class="eyebrow">Cómo hacemos las fichas</p>
      <h2>Investigación propia, marca a marca</h2>
      <p>Investigamos cada franquicia una a una y resumimos sus condiciones con nuestras palabras, con la fecha de la última revisión. Si no tenemos un dato, lo marcamos como «Sin datos» en lugar de estimarlo. Al lado, de cuántas marcas del directorio tenemos cada dato.</p>
      <a class="btn btn-claro" href="{S.url('/quienes-somos/')}">Cómo trabajamos</a>
    </div>
    <ol class="exp-lista" aria-label="Marcas del directorio con cada dato">{filas}</ol>
  </div>
</section>'''

    herramientas = [
        ("/comparador/", "columnas", "Comparador", "Enfrenta hasta tres franquicias dato a dato: inversión, cuotas, local y red."),
        ("/asistente/", "brujula", "Asistente", "Te propone marcas según tu inversión, tu provincia y tu perfil, y te explica por qué."),
        ("/calculadora-de-rentabilidad/", "calculadora", "Calculadora", "Estima el beneficio mensual y el plazo de recuperación con tus propias cifras."),
    ]
    herr = "".join(f'<a class="herramienta" href="{S.url(r)}">{icono(i, "ico herramienta-ico")}<span class="herramienta-t">{t}</span><span class="herramienta-d">{d}</span><span class="enlace-flecha">Abrir {icono("flecha")}</span></a>'
                   for r, i, t, d in herramientas)
    sec_herr = f'''<section class="seccion">
  <div class="contenedor">
    {ui.seccion_cab("Herramientas para decidir con datos", "Gratis y sin registrarte. Funcionan con los mismos datos de las fichas.")}
    <div class="herramientas">{herr}</div>
  </div>
</section>'''

    recientes = S.publicadas[:4]
    cats = "".join(f'<li><a class="chip" href="{S.url("/actualidad/" + k + "/")}">{v["nombre"]}</a></li>'
                   for k, v in CATEGORIAS.items() if any(p["categoria"] == k for p in S.publicadas))
    if recientes:
        principal = ui.tarjeta_post(S, recientes[0], grande=True)
        otras = "".join(ui.tarjeta_post(S, p) for p in recientes[1:])
        actualidad = f'<div class="actualidad"><div class="actualidad-principal">{principal}</div><div class="actualidad-lista">{otras}</div></div>'
    else:
        actualidad = '<p class="nota">Muy pronto publicaremos las primeras noticias.</p>'
    sec_actualidad = f'''<section class="seccion seccion--alt">
  <div class="contenedor">
    {ui.seccion_cab("Noticias y guías de franquicias, cada día", f"Una publicación nueva cada mañana: noticias, guías, análisis de sectores y rankings con datos. Actualizado el {fecha_larga(S.hoy)}.", ("Toda la actualidad", S.url("/actualidad/")))}
    {actualidad}
    <ul class="chips chips--enlaces chips--centro">{cats}</ul>
  </div>
</section>'''

    faqs_vis = S.faqs[:6]
    faqs = "".join(f'<details class="faq"><summary>{esc(x["p"])}</summary><p>{esc(x["r"])}</p></details>' for x in faqs_vis)
    sec_faq = f'''<section class="seccion">
  <div class="contenedor faq-in">
    <div>{ui.seccion_cab("Resolvemos tus dudas", "Lo que más nos preguntan quienes buscan su primera franquicia.", ("Todas las preguntas", S.url("/preguntas-frecuentes/")))}</div>
    <div class="faqs">{faqs}</div>
  </div>
</section>'''

    sec_marcas = f'''<section class="banda-marcas"><div class="contenedor banda-marcas-in">
  <p><strong>¿Tienes una franquicia?</strong> Corrige o completa la ficha de tu marca, o dala de alta en el directorio.</p>
  <div class="banda-marcas-acciones"><a class="btn btn-linea btn-sm" href="{S.url('/registra-tu-franquicia/')}">Registrar mi franquicia</a><a class="btn-texto" href="{S.url('/anunciate/')}">Planes para marcas</a></div>
</div></section>'''

    cuerpo = (hero + franja + sec_destacadas + sec_inversion + sec_sectores + sec_nuevas + sec_asesoria
              + sec_metodo + sec_herr + sec_actualidad + sec_faq + sec_marcas)
    html = _doc(S, ruta="/", titulo=S.nombre, titulo_seo=f"{S.nombre}: directorio de franquicias en España",
                descripcion=S.cfg["descripcion"], cuerpo=cuerpo, clase="pagina-inicio", datos_pagina={"tipo": "inicio"},
                jsonld=[seo.organizacion(S), seo.sitio_web(S), seo.faq(S, faqs_vis)])
    return _pg(S, "/", html)


# ── Directorio y listados ────────────────────────────────────────────────

def directorio(S):
    ruta = "/franquicias/"
    m = [("Inicio", "/"), ("Franquicias", ruta)]
    tiles = "".join(ui.tile_sector(S, s, detalle=True) for s in S.sectores_activos)
    cuerpo = (ui.cabecera_pagina(S, titulo="Todas las franquicias", eyebrow="Directorio", ruta_migas=m,
                                 intro=f"{miles(len(S.franquicias))} marcas investigadas una a una, con la inversión, el canon, el royalty y los requisitos cuando los conocemos. Busca por marca o actividad, filtra por sector, inversión o condiciones y pulsa «Comparar» en las que te interesen.")
              + f'<section class="seccion seccion--listado"><div class="contenedor">{listado(S, S.franquicias, pref="dir", regla="todas", indice="Todas las marcas, de la A a la Z", letras=True)}</div></section>'
              + f'<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Explora por sector", "", ("Todos los sectores", S.url("/sectores/")))}<div class="rejilla-sectores">{tiles}</div></div></section>')
    html = _doc(S, ruta=ruta, titulo="Directorio de franquicias en España",
                descripcion=f"Directorio de {miles(len(S.franquicias))} franquicias en España: la inversión, el canon, el royalty y los requisitos que conocemos de cada marca, con investigación propia.",
                cuerpo=cuerpo, datos_pagina={"tipo": "listado"},
                jsonld=[seo.migas(S, m), seo.lista(S, "Directorio de franquicias", S.franquicias, en_pagina(S.franquicias))])
    return _pg(S, ruta, html)


def sector_pagina(S, s):
    ruta = s["url"]
    marcas = s["marcas"]
    n = len(marcas)
    titulo = titulo_sector(s)
    m = [("Inicio", "/"), ("Franquicias", "/franquicias/"), (s["nombre"], ruta)]
    rango = _rango_sector(s)
    publican = f"{s['con_inv']} de {n}" if n else "—"
    datos = (f'<dl class="pcab-datos"><div><dt>Marcas</dt><dd>{n}</dd></div>'
             f'<div><dt>Inversión</dt><dd>{rango or "—"}</dd></div>'
             f'<div><dt>Con inversión conocida</dt><dd>{publican}</dd></div></dl>')
    extra = f'<div class="pcab-sector">{pictos.sector(s, " sector-cod--grande")}{datos}</div>'
    cab = ui.cabecera_pagina(S, titulo=titulo, eyebrow="Sector", intro=esc(s["intro"]), ruta_migas=m, extra=extra, clase="pcab--sector")
    if n:
        conteo = {}
        for f in marcas:
            conteo[f["_sub_slug"]] = conteo.get(f["_sub_slug"], 0) + 1
        chips = "".join(f'<li><button class="chip" type="button" data-chip-sub="{x["slug"]}" aria-pressed="false">{esc(x["nombre"])} <span>{conteo[x["slug"]]}</span></button></li>'
                        for x in s["subs"] if x["slug"] in conteo)
        chips_html = f'<ul class="chips chips--filtro" aria-label="Subsectores">{chips}</ul>' if len(conteo) > 1 else ""
        bloque = chips_html + listado(S, marcas, pref="sec-l", sector_fijo=s, regla=f"sector:{s['id']}",
                                      indice=f"Todas las marcas de {esc(s['corto'].lower())}, por orden alfabético")
    else:
        bloque = (f'<div class="vacio vacio--visible"><p class="vacio-t">Aún no hay marcas de {esc(s["corto"].lower())} en el directorio</p>'
                  '<p>Las incorporaremos cuando encontremos marcas del sector que publiquen sus condiciones. Mientras tanto, mira los sectores que ya tienen marcas. Si eres franquiciador de este sector, puedes registrar tu marca.</p>'
                  f'<div class="vacio-acciones"><a class="btn btn-marca btn-sm" href="{S.url("/sectores/")}">Ver sectores con marcas</a>'
                  f'<a class="btn btn-linea btn-sm" href="{S.url("/registra-tu-franquicia/")}">Registrar mi franquicia</a></div></div>')
    claves = "".join(f"<li>{esc(c)}</li>" for c in s["claves"])
    relacionados = posts_relacionados(S, s["id"], n=2)
    lecturas = (f'<h2 class="mt">Lecturas recomendadas</h2><div class="posts-mini">{"".join(ui.tarjeta_post(S, p) for p in relacionados)}</div>'
                if relacionados else "")
    otros = "".join(f'<li><a class="chip" href="{S.url(x["url"])}">{esc(x["nombre"])}</a></li>' for x in S.sectores_activos if x["id"] != s["id"])
    asesoria = ui.bloque_asesoria(
        S, origen="sector", sector=s["id"], areas=False, clase="asesoria--compacta",
        titulo=f"¿Te interesa una franquicia de {esc(s['corto'].lower())}?",
        texto=f"Si quieres analizar con alguien las marcas del sector antes de decidir, {_consultora(S)} te ayuda a preseleccionar las que encajan con tu capital y tu zona, y a revisarlas.")
    cuerpo = f'''{cab}
<section class="seccion seccion--listado"><div class="contenedor">{bloque}</div></section>
<section class="seccion seccion--alt"><div class="contenedor dos-col">
  <div><h2>Claves del sector</h2><ul class="lista-check">{claves}</ul>{lecturas}</div>
  <div><h2>Cómo unirte a una franquicia en 5 pasos</h2>{pasos_unirse()}</div>
</div></section>
{_seccion(asesoria)}
<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Otros sectores", "", ("Todos los sectores", S.url("/sectores/")))}<ul class="chips chips--enlaces">{otros}</ul></div></section>'''
    if n:
        desc = (f"{titulo} en España: {n} {'marca' if n == 1 else 'marcas'}"
                + (f" con inversión desde {euros(s['inv_min'])}" if s["inv_min"] is not None else "")
                + ". Compara la inversión, el canon y el royalty que conocemos.")
    else:
        desc = f"{titulo}: claves del sector y cómo elegir marca. Aún no hay marcas de este sector en el directorio."
    jsonld = [seo.migas(S, m)] + ([seo.lista(S, titulo, marcas, en_pagina(marcas))] if n else [])
    # Un sector sin marcas es una página casi vacía: se puede visitar, pero no se indexa
    html = _doc(S, ruta=ruta, titulo=titulo, descripcion=desc, cuerpo=cuerpo, jsonld=jsonld, noindex=not n,
                datos_pagina={"tipo": "sector", "sector": s["id"]})
    return _pg(S, ruta, html, indexable=bool(n))


def sectores_pagina(S):
    ruta = "/sectores/"
    m = [("Inicio", "/"), ("Sectores", ruta)]
    activos = S.sectores_activos
    vacios = sorted([s for s in S.sectores if not s["marcas"]], key=lambda x: normalizar(x["nombre"]))
    tarjetas = []
    for s in activos:
        n = len(s["marcas"])
        subs = sorted({f["subsector"] for f in s["marcas"]}, key=normalizar)
        subs_txt = ", ".join(subs[:4]) + ("…" if len(subs) > 4 else "")
        rango = _rango_sector(s)
        inv = (f'<span class="sc-inv"><span class="sr">Inversión: </span>{rango}</span>' if rango
               else f'<span class="sc-inv">{ui.no_pub("Sin datos de inversión")}</span>')
        tarjetas.append(
            f'<li><a class="sector-card" href="{S.url(s["url"])}">{pictos.sector(s)}'
            f'<span class="sc-cuerpo"><span class="sc-nombre">{esc(s["nombre"])}</span><span class="sc-subs">{esc(subs_txt)}</span></span>'
            f'<span class="sc-datos"><span class="sc-n"><strong>{n}</strong> {"marca" if n == 1 else "marcas"}</span>{inv}</span></a></li>')
    vacios_html = ""
    if vacios:
        lis = "".join(f"<li><span class=\"chip chip--apagado chip--picto\">{pictos.mini(s)}{esc(s['nombre'])}</span></li>" for s in vacios)
        vacios_html = _seccion(ui.seccion_cab("Sectores sin marcas todavía", "Los incorporaremos a medida que investiguemos marcas del sector.")
                               + f'<ul class="chips">{lis}</ul>', "seccion--alt")
    desc = (f"Franquicias por sectores en España: {len(activos)} sectores con marcas en el directorio, cuántas franquicias tiene cada uno "
            "y su inversión mínima.")
    cuerpo = (ui.cabecera_pagina(S, titulo="Sectores de franquicia", eyebrow="Sectores", ruta_migas=m,
                                 intro=f"{len(activos)} sectores con marcas en el directorio. En cada uno verás sus franquicias, su inversión y las claves para elegir.")
              + f'<section class="seccion"><div class="contenedor"><ul class="sectores-lista">{"".join(tarjetas)}</ul></div></section>'
              + vacios_html)
    html = _doc(S, ruta=ruta, titulo="Sectores de franquicia", titulo_seo=f"Franquicias por sectores | {S.nombre}",
                descripcion=desc, cuerpo=cuerpo, datos_pagina={"tipo": "sectores"},
                jsonld=[seo.migas(S, m), seo.coleccion(S, "Sectores de franquicia", ruta, desc,
                                                       [(titulo_sector(s), s["url"]) for s in activos])])
    return _pg(S, ruta, html)


def coleccion_pagina(S, c):
    lista = S.coleccion(c["id"])
    m = [("Inicio", "/"), ("Dónde invertir", "/franquicias/"), (c["titulo"], c["ruta"])]
    extra = f'<details class="criterio"><summary>Cómo hacemos esta lista</summary><p>{esc(c["criterio"])}</p></details>'
    otras = "".join(f'<li><a class="chip" href="{S.url(x["ruta"])}">{x["titulo"]}</a></li>' for x in COLECCIONES if x["id"] != c["id"])
    cuerpo = (ui.cabecera_pagina(S, titulo=c["h1"], eyebrow="Dónde invertir", intro=esc(c["intro"]), ruta_migas=m, extra=extra)
              + f'<section class="seccion seccion--listado"><div class="contenedor">{listado(S, lista, pref="col", indice="Todas las marcas de esta lista, por orden alfabético")}</div></section>'
              + f'<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Otras listas")}<ul class="chips chips--enlaces">{otras}</ul></div></section>')
    html = _doc(S, ruta=c["ruta"], titulo=c["h1"],
                descripcion=f"{c['intro']} {miles(len(lista))} marcas en el directorio.",
                cuerpo=cuerpo, datos_pagina={"tipo": "listado"}, jsonld=[seo.migas(S, m), seo.lista(S, c["h1"], lista, en_pagina(lista))])
    return _pg(S, c["ruta"], html)


def inversion_pagina(S, r):
    ruta = f"/franquicias-por-inversion/{r['id']}/"
    lista = S.por_rango(r["id"])
    titulo = f"Franquicias con inversión {r['nombre'][0].lower() + r['nombre'][1:]}"
    m = [("Inicio", "/"), ("Franquicias", "/franquicias/"), (r["nombre"], ruta)]
    otras = "".join(f'<li><a class="chip" href="{S.url("/franquicias-por-inversion/" + x["id"] + "/")}">{x["nombre"]}</a></li>' for x in RANGOS if x["id"] != r["id"])
    intro = (f"{miles(len(lista))} franquicias cuya inversión inicial está en este rango, ordenadas de menor a mayor. "
             "Las marcas sin datos de inversión no aparecen. Recuerda sumar el alquiler, las fianzas y un colchón de tesorería para los primeros meses.")
    cuerpo = (ui.cabecera_pagina(S, titulo=titulo, eyebrow="Por inversión", intro=intro, ruta_migas=m)
              + f'<section class="seccion seccion--listado"><div class="contenedor">{listado(S, lista, pref="inv", indice="Todas las marcas de este rango, por orden alfabético")}</div></section>'
              + f'<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Otros rangos de inversión")}<ul class="chips chips--enlaces">{otras}</ul></div></section>')
    html = _doc(S, ruta=ruta, titulo=titulo, descripcion=f"{titulo}: {miles(len(lista))} marcas, con el canon y el royalty cuando los conocemos.",
                cuerpo=cuerpo, datos_pagina={"tipo": "listado"}, jsonld=[seo.migas(S, m), seo.lista(S, titulo, lista, en_pagina(lista))])
    return _pg(S, ruta, html)


def provincias_indice(S):
    ruta = "/franquicias-por-provincias/"
    m = [("Inicio", "/"), ("Franquicias por provincias", ruta)]
    comunidades = {}
    for p in sorted(S.provincias, key=lambda x: x["nombre"]):
        comunidades.setdefault(p["comunidad"], []).append(p)
    bloques = []
    for com in sorted(comunidades):
        lis = "".join(f'<li><a href="{S.url("/franquicias-en/" + p["id"] + "/")}">{esc(p["nombre"])}</a><span>{miles(len(S.en_provincia(p["id"])))}</span></li>'
                      for p in comunidades[com])
        bloques.append(f'<div class="comunidad"><h2>{esc(com)}</h2><ul>{lis}</ul></div>')
    cuerpo = (ui.cabecera_pagina(S, titulo="Franquicias por provincias", eyebrow="Expansión", ruta_migas=m,
                                 intro="Elige tu provincia para ver qué marcas del directorio no la excluyen. Solo conocemos las zonas de expansión de unas pocas marcas, así que confirma siempre con cada una si hay zona disponible.")
              + f'''<section class="seccion"><div class="contenedor provincias-in">
  <figure class="mapa-caja">{ui.mapa(S, modo="indice", enlaces=True, etiqueta="Mapa de provincias de España con franquicias en expansión")}<figcaption>Cada punto es una provincia. Las marcas cuyas zonas no conocemos aparecen en todas.</figcaption></figure>
  <div class="comunidades">{"".join(bloques)}</div>
</div></section>''')
    html = _doc(S, ruta=ruta, titulo="Franquicias por provincias",
                descripcion="Franquicias por provincia en España: elige la tuya y compara las marcas que no la excluyen.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


def provincia_pagina(S, p):
    ruta = f"/franquicias-en/{p['id']}/"
    lista = S.en_provincia(p["id"])
    especificas = [f for f in lista if f["zonas"] is not None]
    sectores = {}
    for f in lista:
        sectores[f["_sector"]["id"]] = sectores.get(f["_sector"]["id"], 0) + 1
    top_sect = sorted(sectores.items(), key=lambda x: -x[1])[:6]
    titulo = f"Franquicias en {p['nombre']}"
    m = [("Inicio", "/"), ("Por provincias", "/franquicias-por-provincias/"), (p["nombre"], ruta)]
    nombres_esp = _lista_humana([f["nombre"] for f in especificas[:4]])
    intro = (f"{miles(len(lista))} marcas del directorio no excluyen {p['nombre']} ({p['comunidad']}). "
             + (f"{nombres_esp} {'la incluye entre sus zonas de expansión' if len(especificas) == 1 else 'la incluyen entre sus zonas de expansión'}. " if especificas else "")
             + "De la mayoría no conocemos sus zonas, así que pregunta a cada marca si tiene zona disponible.")
    chips = "".join(f'<li><a class="chip" href="{S.url(S.sector[k]["url"])}">{esc(S.sector[k]["corto"])} <span>{v}</span></a></li>' for k, v in top_sect)
    vecinas = [x for x in S.provincias if x["comunidad"] == p["comunidad"] and x["id"] != p["id"]]
    otras = vecinas or sorted(S.provincias, key=lambda x: abs(x["lat"] - p["lat"]) + abs(x["lon"] - p["lon"]))[1:7]
    otras_html = "".join(f'<li><a class="chip" href="{S.url("/franquicias-en/" + x["id"] + "/")}">{esc(x["nombre"])}</a></li>' for x in otras)
    extra = f'<ul class="chips chips--enlaces chips--claro" aria-label="Sectores con más marcas">{chips}</ul>'
    asesoria = ui.bloque_asesoria(
        S, origen="provincia", provincia=p["id"], areas=False, como_funciona=True, clase="asesoria--compacta",
        titulo=f"¿Buscas franquicia en {esc(p['nombre'])}?",
        texto=f"{_consultora(S)} te ayuda a analizar las marcas que encajan con tu capital y a valorar tu zona antes de firmar.")
    cuerpo = f'''{ui.cabecera_pagina(S, titulo=titulo, eyebrow=esc(p["comunidad"]), intro=esc(intro), ruta_migas=m, extra=extra)}
<section class="seccion seccion--listado"><div class="contenedor">{listado(S, lista, pref="prov", regla=f"provincia:{p['id']}")}<p class="nota mt">¿Buscas una marca concreta? Están todas en el <a href="{S.url("/franquicias/#de-la-a-a-la-z")}">índice de la A a la Z</a>.</p></div></section>
<section class="seccion seccion--alt"><div class="contenedor dos-col dos-col--lead">
  <div><figure class="mapa-caja mapa-caja--mini">{ui.mapa(S, modo="provincia", marcada=p["id"], etiqueta="Ubicación de " + p["nombre"])}</figure>
  <h2>Otras provincias {"de " + esc(p["comunidad"]) if vecinas else "cercanas"}</h2><ul class="chips chips--enlaces">{otras_html}</ul></div>
  {asesoria}
</div></section>'''
    html = _doc(S, ruta=ruta, titulo=titulo,
                descripcion=f"{titulo}: {miles(len(lista))} marcas que no excluyen la provincia. Compara la inversión, el canon y el royalty que conocemos.",
                cuerpo=cuerpo, datos_pagina={"tipo": "provincia", "provincia": p["id"]},
                jsonld=[seo.migas(S, m), seo.lista(S, titulo, lista, en_pagina(lista))])
    return _pg(S, ruta, html)


# ── Ficha de franquicia ──────────────────────────────────────────────────

def _lista_humana(nombres) -> str:
    nombres = list(nombres)
    if len(nombres) <= 1:
        return "".join(nombres)
    return ", ".join(nombres[:-1]) + " y " + nombres[-1]


def _zonas_txt(S, f) -> str:
    zonas = f["zonas"]
    if zonas is None:
        return "No conocemos las provincias en las que busca franquiciados. Pregunta a la marca si hay zona disponible en la tuya."
    if "*" in zonas:
        return "Busca franquiciados en toda España."
    fuera = {p["id"] for p in S.provincias} - set(zonas)
    if len(fuera) <= 4:
        nombres = []
        canarias = {"las-palmas", "santa-cruz-de-tenerife"}
        if canarias <= fuera:
            nombres.append("Canarias")
            fuera -= canarias
        nombres += sorted(S.provincia[i]["nombre"] for i in fuera)
        return f"Busca franquiciados en toda España salvo {_lista_humana(nombres)}."
    return ("Busca franquiciados en "
            + _lista_humana(S.provincia[z]["nombre"] for z in zonas if z in S.provincia) + ".")


def _revisar(f) -> list:
    """Lo que el candidato debería comprobar con la marca, empezando por los datos que no tenemos."""
    faltan = []
    if f["_inv_txt"] is None:
        faltan.append("la inversión total")
    if f["_canon_txt"] is None:
        faltan.append("el canon de entrada")
    if f["royalty"] is None:
        faltan.append("el royalty")
    if f["publicidad"] is None:
        faltan.append("el canon de publicidad")
    if f["duracion"] is None:
        faltan.append("la duración del contrato")
    r = []
    if faltan:
        r.append(f"Pide por escrito {_lista_humana(faltan)}: no {'tenemos ese dato' if len(faltan) == 1 else 'tenemos esos datos'}.")
    if f.get("aviso"):
        r.append(f["aviso"])
    r += ["Pide el desglose de la inversión (obra, equipamiento, stock, canon y fianzas) y suma un colchón de tesorería para los primeros meses.",
          "Habla con franquiciados actuales y pregunta cuántos locales se han abierto y cerrado en los últimos tres años.",
          "Exige la información precontractual por escrito al menos 20 días hábiles antes de firmar o pagar nada."]
    return r


def _comparativa_sector(S, f) -> str:
    """Compara la marca con la media de su sector (o del directorio) en los datos que tenemos."""
    s = f["_sector"]
    propio = len(s["marcas"]) >= 3
    base = [x for x in (s["marcas"] if propio else S.franquicias) if x["slug"] != f["slug"]]
    titulo = f"{esc(f['nombre'])} frente a " + (f"las franquicias de {esc(s['corto'].lower())}" if propio else "la media del directorio")
    campos = [("Inversión inicial", "inversion", euros),
              ("Canon de entrada", "canon_entrada", lambda v: euros(v) if v else "Sin canon"),
              ("Royalty sobre ventas", "_royalty_num", lambda v: porcentaje(v) if v else "Sin royalty"),
              ("Establecimientos", "establecimientos", miles)]
    filas = []
    for etiqueta, campo, fmt in campos:
        valor = f[campo]
        grupo = [x[campo] for x in base if x[campo] is not None]
        if valor is None or len(grupo) < 3:  # con menos de tres marcas la media no dice nada
            continue
        media = sum(grupo) / len(grupo)
        # Medias redondeadas para que se lean de un vistazo
        media = round(media, {"_royalty_num": 1, "inversion": -3, "canon_entrada": -2}.get(campo, 0))
        tope = max(valor, media) or 1
        if media and abs(valor - media) / media >= 0.05:
            dif = f"{'+' if valor > media else '−'}{round(abs(valor - media) / media * 100)} %"
        elif media or not valor:
            dif = "en la media"
        else:
            dif = "por encima"
        filas.append(
            f'<div class="cs-fila"><p class="cs-t">{etiqueta}</p>'
            f'<div class="cs-barras" aria-hidden="true"><span class="cs-barra cs-barra--marca" style="--v:{valor / tope:.3f}"></span>'
            f'<span class="cs-barra" style="--v:{media / tope:.3f}"></span></div>'
            f'<p class="cs-val"><strong>{fmt(valor)}</strong><span>media de {len(grupo)}: {fmt(media)} · <b class="cs-dif">{dif}</b></span></p></div>')
    if not filas:
        return ""
    return (f'<section class="bloque" id="frente-al-sector" style="--marca-f:{f["color"]}"><h2>{titulo}</h2>'
            f'<p class="cs-leyenda"><span class="cs-punto cs-punto--marca"></span>{esc(f["nombre"])}'
            f'<span class="cs-punto"></span>Media de las marcas con ese dato</p>'
            f'<div class="comparar-sector">{"".join(filas)}</div></section>')


def _faqs_ficha(S, f) -> list:
    n = f["nombre"]
    inv = (f"Inversión: {minuscula(f['_inv_txt'])}." if f["_inv_txt"]
           else f"No tenemos el dato de la inversión total de {n}.")
    if f["inversion_nota"]:
        inv += " " + f["inversion_nota"]
    if f["canon_entrada"] == 0:
        canon = "No cobra canon de entrada."
    elif f["_canon_txt"]:
        canon = f"Canon de entrada: {minuscula(f['_canon_txt'])}."
    else:
        canon = "No tenemos el dato del canon de entrada."
    if f["_sin_royalty"]:
        royalty = "No cobra royalty."
    elif f["royalty"]:
        royalty = f"Royalty: {minuscula(f['royalty'])}."
    else:
        royalty = "No tenemos el dato del royalty."
    local = (f"Superficie del local: {minuscula(f['superficie'])}." if f["superficie"]
             else "No tenemos el dato de la superficie mínima del local.")
    if f["poblacion"]:
        local += f" Población mínima: {minuscula(f['poblacion'])}."
    faqs = [{"p": f"¿Cuánto cuesta abrir una franquicia {n}?", "r": f"{inv} {canon} {royalty}"},
            {"p": f"¿Qué local necesita una franquicia {n}?", "r": local},
            {"p": f"¿Dónde busca franquiciados {n}?", "r": _zonas_txt(S, f)}]
    if f["destaca"]:
        faqs.append({"p": f"¿Qué ofrece {n} a sus franquiciados?",
                     "r": "La marca destaca: " + "; ".join(minuscula(x) for x in f["destaca"]) + "."})
    if f["perfil"]:
        faqs.append({"p": f"¿Qué perfil de franquiciado busca {n}?", "r": f["perfil"]})
    faqs.append({"p": f"¿Cuánto dura el contrato de franquicia de {n}?",
                 "r": f"El contrato dura {f['duracion']}." if f["duracion"]
                 else "No tenemos el dato de la duración del contrato."})
    revision = f"Los revisamos el {fecha_larga(f['_consultado'])}." if f["_consultado"] else "Los revisamos de forma periódica."
    faqs.append({"p": "¿Están actualizados los datos de esta ficha?",
                 "r": f"{revision} Son cifras orientativas de nuestra investigación, resumidas con nuestras palabras, y {n} "
                      "no las ha validado: confírmalas en la información precontractual antes de decidir."})
    return faqs


def _tabla_datos(filas) -> str:
    """Filas (etiqueta, valor, texto si falta). Con texto None, la fila solo aparece si tenemos el dato."""
    return "".join(f'<div><dt>{a}</dt><dd>{dato(b, vacio)}</dd></div>' for a, b, vacio in filas
                   if b not in (None, "") or vacio)


def ficha_pagina(S, f):
    s = f["_sector"]
    ruta = f["_url"]
    m = [("Inicio", "/"), ("Franquicias", "/franquicias/"), (s["nombre"], s["url"]), (f["nombre"], ruta)]
    nombre = esc(f["nombre"])
    externo = ' target="_blank" rel="noopener"'
    web = f["web"]
    consultora = _consultora(S)
    insig = "".join(f"<li>{x}</li>" for x in ui.insignias(f, 5))
    insig_html = f'<ul class="ficha-insignias">{insig}</ul>' if insig else ""
    consulta = fecha_larga(f["_consultado"]) if f["_consultado"] else ""
    revision_corta = f"Revisada el {fecha_corta(f['_consultado'])}" if f["_consultado"] else "Sin fecha de revisión"
    calc = S.url("/calculadora-de-rentabilidad/?franquicia=" + f["slug"])

    # Resumen: modelo de negocio, lo que destaca la marca y el perfil que busca
    opcionales = "".join(f'<h3>{t}</h3><p>{esc(f[k])}</p>' for k, t in (("historia", "Historia"), ("modelo", "Cómo funciona el negocio"),
                                                                     ("publico", "Clientes a los que se dirige")) if f.get(k))
    destaca = "".join(f"<li>{esc(v)}</li>" for v in f["destaca"])
    sub_destaca = f'<h3>Lo que destaca {nombre}</h3><ul class="lista-check">{destaca}</ul>' if destaca else ""
    perfiles = "".join(f'<li><a class="chip" href="{S.url("/franquicias/?perfil=" + p)}">{PERFILES[p]["nombre"]}</a></li>'
                       for p in f["perfiles"])
    sub_perfil = ""
    if f["perfil"] or perfiles:
        texto = f'<p>{esc(f["perfil"])}</p>' if f["perfil"] else ""
        chips = (f'<ul class="chips chips--enlaces">{perfiles}</ul>'
                 '<p class="nota">Orientación de la redacción según el modelo y la inversión de la marca.</p>') if perfiles else ""
        sub_perfil = f'<h3>Perfil del franquiciado</h3>{texto}{chips}'
    sec_resumen = (f'<section class="bloque" id="resumen"><h2>Modelo de negocio de {nombre}</h2>'
                   f'<p class="bloque-lead">{esc(f["descripcion"])}</p>{opcionales}{sub_destaca}{sub_perfil}</section>')

    economicos = [("Inversión", f["_inv_txt"], "Sin datos"), ("Canon de entrada", f["_canon_txt"], "Sin datos"),
                  ("Royalty", f["royalty"], "Sin datos"), ("Canon de publicidad", f["publicidad"], "Sin datos"),
                  ("Capital propio", f.get("capital_propio"), None), ("Financiación", f.get("financiacion"), None),
                  ("Otros costes", f.get("otros_costes"), None)]
    nota_inv = esc(f["inversion_nota"]) + " " if f["inversion_nota"] else ""
    revisadas = f", revisadas el {consulta}" if consulta else ""
    revisada = f", revisada el {consulta}" if consulta else ""
    sec_eco = f'''<section class="bloque" id="datos-economicos"><h2>¿Cuánto cuesta abrir una franquicia {nombre}?</h2>
      <dl class="tabla-datos">{_tabla_datos(economicos)}</dl>
      <p class="nota">{nota_inv}Cifras orientativas de nuestra investigación{revisadas}. {nombre} no las ha validado: confírmalas en la información precontractual.</p>
      <a class="enlace-flecha" href="{calc}" data-interes="calculadora">Calcula tu rentabilidad con estos datos {icono('flecha')}</a>
    </section>'''

    red = f.get("red_txt") or f["_red_corta"]
    negocio = [("Superficie del local", f["superficie"], "Sin datos"), ("¿Necesita local?", f["_local_txt"], "Sin datos"),
               ("Población mínima", f["poblacion"], "Sin datos"), ("Red de establecimientos", red, "Sin datos"),
               ("Presencia internacional", "Sí, también fuera de España" if f["_internacional"] else None, None),
               ("Tipo de local", f.get("tipo"), None), ("Ubicación", f.get("ubicacion"), None),
               ("Personal", f.get("personal"), None), ("Requisitos", f.get("requisitos"), None),
               ("Formación", f.get("formacion"), None), ("Apoyo de la central", f.get("apoyo"), None)]
    sec_negocio = f'<section class="bloque" id="negocio"><h2>Características del negocio</h2><dl class="tabla-datos">{_tabla_datos(negocio)}</dl></section>'

    contrato = [("Duración del contrato", f["duracion"], "Sin datos"),
                ("Exclusividad territorial", f.get("exclusividad"), "Sin datos"),
                ("Renovación", f.get("renovacion"), None)]
    sec_contrato = (f'<section class="bloque" id="contrato"><h2>Condiciones del contrato</h2><dl class="tabla-datos">{_tabla_datos(contrato)}</dl>'
                    '<p class="nota">La exclusividad, la renovación, las causas de salida y los pagos de cada año deben figurar por escrito '
                    'en el contrato y en la información precontractual.</p></section>')

    empresa = [("Grupo o empresa", f["empresa"]), ("Año de fundación", str(f["fundacion"]) if f["fundacion"] else None),
               ("País de origen", f["pais"]), ("Expansión reciente", f.get("expansion_txt"))]
    empresa = [(a, b) for a, b in empresa if b]
    tabla_emp = "".join(f'<div><dt>{a}</dt><dd>{esc(b)}</dd></div>' for a, b in empresa)
    sec_empresa = f'<section class="bloque" id="empresa"><h2>Datos de la empresa</h2><dl class="tabla-datos">{tabla_emp}</dl></section>' if empresa else ""

    zonas_txt = _zonas_txt(S, f)
    if f["zonas"] is None:
        zonas_html = f'<p class="vacio-linea">{esc(zonas_txt)}</p>'
    else:
        activas = {p["id"] for p in S.provincias} if f["_zonas_todas"] else set(f["zonas"])
        mapa = ui.mapa(S, modo="zonas", activas=activas, etiqueta="Provincias donde " + f["nombre"] + " busca franquiciados")
        zonas_html = f'<div class="zonas"><figure class="mapa-caja mapa-caja--mini">{mapa}</figure><p>{esc(zonas_txt)}</p></div>'

    noticias = posts_relacionados(S, f["sector"], n=2)
    noticias_html = "".join(ui.tarjeta_post(S, p) for p in noticias)
    faqs = _faqs_ficha(S, f)
    faqs_html = "".join(f'<details class="faq"><summary>{esc(x["p"])}</summary><p>{esc(x["r"])}</p></details>' for x in faqs)
    revisar = "".join(f"<li>{esc(r)}</li>" for r in _revisar(f))
    # data-interes marca las acciones que cuentan como interés en la ficha (evento franchise_interest de app.js)
    reclamar = S.url("/registra-tu-franquicia/?marca=" + quote(f["nombre"]))

    contacto = f.get("contacto") or {}
    lineas = []
    if contacto.get("email"):
        lineas.append(f'<li>{icono("correo")}<a href="mailto:{esc(contacto["email"])}" data-interes="email">{esc(contacto["email"])}</a></li>')
    if contacto.get("telefono"):
        tel = "".join(c for c in contacto["telefono"] if c.isdigit() or c == "+")
        lineas.append(f'<li>{icono("telefono")}<a href="tel:{tel}" data-interes="telefono">{esc(contacto["telefono"])}</a></li>')
    contacto_html = f'<ul class="contacto-marca">{"".join(lineas)}</ul>' if lineas else ""

    # Los botones llevan al asesoramiento para inversores con el contexto de la ficha.
    # data-asesoria indica el botón (evento click_advisory) y data-interes, el interés en la ficha (franchise_interest).
    interes = ' data-interes="asesoramiento"'
    analizar = ui.enlace_asesoria(S, f'{icono("escudo")}Analizar esta franquicia', clase="btn btn-linea", origen="ficha",
                                  ubicacion="cabecera", f=f, sr=f": {f['nombre']}", extra_attr=interes)
    caja_asesoria = ""
    if analizar:
        cab_principal = analizar
        lateral_btn = ui.enlace_asesoria(S, "Solicitar asesoramiento", clase="btn btn-linea btn-bloque", origen="ficha",
                                         ubicacion="lateral", f=f, sr=f" para invertir en {f['nombre']}", extra_attr=interes)
        caja_lead = (f'<h2 class="caja-lead-titulo">Analízala antes de invertir</h2>'
                     f'<p class="caja-lead-sub">{consultora}, consultora de franquicias, revisa contigo la marca, los números, '
                     f'la red, el contrato y tu zona antes de que firmes. El asesoramiento lo presta {consultora}, no {nombre}.</p>'
                     f'{lateral_btn}')
        if lineas:
            caja_lead += f'<p class="caja-lead-sub">¿Prefieres escribir a la marca? Su contacto para candidatos:</p>{contacto_html}'
        movil_btn = ui.enlace_asesoria(S, "Recibir asesoramiento", clase="btn btn-linea", origen="ficha",
                                       ubicacion="barra_movil", f=f, sr=f" sobre {f['nombre']}", externo=False, extra_attr=interes)
        final_btn = ui.enlace_asesoria(S, f'Quiero saber más {icono("flecha")}', clase="btn btn-marca", origen="ficha",
                                       ubicacion="final", f=f, sr=f" sobre {f['nombre']}", externo=False, extra_attr=interes)
        etiqueta_lateral = f"Asesoramiento para invertir en {nombre}"
        # Bloque del final de la ficha (brief de captación de inversores, diciembre de 2026)
        caja_asesoria = f'''<div class="caja-asesoria">
      <div>
        <p class="eyebrow">Asesoramiento de {consultora}</p>
        <p class="caja-asesoria-t">¿Quieres saber más sobre esta franquicia?</p>
        <p class="caja-asesoria-txt">Te ayudamos a analizar oportunidades de inversión, comparar franquicias y encontrar la opción que mejor se adapte a tus objetivos.</p>
      </div>
      {final_btn}
    </div>'''
    else:
        via = ("Este es su contacto para candidatos:" if lineas
               else "Usa el contacto para candidatos que indica su web oficial.")
        boton_web = (f'<a class="btn btn-linea btn-bloque" href="{esc(web)}"{externo} data-interes="web_oficial">'
                     f'Ir a la web oficial {icono("flecha")}</a>') if web else ""
        cab_principal = (f'<a class="btn btn-linea" href="{esc(web)}"{externo} data-interes="web_oficial">'
                         f'{icono("enlace")} Web oficial</a>') if web else ""
        caja_lead = (f'<h2 class="caja-lead-titulo">Pide las condiciones a la marca</h2>'
                     f'<p class="caja-lead-sub">{esc(S.nombre)} no tramita solicitudes para {nombre}. {via}</p>'
                     f'{contacto_html}{boton_web}')
        movil_btn = '<a class="btn btn-linea" href="#contactar" data-interes="como_contactar">Cómo contactar</a>'
        etiqueta_lateral = f"Cómo contactar con {nombre}"
    cifra_clase = "caja-lead-cifra" if f["_inv_txt"] else "caja-lead-cifra caja-lead-cifra--np"
    cifra = esc(f["_inv_txt"]) if f["_inv_txt"] else "Sin datos de inversión"
    lecturas = (f'<section class="bloque"><h2>Lecturas relacionadas</h2><div class="posts-mini">{noticias_html}</div></section>'
                if noticias else "")
    if f["inversion"] is not None:
        movil_dato = f'<span>Inversión desde</span><strong>{euros(f["inversion"])}</strong>'
    else:
        movil_dato = '<span>Inversión</span><strong>Sin datos</strong>'

    frente = _comparativa_sector(S, f)
    secciones = [("resumen", "Resumen"), ("datos-economicos", "Datos económicos"), ("negocio", "Negocio"), ("contrato", "Contrato")]
    if frente:
        secciones.append(("frente-al-sector", "Frente al sector"))
    secciones += [("revisar", "Antes de decidir"), ("zonas", "Zonas")]
    if sec_empresa:
        secciones.append(("empresa", "Empresa"))
    secciones += [("preguntas", "Preguntas"), ("sobre-los-datos", "Sobre los datos")]
    nav = ('<nav class="ficha-nav" aria-label="Secciones de la ficha" data-ficha-nav><ul>'
           + "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in secciones) + "</ul></nav>")

    cuerpo = f'''<section class="ficha-cab" style="--marca-f:{f['color']}" data-ficha="{esc(f['slug'])}" data-ficha-nombre="{nombre}" data-ficha-sector="{esc(s['nombre'])}">
  <div class="contenedor">
    {ui.migas(S, m)}
    <div class="ficha-cab-rejilla">
    <div class="ficha-cab-datos">
      <div class="ficha-cab-in">
        {pictos.marca(f, "xl", " ficha-logo", diferida=False)}
        <div class="ficha-titulos">
          <p class="eyebrow"><a href="{S.url(s['url'])}">{esc(s['nombre'])}</a> · {esc(f['subsector'])}</p>
          <h1><span class="ficha-h1-pre">Franquicia </span>{nombre}</h1>
          <p class="ficha-lema">{esc(f['lema'])}</p>
          {insig_html}
        </div>
      </div>
      <div class="ficha-acciones">
        <a class="btn btn-senal ficha-ir-info" href="#informacion">Quiero más información</a>
        {cab_principal}
        {ui.boton_comparar(f, "btn btn-linea btn-add", ' data-interes="comparar"')}
        <a class="btn-texto" href="{calc}" data-interes="calculadora">{icono('calculadora')} Calcular rentabilidad</a>
      </div>
      <dl class="ficha-cifras">
        <div><dt>Inversión</dt><dd>{dato(f['_inv_txt'])}</dd></div>
        <div><dt>Canon de entrada</dt><dd>{dato(f['_canon_corto'])}</dd></div>
        <div><dt>Royalty</dt><dd>{dato(f['_royalty_corto'])}</dd></div>
        <div><dt>Red</dt><dd>{dato(f['_red_corta'])}</dd></div>
        <div class="cifra-fuente"><dt>Datos</dt><dd><a href="#sobre-los-datos">Investigación propia</a><span>{revision_corta}</span></dd></div>
      </dl>
    </div>
    {ui.formulario_info(S, f)}
    </div>
  </div>
</section>
<div class="ficha-nav-barra"><div class="contenedor">{nav}</div></div>
<div class="contenedor ficha-cuerpo">
  <div class="ficha-main">
    {sec_resumen}
    {sec_eco}
    {sec_negocio}
    {sec_contrato}
    {frente}
    <section class="bloque" id="revisar"><h2>Antes de decidir: qué revisar</h2><ul class="razones">{revisar}</ul></section>
    <section class="bloque" id="zonas"><h2>Zonas de expansión</h2>{zonas_html}</section>
    {sec_empresa}
    <section class="bloque" id="preguntas"><h2>Preguntas frecuentes sobre {nombre}</h2><div class="faqs">{faqs_html}</div></section>
    <section class="bloque" id="sobre-los-datos"><h2>Sobre estos datos</h2>
      <p>Investigación propia de {esc(S.nombre)}{revisada}. Resumimos con nuestras palabras las condiciones de {nombre} y, si no tenemos un dato, lo marcamos como «Sin datos» en lugar de estimarlo. Son cifras orientativas: confírmalas en la información precontractual. Si detectas un error o un dato desactualizado, <a href="{S.url('/contacto/')}">escríbenos</a>.</p>
    </section>
    {lecturas}
    {caja_asesoria}
    <div class="caja-marca">
      <p class="caja-marca-t">¿Trabajas en {nombre}?</p>
      <p>Corrige o completa los datos de esta ficha, o mejora su visibilidad ante los candidatos.</p>
      <div class="caja-marca-enlaces"><a class="enlace-flecha" href="{reclamar}">Actualizar la ficha {icono('flecha')}</a></div>
    </div>
  </div>
  <aside class="ficha-lateral" id="contactar" aria-label="{etiqueta_lateral}">
    <div class="caja-lead caja-lead--fija">
      <p class="eyebrow">Invertir en {nombre}</p>
      <p class="{cifra_clase}">{cifra}</p>
      <a class="btn btn-senal btn-bloque caja-lead-info" href="#informacion">Quiero más información</a>
      {caja_lead}
    </div>
  </aside>
</div>
<section class="seccion seccion--alt"><div class="contenedor">
  {ui.seccion_cab("Franquicias relacionadas", "", ("Ver todas las de " + s["corto"].lower(), S.url(s["url"])))}
  {ui.rejilla(S, f["_relacionadas"])}
</div></section>
<div class="barra-movil" data-barra-movil><div class="barra-movil-dato">{movil_dato}</div>{movil_btn}<a class="btn btn-senal" href="#informacion">Más información</a></div>'''

    detalles = []
    if f["_inv_txt"]:
        detalles.append(frase_inversion(f["_inv_txt"]))
    if f["canon_entrada"] == 0:
        detalles.append("sin canon de entrada")
    elif f["_canon_corto"] == "Sí":
        detalles.append("con canon de entrada")
    elif f["_canon_corto"] and not (f["_canon_corto"] == "Incluido" and "canon" in (f["_inv_txt"] or "")):
        detalles.append(f"canon {minuscula(f['_canon_corto'])}")
    if f["_sin_royalty"]:
        detalles.append("sin royalty")
    elif f["_royalty_corto"]:
        detalles.append(f"royalty {minuscula(f['_royalty_corto'])}")
    sub = minuscula(f["subsector"])
    if detalles:
        desc = f"Franquicia {f['nombre']} ({sub}): {', '.join(detalles)}. Requisitos, local, contrato y zonas de expansión."
    else:
        desc = f"Franquicia {f['nombre']} ({sub}): requisitos, local, contrato y zonas de expansión, con datos de investigación propia."
    if not f["_inv_txt"]:
        titulo_seo = f"Franquicia {f['nombre']}: condiciones y requisitos"
    elif "inversion" in normalizar(f["_inv_txt"]):
        # Textos como «Sin inversión en local…»: no se antepone otra vez la palabra
        titulo_seo = f"Franquicia {f['nombre']}: {minuscula(f['_inv_txt'])}"
    else:
        titulo_seo = f"Franquicia {f['nombre']}: {frase_inversion(f['_inv_txt'])}"
        # Si no cabe, primero se quitan las aclaraciones entre paréntesis y después lo que sigue a la primera coma.
        # No se acorta si no hay cifras («Sin desembolso inicial (modalidad digital)» diría otra cosa) ni si el texto
        # avisa de un coste que no entra en la cifra: sin ese aviso, la inversión parecería menor.
        if re.search(r"\d", f["_inv_txt"]) and not re.search(r"aparte|sin contar|sin incluir|no incluye", f["_inv_txt"]):
            breve = re.sub(r"\s*\([^)]*\)", "", f["_inv_txt"])
            for corto in (breve, breve.split(", ")[0]):
                if len(titulo_seo) > 70:
                    titulo_seo = f"Franquicia {f['nombre']}: {frase_inversion(corto)}"
    # El nombre del portal solo se añade si el título sigue cabiendo en los resultados de búsqueda
    if len(titulo_seo) + len(S.nombre) + 3 <= 65:
        titulo_seo += f" | {S.nombre}"
    html = _doc(S, ruta=ruta, titulo=f"Franquicia {f['nombre']}", titulo_seo=titulo_seo, descripcion=desc,
                cuerpo=cuerpo, clase="pagina-ficha", datos_pagina={"tipo": "ficha", "franquicia": f["slug"], "sector": f["sector"]},
                jsonld=[seo.migas(S, m), seo.ficha(S, f), seo.faq(S, faqs)])
    return _pg(S, ruta, html, lastmod=f["_consultado"] or S.hoy)


# ── Asesoramiento ────────────────────────────────────────────────────────

def asesoramiento_pagina(S):
    ruta = "/asesoramiento/"
    m = [("Inicio", "/"), ("Asesoramiento", ruta)]
    a = S.asesoria
    titulo = "Asesoramiento para invertir en una franquicia"
    if not a.get("url"):
        cuerpo = ui.cabecera_pagina(S, titulo=titulo, ruta_migas=m,
                                    intro="Este servicio no está disponible ahora mismo. Mientras tanto, puedes comparar marcas con el comparador y la calculadora.")
        html = _doc(S, ruta=ruta, titulo=titulo, descripcion="Asesoramiento para invertir en una franquicia.", cuerpo=cuerpo, noindex=True)
        return _pg(S, ruta, html, indexable=False)
    consultora = _consultora(S)
    boton = ui.enlace_asesoria(S, "Solicitar asesoramiento", clase="btn btn-senal btn-grande", origen="asesoramiento",
                               ubicacion="asesoramiento_cabecera", extra_attr=" data-con-seleccion")
    extra = (f'<div class="pcab-cta">{boton}<p class="pcab-nota">Se abre la web de {consultora} en otra pestaña. '
             f'El formulario y el tratamiento de tus datos son de {consultora}.</p></div>')
    cab = ui.cabecera_pagina(S, titulo=titulo, eyebrow="Asesoramiento para inversores", ruta_migas=m, clase="pcab--asesoria", extra=extra,
                             intro=f"En {esc(S.nombre)} buscas y comparas marcas con los datos de nuestra investigación. Si además quieres que alguien "
                                   f"revise contigo una marca antes de firmar, te llevamos al servicio de asesoramiento para inversores de {consultora}.")
    reparto = f'''<section class="seccion"><div class="contenedor">
  {ui.seccion_cab("Qué hace cada uno", "Para que sepas en todo momento quién te da cada servicio.")}
  <div class="reparto">
    <div class="reparto-caja">
      <p class="reparto-quien">{esc(S.nombre)}</p>
      <h3>Buscar y comparar marcas</h3>
      <ul class="lista-check">
        <li>Fichas con los datos de cada marca y la fecha de su última revisión</li>
        <li>Comparador, asistente y calculadora gratuitos, sin registrarte</li>
        <li>No vende franquicias ni tramita solicitudes para las marcas</li>
      </ul>
    </div>
    <div class="reparto-caja reparto-caja--senal">
      <p class="reparto-quien">{consultora}</p>
      <h3>Asesoramiento para inversores</h3>
      <ul class="lista-check">
        <li>Te ayuda a definir tu perfil de inversión y a preseleccionar marcas</li>
        <li>Revisa contigo la marca, los números, la red, el contrato y tu zona</li>
        <li>Es una consultora de franquicias: el servicio y sus condiciones se explican en su web</li>
      </ul>
    </div>
  </div>
</div></section>'''
    areas = "".join(f'<li><span class="area-n" aria-hidden="true">{i}</span><h3>{t}</h3><p>{d}</p></li>'
                    for i, (t, d) in enumerate(ui.AREAS_ANALISIS, 1))
    sec_areas = f'''<section class="seccion seccion--alt"><div class="contenedor">
  {ui.seccion_cab("Qué se revisa antes de invertir", f"Las cinco áreas en las que se centra el análisis de una marca, según explica {consultora} en su web.")}
  <ol class="areas">{areas}</ol>
</div></section>'''
    pasos = [("Pulsa «Solicitar asesoramiento»", f"Se abre la web de {consultora} con un formulario breve: capital disponible, cómo quieres participar y sector. Puedes indicar las marcas que estás mirando."),
             ("Perfil y preselección", "Se parte de tu capital, de cómo quieres participar y de tu zona para preseleccionar las marcas que encajan."),
             ("Análisis y contraste", "Se revisa cada marca y se contrasta la información antes de que decidas.")]
    pasos_html = "".join(f'<li><p class="paso-t">{t}</p><p>{d}</p></li>' for t, d in pasos)
    preparar = ["Cuánto capital propio tienes y cuánto necesitarías financiar",
                "Si quieres dirigir tú el negocio o invertir con un gerente al frente",
                "La provincia o la zona donde te gustaría abrir",
                f'Las marcas que te interesan: puedes compararlas antes en el <a href="{S.url("/comparador/")}">comparador</a>']
    preparar_html = "".join(f"<li>{x}</li>" for x in preparar)
    sec_como = f'''<section class="seccion"><div class="contenedor dos-col">
  <div><h2>Cómo funciona</h2><ol class="pasos">{pasos_html}</ol></div>
  <div><h2>Qué conviene tener claro</h2><ul class="lista-check">{preparar_html}</ul>
    <div class="ley"><h3>Lo que dice la ley</h3><p>En España, la marca debe entregarte por escrito la información precontractual al menos 20 días hábiles antes de que firmes el contrato o pagues nada (Real Decreto 201/2010). Pídela siempre y revísala con calma, con o sin asesoramiento.</p></div>
  </div>
</div></section>'''
    nombre_c = a.get("nombre") or ""
    faqs = [{"p": "¿Quién presta el asesoramiento?",
             "r": f"{nombre_c}, una consultora de franquicias. No lo prestan las marcas del directorio ni {S.nombre}."},
            {"p": f"¿{S.nombre} recibe mis datos?",
             "r": f"Al pedir asesoramiento, no: el formulario está en la web de {nombre_c}, que trata tus datos según su política de "
                  "privacidad. El enlace solo indica desde qué página llegas y qué marcas mirabas, sin datos personales. "
                  f"{S.nombre} recibe solo lo que envías en sus propios formularios, como el de cada ficha."},
            {"p": "¿Necesito el asesoramiento para usar el comparador?",
             "r": f"No. Buscar, comparar y usar las herramientas de {S.nombre} es gratis y no necesita registro."},
            {"p": "¿Qué información debe darme la marca antes de firmar?",
             "r": "La información precontractual por escrito: datos de la empresa y de su experiencia, la red de establecimientos, "
                  "la descripción del negocio y los elementos esenciales del contrato, al menos 20 días hábiles antes de firmar o pagar."}]
    faqs_html = "".join(f'<details class="faq"><summary>{esc(x["p"])}</summary><p>{esc(x["r"])}</p></details>' for x in faqs)
    final = ui.bloque_asesoria(S, origen="asesoramiento", ubicacion="asesoramiento_final", areas=False, como_funciona=False,
                               titulo=f"Cuéntale a {consultora} qué buscas",
                               texto="Indica tu capital, cómo quieres participar y las marcas que te interesan. Se abre su web en otra pestaña.",
                               extra_attr=" data-con-seleccion")
    cuerpo = (cab + reparto + sec_areas + sec_como
              + f'<section class="seccion seccion--alt"><div class="contenedor faq-in"><div>{ui.seccion_cab("Preguntas frecuentes")}</div><div class="faqs">{faqs_html}</div></div></section>'
              + _seccion(final))
    desc = (f"Qué revisar antes de invertir en una franquicia y cómo pedir asesoramiento a {nombre_c}, "
            "la consultora a la que te derivamos. El enlace no lleva datos personales.")
    html = _doc(S, ruta=ruta, titulo=titulo, descripcion=desc, cuerpo=cuerpo, datos_pagina={"tipo": "asesoramiento"},
                jsonld=[seo.migas(S, m), seo.servicio_asesoria(S, ruta, titulo, desc), seo.faq(S, faqs)])
    return _pg(S, ruta, html)


# ── Actualidad ───────────────────────────────────────────────────────────

def _proxima(S) -> str:
    if not S.programadas:
        return ""
    p = S.programadas[0]
    cuando = "Mañana" if p["fecha"] == S.hoy + dt.timedelta(days=1) else f"El {DIAS[p['fecha'].weekday()]} {p['fecha'].day}"
    return (f'<div class="proxima"><p class="eyebrow">{cuando} en {esc(S.nombre)}</p><p class="proxima-t">{esc(p["titulo"])}</p>'
            f'<p>Publicamos cada mañana. Síguenos por <a href="{S.url("/rss.xml")}">RSS</a> para no perderte ninguna.</p></div>')


def actualidad_indice(S):
    ruta = "/actualidad/"
    m = [("Inicio", "/"), ("Actualidad", ruta)]
    tabs = "".join(f'<li><a class="chip" href="{S.url("/actualidad/" + k + "/")}">{v["nombre"]} <span>{n}</span></a></li>'
                   for k, v, n in ((k, v, sum(1 for p in S.publicadas if p["categoria"] == k)) for k, v in CATEGORIAS.items()) if n)
    pubs = S.publicadas
    principal = ui.tarjeta_post(S, pubs[0], grande=True, nivel=2) if pubs else ""
    resto = "".join(ui.tarjeta_post(S, p, nivel=2) for p in pubs[1:])
    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Noticias y actualidad de la franquicia", eyebrow=f"Actualizado el {fecha_larga(S.hoy)}", ruta_migas=m,
                                  intro="Una publicación nueva cada mañana: noticias del sector, guías, reportajes y rankings con datos para elegir mejor tu franquicia.",
                                  extra=f'<ul class="chips chips--enlaces chips--claro">{tabs}</ul>')}
<section class="seccion"><div class="contenedor actualidad-pagina">
  <div class="actualidad-feed">{principal}<div class="rejilla-posts">{resto}</div></div>
  <aside class="actualidad-lateral">{_proxima(S)}
    <div class="lateral-caja"><h2>¿Buscas franquicia?</h2><p>El asistente te propone marcas según tu inversión, tu provincia y tu perfil.</p><a class="btn btn-senal btn-sm" href="{S.url('/asistente/')}">Probar el asistente</a></div>
    <div class="lateral-caja"><h2>Guías prácticas</h2><p>Canon, royalty, contrato, local y financiación, explicados paso a paso.</p><a class="enlace-flecha" href="{S.url('/actualidad/guias/')}">Ver las guías {icono('flecha')}</a></div>
    <div class="lateral-caja"><h2>No te pierdas ninguna</h2><p><a href="{S.url('/rss.xml')}">{icono('rss')} Suscríbete por RSS</a></p></div></aside>
</div></section>'''
    html = _doc(S, ruta=ruta, titulo="Actualidad de la franquicia",
                descripcion="Noticias, guías, reportajes y rankings sobre franquicias en España. Una publicación nueva cada día.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html, lastmod=pubs[0]["fecha"] if pubs else S.hoy)


def categoria_pagina(S, clave):
    cat = CATEGORIAS[clave]
    ruta = f"/actualidad/{clave}/"
    m = [("Inicio", "/"), ("Actualidad", "/actualidad/"), (cat["nombre"], ruta)]
    lista = [p for p in S.publicadas if p["categoria"] == clave]
    if lista:
        contenido = f'<div class="rejilla-posts rejilla-posts--tres">{"".join(ui.tarjeta_post(S, p, nivel=2) for p in lista)}</div>'
    else:
        contenido = (f'<div class="vacio vacio--visible"><p class="vacio-t">Pronto publicaremos las primeras {cat["nombre"].lower()}</p>'
                     f'<p>Mientras tanto, lee las últimas publicaciones o, si eres franquiciador y quieres contarnos tu historia, escríbenos.</p>'
                     f'<div class="vacio-acciones"><a class="btn btn-marca btn-sm" href="{S.url("/actualidad/")}">Ver toda la actualidad</a>'
                     f'<a class="btn btn-linea btn-sm" href="{S.url("/contacto/")}">Proponer una {cat["singular"].lower()}</a></div></div>')
    otras = "".join(f'<li><a class="chip" href="{S.url("/actualidad/" + k + "/")}">{v["nombre"]}</a></li>' for k, v in CATEGORIAS.items()
                    if k != clave and any(p["categoria"] == k for p in S.publicadas))
    cuerpo = (ui.cabecera_pagina(S, titulo=cat["nombre"], eyebrow="Actualidad", intro=cat["desc"], ruta_migas=m,
                                 extra=f'<ul class="chips chips--enlaces chips--claro">{otras}</ul>')
              + f'<section class="seccion"><div class="contenedor">{contenido}</div></section>')
    # «Rankings de franquicias» ya es el título de /rankings/: la categoría de artículos lleva otro
    titulo_cat = "Artículos con rankings de franquicias" if clave == "rankings" else f"{cat['nombre']} de franquicias"
    html = _doc(S, ruta=ruta, titulo=titulo_cat, descripcion=f"{cat['desc']} {S.nombre}.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)], noindex=not lista)
    return _pg(S, ruta, html, lastmod=lista[0]["fecha"] if lista else S.hoy, indexable=bool(lista))


def post_pagina(S, p):
    cat = CATEGORIAS[p["categoria"]]
    ruta = p["url"]
    m = [("Inicio", "/"), ("Actualidad", "/actualidad/"), (cat["nombre"], f"/actualidad/{p['categoria']}/"), (p["titulo"], ruta)]
    html_cuerpo, indice = _md(S, p["cuerpo"])
    S.contenidos[p["slug"]] = html_cuerpo
    imagen = S.og.get(p["slug"], "/assets/img/og-por-defecto.png")
    share = ui.compartir(S, ruta, p["titulo"])
    toc = ""
    if len(indice) >= 3:
        toc = '<nav class="indice" aria-label="En este artículo"><p class="indice-t">En este artículo</p><ol>' + "".join(
            f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in indice) + "</ol></nav>"
    sector = S.sector[p["sector"]] if p["sector"] else None
    if sector and sector["marcas"]:
        marcas = sector["marcas"][:3]
        titulo_marcas = f"Franquicias de {sector['corto'].lower()} en el directorio"
    else:
        marcas = S.coleccion("condiciones")[:3]
        titulo_marcas = "Marcas con las condiciones a la vista"
    otros = posts_relacionados(S, p["sector"], excluir=p["slug"], n=3)
    patro = '<p class="aviso-patrocinado">Contenido patrocinado</p>' if p["patrocinado"] else ""
    if sector and sector["marcas"]:
        t_ases = f"¿Estás valorando una franquicia de {esc(sector['corto'].lower())}?"
    else:
        t_ases = "¿Estás valorando una franquicia?"
    asesoria = ui.bloque_asesoria(S, origen="articulo", sector=p["sector"] or None, areas=False, clase="asesoria--compacta",
                                  titulo=t_ases, texto=f"{_consultora(S)}, consultora de franquicias, te ayuda a analizar la marca que te interesa antes de firmar.")
    cuerpo = f'''<article class="articulo">
  <header class="articulo-cab"><div class="contenedor contenedor--texto">
    {ui.migas(S, m)}
    <p class="eyebrow"><a href="{S.url('/actualidad/' + p['categoria'] + '/')}">{cat['nombre']}</a></p>
    {patro}
    <h1 class="articulo-titulo">{esc(p['titulo'])}</h1>
    <p class="articulo-entradilla">{esc(p['resumen'])}</p>
    <div class="articulo-meta"><span>{esc(p['autor'])}</span><time datetime="{p['fecha'].isoformat()}">{fecha_larga(p['fecha'])}</time><span>{tiempo_lectura(p['cuerpo'])} min de lectura</span></div>
    {share}
  </div></header>
  <div class="contenedor contenedor--texto">
    <div class="articulo-portada">{ui.cubierta(S, p)}</div>
    {toc}
    <div class="prosa">{html_cuerpo}</div>
    <div class="articulo-pie"><p class="nota">¿Te ha resultado útil? Compártelo con quien esté pensando en emprender.</p>{share}</div>
    <aside class="articulo-cta"><div><p class="articulo-cta-t">¿Buscas franquicia?</p><p>El asistente te propone marcas según tu inversión, tu provincia y tu perfil.</p></div><a class="btn btn-senal" href="{S.url('/asistente/')}">Probar el asistente</a></aside>
  </div>
</article>
<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab(titulo_marcas)}{ui.rejilla(S, marcas)}</div></section>
{_seccion(asesoria)}
<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Sigue leyendo", "", ("Toda la actualidad", S.url("/actualidad/")))}<div class="rejilla-posts rejilla-posts--tres">{"".join(ui.tarjeta_post(S, x) for x in otros)}</div></div></section>'''
    publicado = seo.fecha_hora_madrid(p["fecha"], S.cfg.get("publicacion", {}).get("hora", "08:00")).isoformat()
    html = _doc(S, ruta=ruta, titulo=p["titulo"], descripcion=p["resumen"], cuerpo=cuerpo, imagen=imagen,
                tipo_og="article", publicado=publicado, clase="pagina-articulo",
                datos_pagina={"tipo": "articulo", "categoria": p["categoria"]},
                jsonld=[seo.migas(S, m), seo.articulo(S, p, imagen)])
    return _pg(S, ruta, html, lastmod=p["fecha"])


def rankings_pagina(S):
    ruta = "/rankings/"
    m = [("Inicio", "/"), ("Rankings", ruta)]
    F = S.franquicias

    def con(campo):
        return [f for f in F if f[campo] is not None]

    bloques = [
        ("mas-locales", "Redes con más locales", "Número de establecimientos en España. Algunas cifras incluyen Portugal o Andorra. No aparecen las marcas de las que solo conocemos el total con otros países.",
         sorted(con("establecimientos"), key=lambda f: -f["establecimientos"])[:10], ("sector", "establecimientos", "inversion"), "establecimientos"),
        ("menor-inversion", "Menor inversión inicial", "Inversión de partida de cada marca. Algunas cifras no incluyen la obra del local: revisa la ficha.",
         sorted(con("inversion"), key=lambda f: f["inversion"])[:10], ("sector", "inversion", "canon", "royalty"), "inversion"),
        ("menor-canon", "Menor canon de entrada", "Pago único por entrar en la red.",
         sorted(con("canon_entrada"), key=lambda f: (f["canon_entrada"], normalizar(f["nombre"])))[:10], ("sector", "canon", "royalty", "inversion"), None),
        ("menor-royalty", "Menor royalty sobre ventas", "Porcentaje de las ventas que cobra la marca cada mes. No incluye las cuotas fijas.",
         sorted(con("_royalty_num"), key=lambda f: (f["_royalty_num"], normalizar(f["nombre"])))[:10], ("sector", "royalty", "canon", "inversion"), None),
    ]
    nav = "".join(f'<li><a class="chip" href="#{b[0]}">{b[1]}</a></li>' for b in bloques)
    secciones = "".join(
        f'<section class="bloque-ranking" id="{i}"><h2>{t}</h2><p>{d}</p>{ui.tabla_ranking(S, lista, cols, barra=barra)}</section>'
        for i, t, d, lista, cols, barra in bloques)
    articulos = [p for p in S.publicadas if p["categoria"] == "rankings"]
    art_html = (f'<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Rankings comentados")}'
                f'<div class="rejilla-posts rejilla-posts--tres">{"".join(ui.tarjeta_post(S, p) for p in articulos)}</div></div></section>') if articulos else ""
    cuerpo = (ui.cabecera_pagina(S, titulo="Rankings de franquicias", eyebrow="Datos", ruta_migas=m,
                                 intro=f"Con los datos de nuestra investigación sobre las {miles(len(F))} marcas del directorio, revisados {_consulta(S)}. Cada lista incluye solo las marcas de las que tenemos ese dato.",
                                 extra=f'<ul class="chips chips--enlaces chips--claro">{nav}</ul>')
              + f'<section class="seccion"><div class="contenedor rankings">{secciones}'
              + '<p class="nota">Cifras orientativas que las marcas no han validado. Pide siempre la información precontractual antes de decidir.</p></div></section>'
              + art_html)
    html = _doc(S, ruta=ruta, titulo="Rankings de franquicias",
                descripcion="Rankings de franquicias en España: redes con más locales, menor inversión, menor canon y menor royalty.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


# ── Páginas de contenido ─────────────────────────────────────────────────

def guia_pagina(S):
    ruta = "/guia-del-franquiciado/"
    pag = S.paginas["guia-del-franquiciado"]
    m = [("Inicio", "/"), ("Guía del franquiciado", ruta)]
    html_cuerpo, indice = _md(S, pag["cuerpo"])
    toc = "".join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in indice)
    asesoria = ui.bloque_asesoria(S, origen="guia", areas=False, clase="asesoria--compacta",
                                  titulo="¿Prefieres no hacerlo solo?",
                                  texto=f"{_consultora(S)}, consultora de franquicias, revisa contigo la marca, los números, la red, el contrato y tu zona antes de que firmes.")
    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Guía del franquiciado", eyebrow="Guía", intro=esc(pag["meta"].get("resumen", "")), ruta_migas=m)}
<section class="seccion"><div class="contenedor guia">
  <nav class="indice indice--fijo" aria-label="Índice de la guía"><p class="indice-t">Índice</p><ol>{toc}</ol></nav>
  <div class="prosa">{html_cuerpo}
    <aside class="articulo-cta"><div><p class="articulo-cta-t">Del papel a los números</p><p>Calcula el beneficio y el plazo de recuperación de la franquicia que te interesa.</p></div><a class="btn btn-senal" href="{S.url('/calculadora-de-rentabilidad/')}">Abrir la calculadora</a></aside>
  </div>
</div></section>
{_seccion(asesoria, "seccion--alt")}'''
    html = _doc(S, ruta=ruta, titulo="Guía del franquiciado", descripcion=pag["meta"].get("resumen", ""),
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


def faq_pagina(S):
    ruta = "/preguntas-frecuentes/"
    m = [("Inicio", "/"), ("Preguntas frecuentes", ruta)]
    faqs = "".join(f'<details class="faq"><summary>{esc(x["p"])}</summary><p>{esc(x["r"])}</p></details>' for x in S.faqs)
    cuerpo = (ui.cabecera_pagina(S, titulo="Preguntas frecuentes", eyebrow="Ayuda", ruta_migas=m,
                                 intro="Respuestas claras a las dudas más habituales sobre franquicias, inversión y cómo funciona el portal.")
              + f'<section class="seccion"><div class="contenedor contenedor--texto"><div class="faqs">{faqs}</div>'
              + f'<p class="nota mt">¿No encuentras tu respuesta? <a href="{S.url("/contacto/")}">Escríbenos</a>.</p></div></section>')
    html = _doc(S, ruta=ruta, titulo="Preguntas frecuentes sobre franquicias",
                descripcion="Qué es una franquicia, cuánto cuesta, qué son el canon y el royalty, cómo financiarla y qué debe darte el franquiciador antes de firmar.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m), seo.faq(S, S.faqs)])
    return _pg(S, ruta, html)


def asistente_pagina(S):
    ruta = "/asistente/"
    m = [("Inicio", "/"), ("Herramientas", "/asistente/"), ("Asistente", ruta)]
    radios = "".join(f'<label class="opcion-seg"><input type="radio" name="perfil" value="{k}"{" checked" if k == "autoempleo" else ""}><span>{v["nombre"]}</span></label>'
                     for k, v in PERFILES.items())
    prioridades = [("equilibrio", "Que publique sus condiciones"), ("inversion", "Invertir lo menos posible"),
                   ("sin_canon", "Pagar poco por entrar"), ("consolidada", "Una marca consolidada"),
                   ("sin_local", "Empezar sin local")]
    prio = "".join(f'<option value="{k}">{t}</option>' for k, t in prioridades)
    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Asistente para elegir franquicia", eyebrow="Herramientas", ruta_migas=m,
                                  intro="Responde a cinco preguntas y verás al momento las marcas del directorio que mejor encajan, con el porcentaje de encaje y los motivos. Solo puntúan los datos que tenemos de cada marca.")}
<section class="seccion"><div class="contenedor asistente" data-asistente>
  <form class="asistente-form" data-asistente-form>
    <div class="campo"><label for="as-inv"><span class="paso-n">1</span>Inversión disponible</label><select id="as-inv" name="inversion"><option value="">Aún no lo sé</option>{ui.opciones_rangos()}</select></div>
    <div class="campo"><label for="as-prov"><span class="paso-n">2</span>Provincia</label><select id="as-prov" name="provincia"><option value="">Cualquier provincia</option>{ui.opciones_provincias(S)}</select></div>
    <fieldset class="campo"><legend><span class="paso-n">3</span>Perfil</legend><div class="segmentado segmentado--vertical">{radios}</div></fieldset>
    <div class="campo"><label for="as-sector"><span class="paso-n">4</span>Sector</label><select id="as-sector" name="sector" data-sector-select><option value="">Cualquier sector</option>{ui.opciones_sectores(S, solo_con_marcas=True)}</select></div>
    <div class="campo"><label for="as-sub">Subsector</label><select id="as-sub" name="subsector" data-subsector-select><option value="">Cualquier subsector</option></select></div>
    <div class="campo"><label for="as-prio"><span class="paso-n">5</span>¿Qué es lo más importante para ti?</label><select id="as-prio" name="prioridad">{prio}</select></div>
  </form>
  <div class="asistente-res">
    <h2 class="sr">Franquicias que encajan con tus respuestas</h2>
    <div class="asistente-resumen" data-asistente-resumen aria-live="polite"><p>Calculando tu selección…</p></div>
    <ol class="resultados" data-asistente-lista></ol>
    <div class="asistente-acciones" data-asistente-acciones hidden>
      <a class="btn btn-senal" href="{S.url('/comparador/')}" data-asistente-comparar>Comparar las 3 primeras</a>
    </div>
    <noscript><p class="nota">El asistente necesita JavaScript. Mientras tanto, puedes filtrar el <a href="{S.url('/franquicias/')}">directorio completo</a>.</p></noscript>
  </div>
</div></section>'''
    html = _doc(S, ruta=ruta, titulo="Asistente para elegir franquicia",
                descripcion="Responde a cinco preguntas y descubre qué franquicias encajan con tu inversión, tu provincia y tu perfil, con los motivos de cada recomendación.",
                cuerpo=cuerpo, datos_pagina={"tipo": "asistente"}, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


def comparador_pagina(S):
    ruta = "/comparador/"
    m = [("Inicio", "/"), ("Herramientas", "/asistente/"), ("Comparador", ruta)]
    opciones = "".join(f'<option value="{f["slug"]}">{esc(f["nombre"])}</option>' for f in sorted(S.franquicias, key=lambda x: normalizar(x["nombre"])))
    trio = _trio_portada(S)
    ejemplo = (f'<a class="btn btn-linea btn-sm" href="{S.url("/comparador/?f=" + ",".join(f["slug"] for f in trio))}">'
               f'Ver un ejemplo: {esc(_lista_humana([f["nombre"] for f in trio]))}</a>') if len(trio) >= 2 else ""
    asesoria = ui.bloque_asesoria(S, origen="comparador", areas=False, clase="asesoria--compacta",
                                  titulo="¿Dudas entre estas marcas?",
                                  texto=f"{_consultora(S)}, consultora de franquicias, te ayuda a analizar las que estás comparando antes de decidir. El enlace incluye las marcas de esta comparativa.",
                                  extra_attr=" data-comp-enlace")
    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Comparador de franquicias", eyebrow="Herramientas", ruta_migas=m,
                                  intro="Enfrenta hasta tres marcas dato a dato. Añádelas desde aquí o con el botón «Comparar» de cualquier tarjeta del directorio.")}
<section class="seccion"><div class="contenedor" data-comparador>
  <div class="comp-barra">
    <div class="campo"><label for="comp-add">Añadir una franquicia</label><select id="comp-add" data-comp-add><option value="">Elige una marca</option>{opciones}</select></div>
    <div class="comp-opciones">
      <label class="interruptor-fila"><input class="interruptor" type="checkbox" role="switch" data-comp-diferencias><span>Solo diferencias</span></label>
      <button class="btn btn-linea btn-sm" type="button" data-comp-copiar hidden>{icono('enlace')} Copiar enlace</button>
    </div>
  </div>
  <div class="comp-sugeridas" data-comp-sugeridas hidden><p class="comp-sugeridas-t">De tu selección</p><ul class="chips" data-comp-sugeridas-lista></ul></div>
  <p class="nota" data-comp-nota aria-live="polite"></p>
  <div class="vacio vacio--visible" data-comp-vacio><p class="vacio-t">Elige dos o tres marcas para compararlas</p><p>Usa el selector de arriba o pulsa «Comparar» en las tarjetas del directorio. Las marcas que elijas se guardan en este navegador.</p><div class="vacio-acciones"><a class="btn btn-marca btn-sm" href="{S.url('/franquicias/')}">Ir al directorio</a>{ejemplo}</div></div>
  <div class="tabla-scroll" data-comp-caja hidden><table class="comparativa" data-comp-tabla><caption class="sr">Comparativa de franquicias</caption></table></div>
  <p class="comp-leyenda" data-comp-leyenda hidden><span class="mejor-muestra">Más baja</span> y las demás etiquetas señalan el valor que sobresale entre las marcas con ese dato: la inversión o el canon más bajos, la red más grande. Describen el dato, no recomiendan una marca. «Sin datos» significa que no tenemos ese dato: pídelo por escrito a la marca.</p>
  <div data-comp-asesoria hidden>{asesoria}</div>
  <noscript><p class="nota">El comparador necesita JavaScript.</p></noscript>
</div></section>'''
    html = _doc(S, ruta=ruta, titulo="Comparador de franquicias",
                descripcion="Compara hasta tres franquicias dato a dato: inversión, canon, royalty, local, contrato y red.",
                cuerpo=cuerpo, datos_pagina={"tipo": "comparador"}, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


def calculadora_pagina(S):
    ruta = "/calculadora-de-rentabilidad/"
    m = [("Inicio", "/"), ("Herramientas", "/asistente/"), ("Calculadora", ruta)]
    opciones = "".join(f'<option value="{f["slug"]}">{esc(f["nombre"])}</option>' for f in sorted(S.franquicias, key=lambda x: normalizar(x["nombre"])))

    def num(ident, etiqueta, valor, sufijo, paso="100", maximo=None):
        mx = f' max="{maximo}"' if maximo else ""
        return (f'<div class="campo campo--num"><label for="c-{ident}">{etiqueta}</label><div class="con-sufijo">'
                f'<input id="c-{ident}" name="{ident}" type="number" inputmode="decimal" min="0"{mx} step="{paso}" value="{valor}"><span>{sufijo}</span></div></div>')

    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Calculadora de rentabilidad", eyebrow="Herramientas", ruta_migas=m,
                                  intro="Estima el beneficio mensual, la rentabilidad anual y el plazo de recuperación de una franquicia. Parte de los datos de una marca o de tu propio escenario.")}
<section class="seccion"><div class="contenedor calc" data-calculadora>
  <form class="calc-form" data-calc-form>
    <div class="campo"><label for="c-franquicia">Partir de una franquicia <span class="opcional">(opcional)</span></label><select id="c-franquicia" name="franquicia"><option value="">Escenario propio</option>{opciones}</select></div>
    <p class="nota calc-fuente" data-calc-nota hidden></p>
    <fieldset><legend>Inversión y ventas</legend>{num("inversion", "Inversión inicial", 60000, "€", "1000")}{num("ventas", "Ventas mensuales", 18000, "€/mes", "500")}</fieldset>
    <fieldset><legend>Costes que dependen de las ventas</legend>{num("producto", "Coste de producto", 35, "%", "1", 100)}{num("royalty_pct", "Royalty", 5, "%", "0.5", 100)}{num("publi_pct", "Canon de publicidad", 1, "%", "0.5", 100)}</fieldset>
    <fieldset><legend>Costes fijos al mes</legend>{num("personal", "Personal (incluido tu sueldo)", 5000, "€", "100")}{num("alquiler", "Alquiler", 1500, "€", "50")}{num("otros", "Suministros y otros", 1200, "€", "50")}{num("royalty_fijo", "Royalty fijo", 0, "€", "10")}{num("publi_fijo", "Publicidad fija", 0, "€", "10")}</fieldset>
    <p class="nota">Valores de ejemplo que no corresponden a ninguna marca: sustitúyelos por los de la marca y tu local.</p>
  </form>
  <div class="calc-res" aria-live="polite">
    <dl class="kpis">
      <div class="kpi kpi--principal"><dt>Beneficio mensual</dt><dd data-r="beneficio">—</dd></div>
      <div class="kpi"><dt>Recuperas la inversión en</dt><dd data-r="payback">—</dd></div>
      <div class="kpi"><dt>Rentabilidad anual</dt><dd data-r="roi">—</dd></div>
      <div class="kpi"><dt>Margen sobre ventas</dt><dd data-r="margen">—</dd></div>
    </dl>
    <figure class="grafico"><figcaption>Caja acumulada en los primeros 60 meses</figcaption><div class="grafico-svg" data-calc-grafico></div></figure>
    <div class="tabla-scroll"><table class="desglose" data-calc-desglose><caption class="sr">Desglose mensual</caption></table></div>
    <p class="nota">Estimación orientativa antes de impuestos, sin cuota de préstamo ni amortizaciones. No es una previsión de lo que ganarás: pide a la marca cuentas reales de franquiciados.</p>
  </div>
</div></section>'''
    html = _doc(S, ruta=ruta, titulo="Calculadora de rentabilidad de franquicias",
                descripcion="Calcula el beneficio mensual, la rentabilidad anual y el plazo de recuperación de una franquicia con tus propias cifras.",
                cuerpo=cuerpo, datos_pagina={"tipo": "calculadora"}, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


def anunciate_pagina(S):
    ruta = "/anunciate/"
    m = [("Inicio", "/"), ("Anuncia tu franquicia", ruta)]
    sv = S.servicios
    planes = []
    for p in sv["planes"]:
        lis = "".join(f"<li>{esc(x)}</li>" for x in p["incluye"])
        dest = " plan--destacado" if p.get("destacado") else ""
        etiqueta = '<p class="plan-etiqueta">El más elegido</p>' if p.get("destacado") else ""
        planes.append(f'''<div class="plan{dest}">{etiqueta}<h3 class="plan-nombre">{esc(p['nombre'])}</h3><p class="plan-para">{esc(p['para'])}</p>
<p class="plan-precio"><strong>{esc(p['precio'])}</strong> <span>{esc(p['periodo'])}</span></p><p class="plan-nota">{esc(p['nota'])}</p>
<ul class="lista-check">{lis}</ul><a class="btn {'btn-senal' if p.get('destacado') else 'btn-linea'} btn-bloque" href="#contacto-marcas" data-plan="{p['id']}">Quiero el plan {esc(p['nombre'])}</a></div>''')

    def celda(v):
        if v is True:
            return f'<td class="si">{icono("check")}<span class="sr">Incluido</span></td>'
        if v is False:
            return '<td class="no"><span aria-hidden="true">—</span><span class="sr">No incluido</span></td>'
        return f"<td>{esc(v)}</td>"

    filas = "".join(f'<tr><th scope="row">{esc(f[0])}</th>{"".join(celda(v) for v in f[1:])}</tr>' for f in sv["comparativa"])
    cab = "".join(f'<th scope="col">{esc(p["nombre"])}</th>' for p in sv["planes"])
    extras = "".join(f'<div class="extra"><h3>{esc(x["nombre"])}</h3><p>{esc(x["texto"])}</p></div>' for x in sv["extras"])
    # Solo se ofrece lo que el portal hace: las peticiones de información de las fichas las atiende el portal, no la marca
    valor = [
        ("usuario", "Inversores que comparan", "Quien llega a tu ficha está comparando marcas y condiciones: ve tus datos junto a los de tu sector."),
        ("columnas", "Fichas que generan confianza", "Datos homogéneos y comparables: quien te contacta ya sabe lo que cuesta tu franquicia."),
        ("documento", "Contenido cada día", "Publicamos a diario guías, rankings y análisis que atraen a quien está decidiendo dónde invertir."),
        ("subida", "Resultados medibles", "Informe mensual con las visitas a tu ficha, de dónde llegan y los clics a tu web oficial."),
    ]
    valor_html = "".join(f'<div class="valor">{icono(i, "ico valor-ico")}<h3>{t}</h3><p>{d}</p></div>' for i, t, d in valor)
    pasos = [("Nos cuentas tu proyecto", "Zonas de expansión, perfil de franquiciado y objetivos de aperturas."),
             ("Preparamos tu ficha", "Con los datos económicos que publiques y, si lo deseas, entrevista y artículo de marca."),
             ("Ganas visibilidad", "Tu marca aparece en su sector, en las provincias donde buscas franquiciados, en el comparador y en el buscador."),
             ("Medimos y ajustamos", "Cada mes te enviamos las visitas a tu ficha y revisamos contigo cómo mejorarla.")]
    pasos_html = "".join(f'<li><p class="paso-t">{t}</p><p>{d}</p></li>' for t, d in pasos)
    opciones_plan = "".join(f'<option value="{p["id"]}">{esc(p["nombre"])}</option>' for p in sv["planes"])
    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Da visibilidad a tu franquicia", eyebrow="Para franquiciadores", ruta_migas=m, clase="pcab--marca",
                                  intro="Llega a personas que están decidiendo dónde invertir: tu ficha con datos comparables, en tu sector, en el comparador y en el buscador.",
                                  extra=f'<div class="pcab-cta"><a class="btn btn-senal" href="#planes">Ver planes</a><a class="btn btn-linea" href="{S.url("/registra-tu-franquicia/")}">Registrar mi marca</a></div>')}
<section class="seccion"><div class="contenedor"><h2 class="sr">Qué te ofrece {esc(S.nombre)}</h2><div class="valores">{valor_html}</div></div></section>
<section class="seccion seccion--alt" id="planes"><div class="contenedor">
  {ui.seccion_cab("Elige el impulso que necesita tu expansión", "Cuéntanos tus objetivos y te enviaremos una propuesta con el precio de cada plan.")}
  <div class="planes">{"".join(planes)}</div>
  <h3 class="mt">Compara los planes</h3>
  <div class="tabla-scroll"><table class="tabla-planes"><thead><tr><th scope="col">Incluye</th>{cab}</tr></thead><tbody>{filas}</tbody></table></div>
</div></section>
<section class="seccion"><div class="contenedor">{ui.seccion_cab("Servicios adicionales", "Para reforzar campañas concretas o lanzamientos.")}<div class="extras">{extras}</div></div></section>
<section class="seccion seccion--alt"><div class="contenedor dos-col">
  <div><h2>Cómo funciona</h2><ol class="pasos">{pasos_html}</ol></div>
  <div class="caja-lead" id="contacto-marcas"><p class="eyebrow">Respuesta en 24 horas laborables</p><h2 class="caja-lead-titulo">Cuéntanos tu proyecto</h2>
  <form class="form" data-form="anunciante" {ui.destino_form(S, "Quiero anunciar mi franquicia")} novalidate>
    <input type="hidden" name="tipo" value="anunciante">
    <div class="campos">
      <div class="campo"><label for="an-marca">Marca</label><input id="an-marca" name="marca" required></div>
      <div class="campo"><label for="an-nombre">Tu nombre</label><input id="an-nombre" name="nombre" autocomplete="name" required></div>
      <div class="campo"><label for="an-email">Email</label><input id="an-email" name="email" type="email" autocomplete="email" pattern="[^@]+@[^@]+[.][^@.]+" required></div>
      <div class="campo"><label for="an-tel">Teléfono</label><input id="an-tel" name="telefono" type="tel" autocomplete="tel"></div>
      <div class="campo campo--ancho"><label for="an-plan">Plan que te interesa</label><select id="an-plan" name="plan" data-plan-select><option value="">Aún no lo sé</option>{opciones_plan}</select></div>
      <div class="campo campo--ancho"><label for="an-msg">Mensaje <span class="opcional">(opcional)</span></label><textarea id="an-msg" name="mensaje" rows="3" maxlength="800"></textarea></div>
    </div>
    {ui.check_privacidad(S, "an")}
    <button class="btn btn-senal btn-bloque" type="submit">Enviar</button>
    <p class="form-estado" role="status" aria-live="polite"></p>
  </form></div>
</div></section>'''
    html = _doc(S, ruta=ruta, titulo="Anuncia tu franquicia",
                descripcion="Planes para franquiciadores: ficha con datos comparables, posición destacada en tu sector, artículos de marca e informe mensual de visitas.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


def registra_pagina(S):
    ruta = "/registra-tu-franquicia/"
    m = [("Inicio", "/"), ("Registra tu franquicia", ruta)]
    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Registra tu franquicia", eyebrow="Para franquiciadores", ruta_migas=m,
                                  intro="Déjanos los datos básicos de tu marca y te escribiremos para completar la ficha. El alta básica es gratuita.")}
<section class="seccion"><div class="contenedor dos-col dos-col--lead">
  <div><h2>Qué necesitamos</h2><ul class="lista-check"><li>Inversión total, canon de entrada, royalty y canon de publicidad</li><li>Número de locales propios y franquiciados</li><li>Zonas en las que buscas franquiciados</li><li>Perfil de franquiciado ideal</li></ul>
  <p class="nota">Si tu marca ya está en el directorio, revisaremos contigo los datos de su ficha.</p></div>
  <div class="caja-lead"><form class="form" data-form="registro" {ui.destino_form(S, "Ficha de mi franquicia")} novalidate>
    <input type="hidden" name="tipo" value="registro">
    <div class="campos">
      <div class="campo"><label for="rg-marca">Nombre de la marca</label><input id="rg-marca" name="marca" required></div>
      <div class="campo"><label for="rg-web">Web <span class="opcional">(opcional)</span></label><input id="rg-web" name="web" type="url" placeholder="https://"></div>
      <div class="campo campo--ancho"><label for="rg-sector">Sector</label><select id="rg-sector" name="sector" required><option value="">Elige sector</option>{ui.opciones_sectores(S)}</select></div>
      <div class="campo"><label for="rg-inv">Inversión total (€)</label><input id="rg-inv" name="inversion" type="number" min="0" step="500" inputmode="numeric"></div>
      <div class="campo"><label for="rg-loc">Establecimientos</label><input id="rg-loc" name="establecimientos" type="number" min="0" inputmode="numeric"></div>
      <div class="campo"><label for="rg-nombre">Persona de contacto</label><input id="rg-nombre" name="nombre" autocomplete="name" required></div>
      <div class="campo"><label for="rg-cargo">Cargo</label><input id="rg-cargo" name="cargo" autocomplete="organization-title"></div>
      <div class="campo"><label for="rg-email">Email</label><input id="rg-email" name="email" type="email" autocomplete="email" pattern="[^@]+@[^@]+[.][^@.]+" required></div>
      <div class="campo"><label for="rg-tel">Teléfono</label><input id="rg-tel" name="telefono" type="tel" autocomplete="tel" required></div>
    </div>
    {ui.check_privacidad(S, "rg")}
    <button class="btn btn-senal btn-bloque" type="submit">Registrar mi franquicia</button>
    <p class="form-estado" role="status" aria-live="polite"></p>
  </form></div>
</div></section>'''
    html = _doc(S, ruta=ruta, titulo="Registra tu franquicia",
                descripcion="Da de alta tu franquicia en el directorio: te llamamos para completar la ficha con todos los datos.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


def contacto_pagina(S):
    ruta = "/contacto/"
    m = [("Inicio", "/"), ("Contacto", ruta)]
    c = S.cfg["contacto"]
    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Contacto", eyebrow="Hablemos", ruta_migas=m, intro=esc(c["horario"]) + ".")}
<section class="seccion"><div class="contenedor dos-col dos-col--lead">
  <div class="contactos contactos--columna">
    <div class="contacto-caja"><p class="contacto-t">Si buscas franquicia</p>{ui.linea_contacto('correo', c['email'])}{ui.linea_contacto('telefono', c.get('telefono'))}<p class="nota">Si quieres asesoramiento para invertir, mira <a href="{S.url('/asesoramiento/')}">cómo funciona</a>.</p></div>
    <div class="contacto-caja"><p class="contacto-t">Si eres franquiciador</p>{ui.linea_contacto('correo', c['email_marcas'])}</div>
    <div class="contacto-caja"><p class="contacto-t">Prensa</p>{ui.linea_contacto('correo', c['email_prensa'])}{ui.linea_contacto('pin', c.get('direccion'))}</div>
  </div>
  <div class="caja-lead"><h2 class="caja-lead-titulo">Escríbenos</h2><form class="form" data-form="contacto" {ui.destino_form(S, "Consulta desde la web")} novalidate>
    <input type="hidden" name="tipo" value="contacto">
    <div class="campos">
      <div class="campo"><label for="ct-nombre">Nombre</label><input id="ct-nombre" name="nombre" autocomplete="name" required></div>
      <div class="campo"><label for="ct-email">Email</label><input id="ct-email" name="email" type="email" autocomplete="email" pattern="[^@]+@[^@]+[.][^@.]+" required></div>
      <div class="campo campo--ancho"><label for="ct-asunto">Asunto</label><select id="ct-asunto" name="asunto"><option>Busco franquicia</option><option>Soy franquiciador</option><option>Prensa</option><option>Corrección de datos</option><option>Otro</option></select></div>
      <div class="campo campo--ancho"><label for="ct-msg">Mensaje</label><textarea id="ct-msg" name="mensaje" rows="5" maxlength="1500" required></textarea></div>
    </div>
    {ui.check_privacidad(S, "ct")}
    <button class="btn btn-senal btn-bloque" type="submit">Enviar mensaje</button>
    <p class="form-estado" role="status" aria-live="polite"></p>
  </form></div>
</div></section>'''
    html = _doc(S, ruta=ruta, titulo="Contacto", descripcion=f"Contacta con {S.nombre}: candidatos, franquiciadores y prensa.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


def _rellenar_legales(S, texto: str) -> str:
    """Pone en las páginas legales los datos del titular guardados en config.json."""
    t = S.cfg.get("titular", {})
    valores = {"%TITULAR%": ("titular.nombre", t.get("nombre", "")), "%NIF%": ("titular.nif", t.get("nif", "")),
               "%DOMICILIO%": ("titular.domicilio", t.get("domicilio", "")),
               "%EMAIL%": ("contacto.email", S.cfg.get("contacto", {}).get("email", "")),
               "%WEB%": ("url", S.dominio.split("//", 1)[-1])}
    if not valores["%EMAIL%"][1] and not S.demo:
        raise ValueError("Para quitar el modo de prueba falta el email de contacto en config.json (contacto.email).")
    faltan = [campo for marca, (campo, valor) in valores.items() if marca in texto and not valor]
    if faltan and not S.demo:
        # El titular decidió no publicarlos: se omiten esas líneas y se deja constancia en la compilación
        aviso = "Faltan en el aviso legal y la privacidad (la LSSI y el RGPD los exigen): " + ", ".join(faltan)
        if aviso not in S.avisos:
            S.avisos.append(aviso)
        texto = "\n".join(l for l in texto.split("\n")
                          if not any(m in l and not v for m, (_, v) in valores.items()))
    for marca, (_, valor) in valores.items():
        texto = texto.replace(marca, valor or "[pendiente]")
    analitica = ("Medir de forma agregada, con Google Analytics 4 (cookies _ga y _ga_*, hasta 2 años), qué páginas "
                 "y fichas se visitan, qué botones se pulsan y cómo se usan el buscador, los filtros y el comparador. "
                 "Solo si las aceptas"
                 if S.cfg.get("analitica", {}).get("ga4_id") else
                 "Ahora no usamos cookies analíticas. Si las activamos, te pediremos permiso antes")
    form, email = S.cfg.get("formularios", {}), valores["%EMAIL%"][1]
    if form.get("endpoint"):
        envio = (f"Al pulsar el botón de envío de un formulario, lo que has escrito nos llega por correo electrónico a {email}. "
                 f"Del envío se encarga {form.get('proveedor') or 'nuestro proveedor de correo'}. La web no guarda ninguna copia.")
        medios = ("En el envío de los mensajes interviene Google, que puede tratar datos en Estados Unidos con las garantías "
                  "del Marco de Privacidad de Datos UE-EE. UU."
                  if "google" in form.get("proveedor", "").lower() else "En el envío interviene nuestro proveedor de correo.")
    else:
        envio = ("Esta web no guarda en ningún servidor lo que escribes en sus formularios. Al pulsar el botón de envío se abre tu "
                 f"programa de correo con el mensaje preparado, y eres tú quien decide enviarlo a {email}.")
        medios = "En el envío de los mensajes intervienen tu proveedor de correo y el nuestro."
    return texto.replace("%ANALITICA%", analitica).replace("%ENVIO%", envio).replace("%MEDIOS_ENVIO%", medios)


def pagina_md(S, clave, ruta, *, indexable=True, lateral=""):
    pag = S.paginas[clave]
    titulo = pag["meta"].get("titulo", clave)
    m = [("Inicio", "/"), (titulo, ruta)]
    html_cuerpo, _ = _md(S, _rellenar_legales(S, pag["cuerpo"]))
    cuerpo = (ui.cabecera_pagina(S, titulo=esc(titulo), intro=esc(pag["meta"].get("resumen", "")), ruta_migas=m)
              + f'<section class="seccion"><div class="contenedor contenedor--texto"><div class="prosa">{html_cuerpo}</div>{lateral}</div></section>')
    html = _doc(S, ruta=ruta, titulo=titulo, descripcion=pag["meta"].get("resumen", ""), cuerpo=cuerpo,
                jsonld=[seo.migas(S, m)], noindex=not indexable)
    return _pg(S, ruta, html, indexable=indexable)


def buscar_pagina(S):
    ruta = "/buscar/"
    m = [("Inicio", "/"), ("Buscar", ruta)]
    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Buscar", ruta_migas=m, intro="Marcas, sectores, provincias y publicaciones.")}
<section class="seccion"><div class="contenedor contenedor--texto" data-buscar>
  <form class="buscar-form" role="search" data-buscar-form><label class="sr" for="bq">Buscar</label><input id="bq" name="q" type="search" placeholder="Por ejemplo: lavandería, Valencia o royalty" autocomplete="off"><button class="btn btn-marca" type="submit">Buscar</button></form>
  <div data-buscar-res aria-live="polite"></div>
  <noscript><p class="nota">El buscador necesita JavaScript. Prueba el <a href="{S.url('/franquicias/')}">directorio</a>.</p></noscript>
</div></section>'''
    html = _doc(S, ruta=ruta, titulo="Buscar", descripcion=f"Buscador de {S.nombre}.", cuerpo=cuerpo, noindex=True,
                datos_pagina={"tipo": "buscar"})
    return _pg(S, ruta, html, indexable=False)


def pagina_404(S):
    cuerpo = f'''<section class="pcab pcab--404"><div class="contenedor pcab-in"><p class="eyebrow">Error 404</p><h1 class="pcab-titulo">Esta página no existe o ha cambiado de dirección</h1>
<p class="pcab-intro">Puede que la franquicia ya no esté en el directorio o que el enlace tenga un error.</p>
<form class="buscar-form" action="{S.url('/buscar/')}" method="get" role="search"><label class="sr" for="q404">Buscar</label><input id="q404" name="q" type="search" placeholder="Busca una marca o un tema"><button class="btn btn-senal" type="submit">Buscar</button></form>
<ul class="chips chips--enlaces chips--claro"><li><a class="chip" href="{S.url('/franquicias/')}">Directorio</a></li><li><a class="chip" href="{S.url('/sectores/')}">Sectores</a></li><li><a class="chip" href="{S.url('/comparador/')}">Comparador</a></li><li><a class="chip" href="{S.url('/actualidad/')}">Actualidad</a></li></ul></div></section>'''
    html = _doc(S, ruta="/404.html", titulo="Página no encontrada", descripcion="La página que buscas no existe.", cuerpo=cuerpo, noindex=True)
    return _pg(S, "/404.html", html, indexable=False)


# ── Datos para el navegador ──────────────────────────────────────────────

def json_franquicias(S) -> str:
    datos = []
    for f in sorted(S.franquicias, key=lambda x: normalizar(x["nombre"])):
        np_m = np_f = "Sin datos"
        inv_txt = f["_inv_txt"] or np_f
        if f["inversion"] is not None and miles(f["inversion"]) not in inv_txt:
            # Precio por m²: se muestra también la cifra con la superficie mínima, que es la que se compara
            inv_txt += f" (desde {euros(f['inversion'])} con la superficie mínima)"
        datos.append({
            "slug": f["slug"], "nombre": f["nombre"], "url": S.url(f["_url"]), "sector": f["sector"],
            "sectorNombre": f["_sector"]["nombre"], "sectorCorto": f["_sector"]["corto"], "subsector": f["subsector"],
            "sub": f["_sub_slug"], "color": f["color"], "iniciales": f["_iniciales"], "picto": f["_picto"], "tono": f["_tono"],
            "logo": f["_logo"]["url"] if f["_logo"] else "", "logoW": f["_logo"]["ancho"] if f["_logo"] else 0,
            "logoH": f["_logo"]["alto"] if f["_logo"] else 0, "logoFondo": (f["_logo"] or {}).get("fondo") or "",
            "inversion": f["inversion"], "inversionTxt": inv_txt,
            "canon": f["canon_entrada"], "canonTxt": f["_canon_txt"] or np_m,
            "royaltyTxt": f["royalty"] or np_m, "royaltyNum": f["_royalty_num"], "royaltyPct": f.get("royalty_pct"),
            "royaltyFijo": f.get("royalty_fijo"), "sinRoyalty": f["_sin_royalty"],
            "publicidadTxt": f["publicidad"] or np_m, "publiPct": f.get("publicidad_pct"), "publiFijo": f.get("publicidad_fijo"),
            "sinPublicidad": f["_sin_publicidad"], "duracionTxt": f["duracion"] or np_f,
            "superficie": f["superficie"], "superficieTxt": f["superficie"] or np_f, "poblacionTxt": f["poblacion"] or np_f,
            "localTxt": f["_local_txt"] or np_m,
            "locales": f["establecimientos"], "redTxt": f.get("red_txt") or f["_red_corta"] or np_m,
            "fundacion": f["fundacion"], "pais": f["pais"], "perfiles": f["perfiles"], "zonas": f["zonas"],
            "sinLocal": f["_sin_local"], "completo": f["_completo"],
            "consultado": fecha_larga(f["_consultado"]) if f["_consultado"] else "",
            "alta": f["_alta"].isoformat() if f["_alta"] else "",
            # Para pintar su tarjeta y filtrar los listados (app.js: htmlTarjeta y datosFiltro)
            "lema": f["lema"], "canonCorto": f["_canon_corto"] or "", "royaltyCorto": f["_royalty_corto"] or "",
            "inter": f["_internacional"], "revisado": fecha_corta(f["_consultado"]) if f["_consultado"] else "",
            "orden": f["_orden"], "claves": f["_claves"],
        })
    return json.dumps(datos, ensure_ascii=False, separators=(",", ":"))


def json_buscador(S) -> str:
    items = []
    for f in S.franquicias:
        inversion = frase_inversion(f["_inv_txt"]) if f["_inv_txt"] else "sin datos de inversión"
        items.append({"t": "Franquicia", "n": f["nombre"], "u": S.url(f["_url"]),
                      "d": f"{f['subsector']} · {inversion}",
                      "k": f"{f['_sector']['nombre']} {f['lema']} {SINONIMOS.get(f['sector'], '')} {sinonimos_sub(f['subsector'])}"})
    for s in S.sectores:
        items.append({"t": "Sector", "n": titulo_sector(s), "u": S.url(s["url"]),
                      "d": f"{len(s['marcas'])} marcas" if s["marcas"] else "Sin marcas todavía",
                      "k": " ".join(s["subsectores"]) + " " + SINONIMOS.get(s["id"], "") + " "
                           + " ".join(sinonimos_sub(x) for x in s["subsectores"])})
    for p in S.provincias:
        items.append({"t": "Provincia", "n": f"Franquicias en {p['nombre']}", "u": S.url(f"/franquicias-en/{p['id']}/"),
                      "d": p["comunidad"], "k": p["comunidad"]})
    for p in S.publicadas:
        items.append({"t": "Publicación", "n": p["titulo"], "u": S.url(p["url"]),
                      "d": f"{CATEGORIAS[p['categoria']]['singular']} · {fecha_corta(p['fecha'])}", "k": p["resumen"]})
    for t, r, k in (("Guía del franquiciado", "/guia-del-franquiciado/", "como elegir financiar abrir"),
                    ("Preguntas frecuentes", "/preguntas-frecuentes/", "dudas canon royalty"),
                    ("Calculadora de rentabilidad", "/calculadora-de-rentabilidad/", "beneficio rentabilidad recuperar inversion"),
                    ("Comparador", "/comparador/", "comparar marcas"), ("Asistente", "/asistente/", "recomendar elegir"),
                    ("Sectores", "/sectores/", "sectores actividades"),
                    ("Asesoramiento para invertir", "/asesoramiento/", "asesor consultor ayuda analizar"),
                    ("Anuncia tu franquicia", "/anunciate/", "franquiciadores planes"), ("Rankings", "/rankings/", "listas")):
        items.append({"t": "Página", "n": t, "u": S.url(r), "d": "", "k": k})
    return json.dumps(items, ensure_ascii=False, separators=(",", ":"))


# ── Todas las páginas ────────────────────────────────────────────────────

def todas(S) -> list:
    S.contenidos = {}
    paginas = [inicio(S), directorio(S), sectores_pagina(S)]
    paginas += [sector_pagina(S, s) for s in S.sectores]
    paginas += [ficha_pagina(S, f) for f in S.franquicias]
    paginas += [coleccion_pagina(S, c) for c in COLECCIONES]
    paginas += [inversion_pagina(S, r) for r in RANGOS]
    paginas += [provincias_indice(S)] + [provincia_pagina(S, p) for p in S.provincias]
    paginas += [post_pagina(S, p) for p in S.publicadas]
    paginas += [actualidad_indice(S)] + [categoria_pagina(S, k) for k in CATEGORIAS]
    paginas += [rankings_pagina(S), guia_pagina(S), faq_pagina(S), asistente_pagina(S), comparador_pagina(S),
                calculadora_pagina(S), asesoramiento_pagina(S), anunciate_pagina(S), registra_pagina(S), contacto_pagina(S),
                buscar_pagina(S), pagina_404(S)]
    paginas += [pagina_md(S, "quienes-somos", "/quienes-somos/"),
                pagina_md(S, "aviso-legal", "/aviso-legal/", indexable=False),
                pagina_md(S, "politica-de-privacidad", "/politica-de-privacidad/", indexable=False),
                pagina_md(S, "politica-de-cookies", "/politica-de-cookies/", indexable=False)]
    return paginas
