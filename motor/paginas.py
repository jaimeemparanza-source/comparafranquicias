"""Plantillas de página. Cada función devuelve un dict con ruta, html, fecha y si se indexa."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from urllib.parse import quote

from . import diario, pictos, seo, ui
from .base import DIAS, MESES, MESES_CORTOS, esc, euros, fecha_corta, fecha_larga, frase_inversion, miles, minuscula, normalizar, porcentaje, tiempo_lectura
from .diario import DIARIO
from .md import markdown
from .sitio import CATEGORIAS, COLECCIONES, PASOS_UNIRSE, PERFILES, RANGOS, SINONIMOS, mediana, sinonimos_sub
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
    if params.get("filtro") in ("sin-canon", "sin-local"):
        return f"/franquicias-{params['filtro']}/"
    if params.get("filtro"):
        return f"/franquicias/?{params['filtro']}=1"
    if params.get("sector") and params.get("subsector"):
        tipo = S.tipo_de.get((params["sector"], params["subsector"]))
        return tipo["url"] if tipo else S.sector[params["sector"]]["url"] + f"?subsector={params['subsector']}"
    if params.get("sector"):
        return S.sector[params["sector"]]["url"]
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
            f'<figcaption>{resumen}Datos revisados {_consulta(S)}. '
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


def listado(S, lista, *, pref="ls", sector_fijo=None, subsectores=None, regla="", indice="", letras=False) -> str:
    """Listado con filtros. regla dice a app.js qué marcas son («todas», «sector:id» o «provincia:id»); si no se
    da, la página lleva la lista de sus slugs. indice es el título del índice alfabético de los listados largos.
    subsectores, en las páginas de tipo de negocio: los (slug, nombre) entre los que se puede filtrar."""
    if subsectores is not None:
        campo_sector = ""
        subs = "".join(f'<option value="{x}">{esc(n)}</option>' for x, n in subsectores)
        attr_sub = "data-subsector-fijo"
    elif sector_fijo:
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
    campo_sub = (f'<div class="filtro"><label for="{pref}-sub">Subsector</label><select id="{pref}-sub" name="subsector" {attr_sub}>'
                 f'<option value="">Todos</option>{subs}</select></div>')
    if subsectores is not None and len(subsectores) < 2:
        campo_sub = ""  # con una sola actividad no hay nada que elegir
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
      {campo_sub}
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


def posts_relacionados(S, sector=None, excluir=None, n=3, marcas=(), categoria=None) -> list:
    """Lecturas para acompañar una página: primero las de la misma marca, luego las de su sector y las de su sección.
    Lo no confirmado se queda en su sección: no acompaña a fichas, sectores ni otros artículos."""
    lista = [p for p in S.publicadas if p["slug"] != excluir and p["estado"] != "sin-confirmar"]

    def cercania(p):
        return (not any(f in p["marcas"] for f in marcas), not (sector and p["sector"] == sector),
                not (categoria in DIARIO and p["categoria"] == categoria))
    return sorted(lista, key=cercania)[:n]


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
  <div class="hero-comp-pie"><span>{icono('documento')} Cifras orientativas</span><a class="enlace-flecha" href="{url}">Abrir en el comparador {icono('flecha')}</a></div>
</figure>'''


def inicio(S):
    F = S.franquicias
    n_sect = len(S.sectores_activos)
    con_inv = sum(1 for f in F if f["inversion"] is not None)
    atajos = [("Hasta 60.000 €", "/franquicias-baratas/"), ("Sin canon de entrada", "/franquicias-sin-canon/"),
              ("Sin local", "/franquicias-sin-local/"), ("Condiciones a la vista", "/franquicias-con-condiciones-publicadas/"),
              ("Nuevas incorporaciones", "/franquicias/?orden=recientes")]
    atajos_html = "".join(f'<li><a class="chip chip--hero" href="{S.url(r)}">{t}</a></li>' for t, r in atajos)
    hero = f'''<section class="hero">
  <div class="contenedor hero-in">
    <div class="hero-texto">
      <p class="hero-eyebrow">Directorio y comparador de franquicias en España</p>
      <h1 class="hero-titulo">Compara franquicias antes de invertir</h1>
      <p class="hero-sub">{miles(len(F))} franquicias con la inversión, el canon y el royalty cuando los conocemos. Busca, filtra y compara gratis, sin registrarte.</p>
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
    <p class="franja-nota">{icono('escudo')}<span>Si no tenemos un dato, lo verás como «Sin datos»: nunca lo estimamos. Las cifras son orientativas: confírmalas con la marca antes de decidir.</span></p>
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
    <div class="por-tipo"><h3>O por tipo de negocio</h3>{chips_tipos(S, S.tipos_por_marcas[:16])}<a class="enlace-flecha" href="{S.url('/sectores/#tipos-de-negocio')}">Los {len(S.tipos)} tipos de negocio {icono('flecha')}</a></div>
  </div>
</section>'''

    nuevas = S.nuevas[:6]
    notas = {f["slug"]: f"Añadida al directorio el {fecha_corta(f['_alta'])}" for f in nuevas if f["_alta"]}
    sec_nuevas = f'''<section class="seccion seccion--alt">
  <div class="contenedor">
    {ui.seccion_cab("Nuevas incorporaciones", "Las últimas marcas que hemos añadido al directorio.", ("Ver por fecha de alta", S.url("/franquicias/?orden=recientes")))}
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
      <p class="eyebrow">Qué hay en las fichas</p>
      <h2>Los mismos datos para cada marca</h2>
      <p>Cada ficha muestra los mismos campos, para que puedas comparar, y la fecha de su última revisión. Si no tenemos un dato, lo marcamos como «Sin datos» en lugar de estimarlo. Al lado, de cuántas marcas del directorio tenemos cada dato.</p>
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

    recientes = [p for p in S.publicadas if p["estado"] != "sin-confirmar"][:4]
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
    {ui.seccion_cab("Actualidad Franquicias", "El diario del sector: marcas, aperturas, inversión y oportunidades en España, cada mañana.", ("Leer el diario", S.url("/actualidad/")))}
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
                                 intro=f"{miles(len(S.franquicias))} marcas con la inversión, el canon, el royalty y los requisitos cuando los conocemos. Busca por marca o actividad, filtra por sector, inversión o condiciones y pulsa «Comparar» en las que te interesen.")
              + f'<section class="seccion seccion--listado"><div class="contenedor">{listado(S, S.franquicias, pref="dir", regla="todas", indice="Todas las marcas, de la A a la Z", letras=True)}</div></section>'
              + f'<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Explora por sector", "", ("Todos los sectores", S.url("/sectores/")))}<div class="rejilla-sectores">{tiles}</div></div></section>')
    html = _doc(S, ruta=ruta, titulo="Directorio de franquicias en España",
                descripcion=f"Directorio de {miles(len(S.franquicias))} franquicias en España: la inversión, el canon, el royalty y los requisitos que conocemos de cada marca. Busca, filtra y compara gratis.",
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
        # Las actividades con página propia llevan a ella; las demás filtran la lista
        chips, puestos = [], set()
        for x in s["subs"]:
            if x["slug"] not in conteo:
                continue
            tipo = S.tipo_de.get((s["id"], x["slug"]))
            if not tipo:
                chips.append(f'<li><button class="chip" type="button" data-chip-sub="{x["slug"]}" aria-pressed="false">{esc(x["nombre"])} <span>{conteo[x["slug"]]}</span></button></li>')
            elif tipo["id"] not in puestos:
                puestos.add(tipo["id"])
                chips.append(chip_tipo(S, tipo))
        chips_html = f'<ul class="chips chips--filtro" aria-label="Tipos de negocio">{"".join(chips)}</ul>' if len(conteo) > 1 else ""
        bloque = chips_html + listado(S, marcas, pref="sec-l", sector_fijo=s, regla=f"sector:{s['id']}",
                                      indice=f"Todas las marcas de {esc(s['corto'].lower())}, por orden alfabético")
    else:
        bloque = (f'<div class="vacio vacio--visible"><p class="vacio-t">Aún no hay marcas de {esc(s["corto"].lower())} en el directorio</p>'
                  '<p>Las añadiremos cuando conozcamos sus condiciones. Mientras tanto, mira los sectores que ya tienen marcas. Si eres franquiciador de este sector, puedes registrar tu marca.</p>'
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
        vacios_html = _seccion(ui.seccion_cab("Sectores sin marcas todavía", "Los incorporaremos en cuanto tengamos marcas del sector.")
                               + f'<ul class="chips">{lis}</ul>', "seccion--alt")
    grupos = []
    for s in activos:
        del_sector = [t for t in S.tipos_por_marcas if t["sector"] == s["id"]]
        if del_sector:
            lis = "".join(f'<li><a href="{S.url(t["url"])}">{esc(t["corto"])}</a><span>{len(t["marcas"])}</span></li>' for t in del_sector)
            grupos.append(f'<div class="comunidad"><h3>{esc(s["nombre"])}</h3><ul>{lis}</ul></div>')
    tipos_html = (f'<section class="seccion seccion--alt" id="tipos-de-negocio"><div class="contenedor">'
                  + ui.seccion_cab("Tipos de negocio", f"{len(S.tipos)} actividades con página propia: sus marcas, cuánto cuesta abrir y qué mirar antes de elegir.")
                  + f'<div class="comunidades comunidades--tipos">{"".join(grupos)}</div></div></section>')
    desc = (f"Franquicias por sectores en España: {len(activos)} sectores con marcas en el directorio, cuántas franquicias tiene cada uno "
            "y su inversión mínima.")
    cuerpo = (ui.cabecera_pagina(S, titulo="Sectores de franquicia", eyebrow="Sectores", ruta_migas=m,
                                 intro=f"{len(activos)} sectores con marcas en el directorio. En cada uno verás sus franquicias, su inversión y las claves para elegir.")
              + f'<section class="seccion"><div class="contenedor"><ul class="sectores-lista">{"".join(tarjetas)}</ul></div></section>'
              + tipos_html + vacios_html)
    html = _doc(S, ruta=ruta, titulo="Sectores de franquicia", titulo_seo=f"Franquicias por sectores | {S.nombre}",
                descripcion=desc, cuerpo=cuerpo, datos_pagina={"tipo": "sectores"},
                jsonld=[seo.migas(S, m), seo.coleccion(S, "Sectores de franquicia", ruta, desc,
                                                       [(titulo_sector(s), s["url"]) for s in activos])])
    return _pg(S, ruta, html)


# ── Tipos de negocio ─────────────────────────────────────────────────────

def chip_tipo(S, t) -> str:
    return f'<li><a class="chip" href="{S.url(t["url"])}">{esc(t["corto"])} <span>{len(t["marcas"])}</span></a></li>'


def chips_tipos(S, tipos, etiqueta="") -> str:
    aria = f' aria-label="{esc(etiqueta)}"' if etiqueta else ""
    return f'<ul class="chips chips--enlaces"{aria}>{"".join(chip_tipo(S, t) for t in tipos)}</ul>'


def tipos_de(S, lista, n=8, minimo=2) -> list:
    """Tipos de negocio más frecuentes en una lista de marcas, de más a menos: (tipo, cuántas marcas de la lista)."""
    cuenta = {}
    for f in lista:
        if f["_tipo"]:
            cuenta[f["_tipo"]["id"]] = cuenta.get(f["_tipo"]["id"], 0) + 1
    por_id = {t["id"]: t for t in S.tipos}
    return [(por_id[k], v) for k, v in sorted(cuenta.items(), key=lambda x: (-x[1], x[0])) if v >= minimo][:n]


def _otros_tipos(S, t, n=9) -> list:
    """Los demás tipos de su sector y, si son pocos, los que le siguen en la lista, en círculo: así todos reciben enlaces."""
    otros = [x for x in S.tipos_por_marcas if x["sector"] == t["sector"] and x is not t]
    i = S.tipos.index(t)
    for x in S.tipos[i + 1:] + S.tipos[:i]:
        if len(otros) >= n:
            break
        if x not in otros:
            otros.append(x)
    return otros


def _con_cifra(f) -> str:
    return f"{f['nombre']} (desde {euros(f['inversion'])})"


def _nombres(marcas, n=5) -> str:
    """«A, B y C», o «A, B, C, D, E y otras 4» si son muchas."""
    nombres = [f["nombre"] for f in marcas]
    if len(nombres) <= n + 1:
        return _lista_humana(nombres)
    return ", ".join(nombres[:n]) + f" y otras {len(nombres) - n}"


# Con menos marcas que estas, decir cuánto pide «la mitad» no significa nada
CON_MEDIANA = 5


def _costes_tipo(t, por_inversion) -> list:
    """Párrafos con lo que cuesta abrir este tipo de negocio, calculados con las marcas del directorio."""
    marcas, n, k = t["marcas"], len(t["marcas"]), t["con_inv"]
    parrafos = []
    if k >= 3:
        primera, ultima = por_inversion[0], por_inversion[-1]
        parrafos.append(
            f"Conocemos la inversión de {k} de las {n} marcas. Va de {euros(primera['inversion'])} ({primera['nombre']}) a "
            f"{euros(ultima['inversion'])} ({ultima['nombre']})"
            + (f", y la mitad pide {euros(t['inv_media'])} o menos" if k >= CON_MEDIANA else "")
            + ". Las cifras más bajas suelen ser de formatos pequeños o no lo incluyen todo: mira el detalle en cada ficha.")
    elif k == 2:
        parrafos.append(f"De las {n} marcas solo conocemos la inversión de dos: {_con_cifra(por_inversion[0])} y {_con_cifra(por_inversion[1])}. "
                        "Son pocas para dar un precio medio: pide el desglose completo a cada marca que te interese.")
    elif k == 1:
        parrafos.append(f"De las {n} marcas solo conocemos la inversión de una, {_con_cifra(por_inversion[0])}. "
                        "Pide el desglose completo a cada marca que te interese: obra, equipamiento, cuotas y dinero para los primeros meses.")
    else:
        parrafos.append(f"Todavía no tenemos la inversión de ninguna de las {n} marcas. "
                        "Pide a cada una el desglose completo: local, equipamiento, cuotas y dinero para los primeros meses.")
    frases = []
    canones = sorted(f["canon_entrada"] for f in marcas if f["canon_entrada"])
    sin_canon = [f for f in marcas if f["canon_entrada"] == 0]
    if len(canones) >= 2 and canones[0] != canones[-1]:
        frases.append(f"El canon de entrada va de {euros(canones[0])} a {euros(canones[-1])} en las {len(canones)} marcas que lo cobran y de las que tenemos el dato.")
    if sin_canon:
        frases.append(f"{_nombres(sin_canon, 3)} no {'lo cobra' if len(sin_canon) == 1 else 'lo cobran'}." if frases
                      else f"{_nombres(sin_canon, 3)} no {'cobra' if len(sin_canon) == 1 else 'cobran'} canon de entrada.")
    royalties = sorted(f["_royalty_num"] for f in marcas if f["_royalty_num"])
    sin_royalty = [f for f in marcas if f["_sin_royalty"]]
    if len(royalties) >= 2 and royalties[0] != royalties[-1]:
        frases.append(f"El royalty va del {porcentaje(royalties[0])} al {porcentaje(royalties[-1])} de las ventas.")
    if sin_royalty:
        frases.append(f"No {'cobra' if len(sin_royalty) == 1 else 'cobran'} royalty {_nombres(sin_royalty, 3)}.")
    if frases:
        parrafos.append(" ".join(frases))
    metros = sorted(f["_m2"] for f in marcas if f["_m2"])
    frases = []
    if len(metros) >= 3:
        frases.append(f"Sobre el local, conocemos la superficie que piden {len(metros)} marcas: hay formatos desde {miles(metros[0])} m² "
                      f"y a la mitad le basta con {miles(mediana(metros))} m² o menos.")
    sin_local = [f for f in marcas if f["_sin_local"]]
    if sin_local:
        frases.append(f"Con {_nombres(sin_local, 4)} puedes empezar sin local.")
    if frases:
        parrafos.append(" ".join(frases))
    return parrafos


def _faqs_tipo(t, por_inversion) -> list:
    """Preguntas calculadas con los datos del directorio y, después, las propias de la actividad."""
    marcas, nombre = t["marcas"], t["nombre"]
    faqs = []
    if t["con_inv"] >= 3:
        a, b, c = por_inversion[:3]
        faqs.append({"p": f"¿Cuál es la franquicia de {nombre} más barata?",
                     "r": f"De las marcas cuya inversión conocemos, la que menos pide es {a['nombre']}, desde {euros(a['inversion'])}. "
                          f"Le siguen {_con_cifra(b)} y {_con_cifra(c)}. Comprueba qué incluye cada cifra: la obra, el equipamiento o la mercancía no siempre están dentro."})
    redes = sorted((f for f in marcas if f["establecimientos"]), key=lambda f: -f["establecimientos"])[:3]
    if len(redes) == 3:
        faqs.append({"p": f"¿Qué franquicias de {nombre} tienen más locales en España?",
                     "r": "Entre las marcas cuya red conocemos, las más grandes en España son "
                          + _lista_humana(f"{f['nombre']} ({minuscula(f['_red_corta'])})" for f in redes)
                          + ". Una red grande da más referencias, pero pregunta también cuántos locales han cerrado en los últimos tres años."})
    sin_canon = [f for f in marcas if f["canon_entrada"] == 0]
    if sin_canon:
        uno = len(sin_canon) == 1
        faqs.append({"p": f"¿Hay franquicias de {nombre} sin canon de entrada?",
                     "r": f"Sí: {_nombres(sin_canon)} no {'cobra' if uno else 'cobran'} canon de entrada. Lo habitual es que la marca gane con el "
                          "suministro o con cuotas mensuales, así que mira el resto de condiciones antes de darlo por más barato."})
    return faqs + t["preguntas"]


def tipo_pagina(S, t):
    s, marcas, n, ruta = t["_sector"], t["marcas"], len(t["marcas"]), t["url"]
    titulo = t["titulo"]
    m = [("Inicio", "/"), ("Franquicias", "/franquicias/"), (s["nombre"], s["url"]), (t["corto"], ruta)]
    rango = _rango_sector(t)
    datos = (f'<dl class="pcab-datos"><div><dt>Marcas</dt><dd>{n}</dd></div>'
             f'<div><dt>Inversión</dt><dd>{rango or ui.no_pub()}</dd></div>'
             + (f'<div><dt>La mitad pide</dt><dd>{euros(t["inv_media"])} o menos</dd></div>' if t["con_inv"] >= CON_MEDIANA else "")
             + "</dl>")
    cab = ui.cabecera_pagina(S, titulo=titulo, eyebrow=f'<a href="{S.url(s["url"])}">{esc(s["nombre"])}</a>', intro=esc(t["intro"]),
                             ruta_migas=m, extra=f'<div class="pcab-sector">{pictos.sector(s, " sector-cod--grande")}{datos}</div>',
                             clase="pcab--sector")
    subsectores = sorted({(f["_sub_slug"], f["subsector"]) for f in marcas}, key=lambda x: normalizar(x[1]))
    lista = listado(S, marcas, pref="tipo", subsectores=subsectores,
                    indice=f"Todas las franquicias de {esc(t['nombre'])}, por orden alfabético")
    por_inversion = sorted((f for f in marcas if f["inversion"] is not None), key=lambda f: (f["inversion"], normalizar(f["nombre"])))
    costes = "".join(f"<p>{esc(x)}</p>" for x in _costes_tipo(t, por_inversion))
    tabla = ""
    if len(por_inversion) >= 2:
        vistas = por_inversion[:12]
        cuales = f"Las {len(vistas)} con menor inversión, de las {len(por_inversion)} que conocemos. " if len(vistas) < len(por_inversion) else ""
        tabla = (f'<figure class="figura-ranking">{ui.tabla_ranking(S, vistas, ("inversion", "canon", "royalty"), barra="inversion")}'
                 f'<figcaption>{cuales}Cifras orientativas, revisadas {_consulta(S)}. «Sin datos» indica que no tenemos ese dato.</figcaption></figure>')
    mirar = "".join(f"<li><h3>{esc(a)}</h3><p>{esc(b)}</p></li>" for a, b in t["mirar"])
    faqs = _faqs_tipo(t, por_inversion)
    faqs_html = "".join(f'<details class="faq"><summary>{esc(x["p"])}</summary><p>{esc(x["r"])}</p></details>' for x in faqs)
    asesoria = ui.bloque_asesoria(
        S, origen="sector", sector=s["id"], areas=False, clase="asesoria--compacta",
        titulo=f"¿Te interesa abrir {esc(t['singular'])}?",
        texto=f"{_consultora(S)} te ayuda a preseleccionar las marcas que encajan con tu capital y tu zona, y a revisar sus números y su contrato antes de firmar.")
    cuerpo = f'''{cab}
<section class="seccion seccion--listado"><div class="contenedor">{lista}</div></section>
<section class="seccion seccion--alt" id="cuanto-cuesta"><div class="contenedor">
  <h2>¿Cuánto cuesta abrir {esc(t["singular"])} en franquicia?</h2>
  <div class="tipo-costes">{costes}</div>{tabla}
</div></section>
<section class="seccion" id="que-mirar"><div class="contenedor">
  {ui.seccion_cab("Qué mirar antes de elegir", f"Lo que más cambia de una marca a otra en las franquicias de {esc(t['nombre'])}.")}
  <ul class="mirar">{mirar}</ul>
</div></section>
<section class="seccion seccion--alt" id="preguntas"><div class="contenedor faq-in">
  <div>{ui.seccion_cab("Preguntas frecuentes", f"Dudas habituales sobre abrir {esc(t['singular'])} en franquicia.")}</div>
  <div class="faqs">{faqs_html}</div>
</div></section>
{_seccion(asesoria)}
<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Otros tipos de negocio", "", ("Todos los tipos de negocio", S.url("/sectores/#tipos-de-negocio")))}{chips_tipos(S, _otros_tipos(S, t))}</div></section>'''
    titulo_seo = f"{titulo}: {n} marcas" + (" y cuánto cuestan" if t["con_inv"] >= 3 else " para comparar")
    if len(titulo_seo) > 65:
        titulo_seo = f"{titulo}: {n} marcas"
    if t["con_inv"] >= 3:
        desc = f"{titulo} en España: {n} marcas, desde {euros(t['inv_min'])}. Compara inversión, canon y royalty, y mira qué revisar antes de elegir."
    else:
        desc = f"{titulo} en España: {n} marcas para comparar, qué mirar antes de elegir y dudas habituales al abrir {t['singular']}."
    html = _doc(S, ruta=ruta, titulo=titulo, titulo_seo=titulo_seo, descripcion=desc, cuerpo=cuerpo,
                datos_pagina={"tipo": "sector", "sector": s["id"]},
                jsonld=[seo.migas(S, m), seo.lista(S, titulo, marcas, en_pagina(marcas)), seo.faq(S, faqs)])
    return _pg(S, ruta, html)


def _actividades(S, lista) -> str:
    """Enlaces a los tipos de negocio con más marcas de una lista."""
    tipos = [t for t, _ in tipos_de(S, lista)]
    if len(tipos) < 3:
        return ""
    enlaces = "".join(f'<li><a class="chip" href="{S.url(t["url"])}">{esc(t["corto"])}</a></li>' for t in tipos)
    return f'<div class="pcab-actividades"><p>Actividades con más marcas en esta lista</p><ul class="chips">{enlaces}</ul></div>'


def baratas_pagina(S, c):
    """Las franquicias de hasta 60.000 € agrupadas por sector. La lista seguida, con filtros, está en su rango de inversión."""
    lista = sorted(S.coleccion(c["id"]), key=lambda f: (f["inversion"], normalizar(f["nombre"])))
    n, lista_url = len(lista), S.url("/franquicias-por-inversion/hasta-60000-euros/")
    m = [("Inicio", "/"), ("Dónde invertir", "/franquicias/"), (c["titulo"], c["ruta"])]
    datos = "".join(f"<div><dt>Hasta {euros(x)}</dt><dd>{sum(1 for f in lista if f['inversion'] <= x)} marcas</dd></div>"
                    for x in (10000, 20000, 30000, 60000))
    por_sector: dict = {}
    for f in lista:
        por_sector.setdefault(f["sector"], []).append(f)
    grupos = sorted(por_sector.items(), key=lambda x: (-len(x[1]), S.sector[x[0]]["nombre"]))
    grandes, resto = [g for g in grupos if len(g[1]) >= 4], [f for _, fs in grupos if len(fs) < 4 for f in fs]

    def filas(marcas, con_sector=False) -> str:
        return "".join(
            f'<li><span class="precio-marca"><a href="{S.url(f["_url"])}">{esc(f["nombre"])}</a>'
            f'<span>{esc(f["_sector"]["corto"] if con_sector else f["subsector"])}</span></span><strong>{euros(f["inversion"])}</strong></li>'
            for f in marcas)

    tarjetas = []
    for sid, marcas in grandes:
        s = S.sector[sid]
        ver = (f'<a class="enlace-flecha" href="{S.url(s["url"])}?inversion=0-60000">Ver las {len(marcas)} {icono("flecha")}</a>'
               if len(marcas) > 6 else "")
        tarjetas.append(f'<section class="precios" id="{sid}"><h3>{pictos.mini(s)}<a href="{S.url(s["url"])}">{esc(s["nombre"])}</a>'
                        f'<span>{len(marcas)}</span></h3><ol>{filas(marcas[:6])}</ol>{ver}</section>')
    if resto:
        tarjetas.append(f'<section class="precios precios--resto" id="otros-sectores"><h3>Otros sectores<span>{len(resto)}</span></h3>'
                        f'<ol>{filas(sorted(resto, key=lambda f: f["inversion"]), True)}</ol></section>')
    sin_local, sin_canon = [f for f in lista if f["_sin_local"]], [f for f in lista if f["canon_entrada"] == 0]
    sin_royalty = [f for f in lista if f["_sin_royalty"]]
    mirar = "".join(f"<li><h3>{a}</h3><p>{b}</p></li>" for a, b in (
        ("La cifra casi nunca lo incluye todo", "La inversión inicial suele contar la obra, el equipamiento y el canon. Suelen quedar fuera el IVA, el alquiler y la fianza, "
         "las licencias, la cuota de autónomos y el dinero para vivir hasta que el negocio se sostenga. Pide una hoja con todo y súmalo tú."),
        ("Lo más barato suele hacerse sin local", f'{len(sin_local)} de estas {n} marcas permiten <a href="{S.url("/franquicias-sin-local/")}">empezar sin local</a>. '
         "Te ahorras la obra y el alquiler, pero a los clientes tienes que ir a buscarlos: reserva dinero para darte a conocer."),
        ("Pagar poco al entrar no es pagar poco", f'{len(sin_canon)} no cobran <a href="{S.url("/franquicias-sin-canon/")}">canon de entrada</a> y {len(sin_royalty)} no cobran royalty. '
         "La marca gana entonces con el producto que te vende o con cuotas fijas: compara lo que pagarías en un año entero."),
        ("Tu tiempo también cuenta", "En un negocio pequeño, quien abre, atiende y hace las cuentas sueles ser tú. Calcula cuántas horas pide a la semana, "
         "quién te sustituye si enfermas y cuánto debería quedarte a final de mes para que te compense.")))
    a, b, d = lista[:3]
    faqs = [
        {"p": "¿Cuál es la franquicia más barata?",
         "r": f"De las marcas cuya inversión conocemos, las que menos piden son {_con_cifra(a)}, {_con_cifra(b)} y {_con_cifra(d)}. "
              "Son negocios que se hacen sin local o dentro de otro que ya funciona. Mira en su ficha qué incluye cada cifra."},
        {"p": "¿Se puede abrir una franquicia sin dinero?",
         "r": "No. Aunque una marca no cobre canon, necesitas algo de material, darte de alta y dinero para los primeros meses. Si te ofrecen un negocio "
              "sin inversión y con ingresos asegurados, desconfía y pide los datos de otros franquiciados antes de dar un paso."},
        {"p": "¿Qué franquicias baratas no necesitan local?",
         "r": f"Con {_nombres(sin_local, 5)} puedes empezar sin alquilar un local. Algunas lo piden más adelante o tienen también un formato con tienda."},
        {"p": "¿Financian los bancos una franquicia de menos de 60.000 €?",
         "r": "Pueden hacerlo, pero casi siempre piden que pongas una parte de tu dinero y una garantía. Para importes pequeños, pregunta también por los "
              "microcréditos, las líneas ICO, el pago único del paro y las ayudas de tu comunidad autónoma. No firmes el contrato hasta tener la financiación aprobada."},
        {"p": "¿Es mejor una franquicia barata o abrir por mi cuenta?",
         "r": "Con poca inversión, lo que compras es sobre todo un método, una marca y proveedores. Pregúntate qué parte de eso podrías conseguir solo y habla con dos o tres "
              "franquiciados: si te dicen que la marca les ahorra errores y les trae clientes, el canon tiene sentido."},
    ]
    faqs_html = "".join(f'<details class="faq"><summary>{esc(x["p"])}</summary><p>{esc(x["r"])}</p></details>' for x in faqs)
    saltos = "".join(f'<li><a class="chip" href="#{sid}">{esc(S.sector[sid]["corto"])} <span>{len(marcas)}</span></a></li>' for sid, marcas in grandes[:10])
    otras = "".join(f'<li><a class="chip" href="{S.url(x["ruta"])}">{x["titulo"]}</a></li>' for x in COLECCIONES if x["id"] != c["id"])
    cuerpo = (ui.cabecera_pagina(
        S, titulo=c["h1"], eyebrow="Dónde invertir", ruta_migas=m,
        intro=f"Conocemos la inversión de {sum(1 for f in S.franquicias if f['inversion'] is not None)} marcas y {n} piden 60.000 € o menos. "
              "Aquí tienes las más económicas de cada sector, para que compares negocios parecidos y no solo precios.",
        extra=f'<dl class="pcab-datos pcab-datos--solo">{datos}</dl><ul class="chips chips--enlaces chips--claro" aria-label="Sectores con más marcas baratas">{saltos}</ul>')
        + f'''<section class="seccion" id="por-sector"><div class="contenedor">
  {ui.seccion_cab("Las más baratas de cada sector", "Inversión inicial desde, de menor a mayor.", (f"Ver las {n} en una lista con filtros", lista_url))}
  <div class="precios-rejilla">{"".join(tarjetas)}</div>
  <p class="nota mt">Cifras orientativas, revisadas {_consulta(S)}. Confírmalas con cada marca antes de decidir.</p>
</div></section>
<section class="seccion seccion--alt" id="que-mirar"><div class="contenedor">
  {ui.seccion_cab("Qué hay detrás de un precio bajo", "Cuatro cosas que conviene mirar antes de elegir por la cifra.")}
  <ul class="mirar">{mirar}</ul>
</div></section>
<section class="seccion" id="preguntas"><div class="contenedor faq-in">
  <div>{ui.seccion_cab("Preguntas frecuentes", "Dudas habituales al buscar una franquicia de poca inversión.")}</div>
  <div class="faqs">{faqs_html}</div>
</div></section>
<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Otras listas")}<ul class="chips chips--enlaces">{otras}</ul></div></section>''')
    primeras = [f for _, marcas in grandes for f in marcas[:6]]
    html = _doc(S, ruta=c["ruta"], titulo=c["h1"], titulo_seo=f"Franquicias baratas: {n} marcas hasta 60.000 €, por sector",
                descripcion=f"Franquicias baratas en España: {n} marcas desde {euros(lista[0]['inversion'])} hasta 60.000 €, ordenadas por sector, y qué no incluye una inversión tan baja.",
                cuerpo=cuerpo, datos_pagina={"tipo": "listado"},
                jsonld=[seo.migas(S, m), seo.lista(S, c["h1"], lista, primeras), seo.faq(S, faqs)])
    return _pg(S, c["ruta"], html)


def coleccion_pagina(S, c):
    if c["id"] == "baratas":
        return baratas_pagina(S, c)
    lista = S.coleccion(c["id"])
    m = [("Inicio", "/"), ("Dónde invertir", "/franquicias/"), (c["titulo"], c["ruta"])]
    extra = (_actividades(S, lista)
             + f'<details class="criterio"><summary>Cómo hacemos esta lista</summary><p>{esc(c["criterio"])}</p></details>')
    otras = "".join(f'<li><a class="chip" href="{S.url(x["ruta"])}">{x["titulo"]}</a></li>' for x in COLECCIONES if x["id"] != c["id"])
    cuerpo = (ui.cabecera_pagina(S, titulo=c["h1"], eyebrow="Dónde invertir", intro=esc(c["intro"]), ruta_migas=m, extra=extra)
              + f'<section class="seccion seccion--listado"><div class="contenedor">{listado(S, lista, pref="col", indice="Todas las marcas de esta lista, por orden alfabético")}</div></section>'
              + f'<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Otras listas")}<ul class="chips chips--enlaces">{otras}</ul></div></section>')
    html = _doc(S, ruta=c["ruta"], titulo=c["h1"], titulo_seo=c["titulo_seo"].format(n=miles(len(lista))) if c.get("titulo_seo") else None,
                descripcion=f"{c['intro']} {miles(len(lista))} marcas en el directorio.",
                cuerpo=cuerpo, datos_pagina={"tipo": "listado"}, jsonld=[seo.migas(S, m), seo.lista(S, c["h1"], lista, en_pagina(lista))])
    return _pg(S, c["ruta"], html)


def inversion_pagina(S, r):
    ruta = f"/franquicias-por-inversion/{r['id']}/"
    lista = S.por_rango(r["id"])
    titulo = f"Franquicias con inversión {r['nombre'][0].lower() + r['nombre'][1:]}"
    m = [("Inicio", "/"), ("Franquicias", "/franquicias/"), (r["nombre"], ruta)]
    otras = "".join(f'<li><a class="chip" href="{S.url("/franquicias-por-inversion/" + x["id"] + "/")}">{x["nombre"]}</a></li>' for x in RANGOS if x["id"] != r["id"])
    sin_canon = sum(1 for f in lista if f["canon_entrada"] == 0)
    intro = (f"{miles(len(lista))} franquicias cuya inversión inicial está en este rango, ordenadas de menor a mayor. La mitad pide "
             f"{euros(mediana([f['inversion'] for f in lista]))} o menos" + (f" y {sin_canon} no cobran canon de entrada" if sin_canon > 1 else "")
             + ". Las marcas sin datos de inversión no aparecen. Recuerda sumar el alquiler, las fianzas y un colchón de tesorería para los primeros meses.")
    cuerpo = (ui.cabecera_pagina(S, titulo=titulo, eyebrow="Por inversión", intro=intro, ruta_migas=m, extra=_actividades(S, lista))
              + f'<section class="seccion seccion--listado"><div class="contenedor">{listado(S, lista, pref="inv", indice="Todas las marcas de este rango, por orden alfabético")}</div></section>'
              + f'<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Otros rangos de inversión")}<ul class="chips chips--enlaces">{otras}</ul></div></section>')
    html = _doc(S, ruta=ruta, titulo=titulo, descripcion=f"{titulo}: {miles(len(lista))} marcas, con el canon y el royalty cuando los conocemos.",
                cuerpo=cuerpo, datos_pagina={"tipo": "listado"}, jsonld=[seo.migas(S, m), seo.lista(S, titulo, lista, en_pagina(lista))])
    return _pg(S, ruta, html)


def _zona(p) -> str:
    """Cómo se nombra el territorio en una frase: «la provincia», «la ciudad» o «las islas»."""
    return {"ceuta": "la ciudad", "melilla": "la ciudad", "illes-balears": "las islas"}.get(p["id"], "la provincia")


def _habitantes(n: int) -> str:
    """Población redondeada: 702.000, 19.700."""
    return miles(round(n, -3) if n >= 20000 else round(n, -2))


def _con_enlaces(S, texto: str) -> str:
    """Texto propio de una provincia, con sus enlaces [así](tipo:peluquerias) o [así](sector:hosteleria)."""
    destino = {"tipo": {t["id"]: t["url"] for t in S.tipos}, "sector": {s["id"]: s["url"] for s in S.sectores}}
    return re.sub(r"\[([^\]]+)\]\((tipo|sector):([a-z0-9-]+)\)",
                  lambda m: f'<a href="{S.url(destino[m[2]][m[3]])}">{m[1]}</a>', esc(texto))


def marcas_mini(S, lista, *, tope: int = 12, donde: bool = False) -> str:
    """Marcas en pequeño: logotipo, nombre y actividad. A partir de tope, van plegadas. donde añade su provincia."""
    def una(f) -> str:
        lineas = [esc(f["subsector"])]
        if donde:
            lineas.append(esc(S.provincia[f["sede"]]["nombre"]))
        elif f["inversion"] is not None:
            lineas.append(f"desde {euros(f['inversion'])}")
        return (f'<li><a class="marca-mini" href="{S.url(f["_url"])}"><span class="marca-mini-logo">'
                f'{pictos.logo(f, " marca-logo--mini") or pictos.emblema(f)}</span>'
                f'<span class="marca-mini-t"><strong>{esc(f["nombre"])}</strong><span>{" · ".join(lineas)}</span></span></a></li>')
    corte = tope if len(lista) > tope + 6 else len(lista)
    html = f'<ul class="marcas-mini">{"".join(una(f) for f in lista[:corte])}</ul>'
    if corte < len(lista):
        html += (f'<details class="az marcas-mas"><summary>Ver las otras {len(lista) - corte}</summary>'
                 f'<ul class="marcas-mini">{"".join(una(f) for f in lista[corte:])}</ul></details>')
    return html


def provincias_indice(S):
    ruta = "/franquicias-por-provincias/"
    m = [("Inicio", "/"), ("Franquicias por provincias", ruta)]
    comunidades = {}
    for p in sorted(S.provincias, key=lambda x: x["nombre"]):
        comunidades.setdefault(p["comunidad"], []).append(p)
    bloques = []
    for com in sorted(comunidades):
        lis = "".join(f'<li><a href="{S.url("/franquicias-en/" + p["id"] + "/")}">{esc(p["nombre"])}</a><span>{sum(map(len, S.de_provincia(p["id"])))}</span></li>'
                      for p in comunidades[com])
        bloques.append(f'<div class="comunidad"><h2>{esc(com)}</h2><ul>{lis}</ul></div>')
    cuerpo = (ui.cabecera_pagina(S, titulo="Franquicias por provincias", eyebrow="Expansión", ruta_migas=m,
                                 intro="Elige tu provincia para ver qué marcas nacieron allí, cuáles ya tienen locales y en qué municipios encajan por población. De la mayoría no conocemos las zonas que tienen libres, así que confirma siempre la tuya con cada una.")
              + f'''<section class="seccion"><div class="contenedor provincias-in">
  <figure class="mapa-caja">{ui.mapa(S, modo="indice", enlaces=True, etiqueta="Mapa de provincias de España con franquicias en expansión")}<figcaption>Cada punto es una provincia. El número de la lista indica cuántas marcas del directorio nacieron en ella, tienen allí su sede o cuentan ya con algún local.</figcaption></figure>
  <div class="comunidades">{"".join(bloques)}</div>
</div></section>''')
    html = _doc(S, ruta=ruta, titulo="Franquicias por provincias",
                descripcion="Franquicias por provincia en España: marcas nacidas en la tuya, marcas que ya tienen locales y municipios en los que encajan por población.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


def _municipios(S, p, lista) -> str:
    """Los principales municipios y cuántas marcas caben en cada uno por la población que piden."""
    con_min = [f for f in lista if f["_pob_min"] is not None]
    total, usadas, filas = len(con_min), set(), []
    for nombre, hab in p["municipios"]:
        caben = [f for f in con_min if f["_pob_min"] <= hab]
        # De ejemplo, marcas con el mínimo más cercano a su tamaño y que no hayan salido ya en otra fila
        cerca = sorted((f for f in caben if f["slug"] not in usadas), key=lambda f: -f["_pob_min"])[:9]
        if len(cerca) < 2:
            cerca = caben
        ejemplos = sorted(cerca, key=lambda f: hashlib.sha1(f"{nombre}-{f['slug']}".encode("utf-8")).hexdigest())[:3]
        usadas |= {f["slug"] for f in ejemplos}
        filas.append((nombre, hab, len(caben), ejemplos))
    _, hab, caben, ejemplos = filas[0]
    intro = f"Conocemos la población mínima que piden {total} marcas. "
    if len(filas) == 1:
        return (f"<p>{intro}En una ciudad de unos {_habitantes(hab)} habitantes caben {caben}; las demás buscan ciudades más grandes. "
                f"Entre las que caben están {_enlaces_marcas(S, ejemplos)}.</p>")
    # Los municipios donde caben todas (o el mayor), uno intermedio y el más pequeño
    grandes = [f for f in filas if f[2] == total] or filas[:1]
    resto = [f for f in filas if f not in grandes]
    otros = [resto[(len(resto) - 1) // 2], resto[-1]] if len(resto) > 2 else resto
    intro += (f"En {esc(_lista_humana([f[0] for f in grandes[:3]]))} caben {'todas' if grandes[0][2] == total else caben}"
              + "".join(f"{';' if i == 0 else ', y'} en {esc(f[0])}, {f[2]}" for i, f in enumerate(otros))
              + ". Algunas cuentan también a los vecinos de los pueblos cercanos: si tu municipio se queda corto, pregunta.")
    cuerpo = "".join(
        f'<tr><th scope="row">{esc(n)}</th><td class="num">{_habitantes(h)}</td>'
        f'<td class="num"><span class="celda-barra"><span class="barra" style="--v:{c / total:.3f}"></span><span>{c}</span></span></td>'
        f"<td>{_enlaces_marcas(S, e)}</td></tr>" for n, h, c, e in filas)
    return (f'<p>{intro}</p><figure class="figura-ranking"><div class="tabla-scroll"><table class="ranking ranking--municipios"><thead><tr>'
            '<th scope="col">Municipio</th><th scope="col" class="num">Habitantes</th><th scope="col" class="num">Marcas que caben</th>'
            f'<th scope="col">Por ejemplo</th></tr></thead><tbody>{cuerpo}</tbody></table></div>'
            f"<figcaption>Algunos municipios {'de las islas' if _zona(p) == 'las islas' else 'de la provincia'}, con la población redondeada. "
            f"Solo cuentan las {total} marcas de las que conocemos el mínimo.</figcaption></figure>")


def _enlaces_marcas(S, marcas) -> str:
    return _lista_humana([f'<a href="{S.url(f["_url"])}">{esc(f["nombre"])}</a>' for f in marcas])


def _marcas_de_aqui(S, p, nacidas, con_locales) -> str:
    """Sección con las marcas de la provincia, las que ya tienen locales y, si son pocas, las de provincias cercanas."""
    nombre, zona = esc(p["nombre"]), _zona(p)
    grupos = []
    if nacidas:
        grupos.append((f"Nacidas en {zona} o con sede en {'ellas' if zona == 'las islas' else 'ella'}", "", marcas_mini(S, nacidas)))
    if con_locales:
        grupos.append((f"Ya tienen locales en {zona}", "Son marcas de fuera de las que conocemos al menos un local. Pueden ser más: pregunta a cada una qué zonas le quedan libres.",
                       marcas_mini(S, con_locales)))
    propias = {f["slug"] for f in nacidas + con_locales}
    if len(propias) < 12:
        cerca = [f for f in S.con_sede_cerca(p["id"]) if f["slug"] not in propias][:12]
        if len(cerca) >= 3:
            grupos.append(("Con la central cerca", f"Marcas de provincias próximas a {nombre}. Tener la central a poca distancia ayuda con el reparto, la formación y las visitas.",
                           marcas_mini(S, cerca, donde=True)))
    if not grupos:
        return ""
    n = len(propias)
    titulo = f"Franquicias de {nombre}" if n else f"Franquicias cerca de {nombre}"
    bloques = "".join(f"<h3>{t}</h3>" + (f'<p class="nota">{x}</p>' if x else "") + lista for t, x, lista in grupos)
    return f'<section class="seccion" id="marcas-de-aqui"><div class="contenedor marcas-de-aqui"><h2>{titulo}</h2>{bloques}</div></section>'


def provincia_pagina(S, p):
    ruta = f"/franquicias-en/{p['id']}/"
    lista = S.para_provincia(p["id"], EN_PAGINA)
    nacidas, con_locales = S.de_provincia(p["id"])
    nombre, zona = p["nombre"], _zona(p)
    titulo = f"Franquicias en {nombre}"
    m = [("Inicio", "/"), ("Por provincias", "/franquicias-por-provincias/"), (nombre, ruta)]
    a, b = len(nacidas), len(con_locales)
    ella = "ellas" if zona == "las islas" else "ella"
    partes = []
    if a:
        partes.append(f"{'una nació' if a == 1 else f'{a} nacieron'} en {zona} o {'tiene' if a == 1 else 'tienen'} su sede en {ella}")
    if b:
        partes.append(("otra ya tiene" if b == 1 else f"otras {b} ya tienen") + " algún local" if a else
                      ("una ya tiene" if b == 1 else f"{b} ya tienen") + f" algún local en {zona}")
    intro = (f"{miles(len(lista))} marcas del directorio no excluyen {nombre}" + (": " + " y ".join(partes) if partes else "")
             + ". De la mayoría no conocemos qué zonas tienen libres, así que pregunta siempre por la tuya.")
    mayor, hab = p["municipios"][0]
    datos = ("".join(f"<div><dt>{t}</dt><dd>{v}</dd></div>" for t, v in (
        (f"Nacidas en {zona}", a), ("Con locales", b), ("Municipio más poblado" if len(p["municipios"]) > 1 else "Habitantes",
         f"{esc(mayor)}, {_habitantes(hab)} hab." if len(p["municipios"]) > 1 else _habitantes(hab))) if v))
    aqui = _marcas_de_aqui(S, p, nacidas, con_locales)
    saltos = "".join(f'<li><a class="chip" href="#{x}">{t}</a></li>' for x, t in (
        ("marcas-de-aqui", f"Marcas de {esc(nombre)}" if a + b else "Marcas cercanas"), ("donde-abrir", "Dónde abrir"),
        ("todas", "Todas las marcas")) if x != "marcas-de-aqui" or aqui)
    extra = f'<dl class="pcab-datos pcab-datos--solo">{datos}</dl><ul class="chips chips--enlaces chips--claro" aria-label="En esta página">{saltos}</ul>'
    vecinas = [x for x in S.provincias if x["comunidad"] == p["comunidad"] and x["id"] != p["id"]]
    otras = vecinas or sorted(S.provincias, key=lambda x: abs(x["lat"] - p["lat"]) + abs(x["lon"] - p["lon"]))[1:7]
    otras_html = "".join(f'<li><a class="chip" href="{S.url("/franquicias-en/" + x["id"] + "/")}">{esc(x["nombre"])}</a></li>' for x in otras)
    asesoria = ui.bloque_asesoria(
        S, origen="provincia", provincia=p["id"], areas=False, como_funciona=True, clase="asesoria--compacta",
        titulo=f"¿Buscas franquicia en {esc(nombre)}?",
        texto=f"{_consultora(S)} te ayuda a analizar las marcas que encajan con tu capital y a valorar tu zona antes de firmar.")
    cuerpo = f'''{ui.cabecera_pagina(S, titulo=titulo, eyebrow=esc(p["comunidad"]), intro=esc(intro), ruta_migas=m, extra=extra)}
{aqui}
<section class="seccion{" seccion--alt" if aqui else ""}" id="donde-abrir"><div class="contenedor">
  <h2>Abrir una franquicia en {esc(nombre)}</h2>
  <div class="abrir-aqui"><p class="abrir-aqui-t">{_con_enlaces(S, p["texto"])}</p><div>{_municipios(S, p, lista)}</div></div>
</div></section>
<section class="seccion seccion--listado" id="todas"><div class="contenedor">{ui.seccion_cab(f"Franquicias para abrir en {esc(nombre)}", f"Todas las marcas del directorio que no excluyen {zona}. Filtra por sector, inversión o condiciones.")}
{listado(S, lista, pref="prov", regla=f"provincia:{p['id']}")}<p class="nota mt">¿Buscas una marca concreta? Están todas en el <a href="{S.url("/franquicias/#de-la-a-a-la-z")}">índice de la A a la Z</a>.</p></div></section>
<section class="seccion seccion--alt"><div class="contenedor dos-col dos-col--lead">
  <div><figure class="mapa-caja mapa-caja--mini">{ui.mapa(S, modo="provincia", marcada=p["id"], etiqueta="Ubicación de " + nombre)}</figure>
  <h2>Otras provincias {"de " + esc(p["comunidad"]) if vecinas else "cercanas"}</h2><ul class="chips chips--enlaces">{otras_html}</ul></div>
  {asesoria}
</div></section>'''
    titulo_seo = f"{titulo}: " + (f"{a + b} marcas ya presentes y dónde abrir" if a + b >= 5 else "qué marcas encajan y dónde abrir")
    if len(titulo_seo) > 65:
        titulo_seo = f"{titulo}: marcas y dónde abrir"
    marcas = lambda n: f"{n} {'marca' if n == 1 else 'marcas'}"  # noqa: E731
    lugares = (f"en {_lista_humana([x for x, _ in p['municipios'][:2]])} según su población" if len(p["municipios"]) > 1
               else f"en una ciudad de {_habitantes(hab)} habitantes")
    desc = (f"{titulo}: " + (f"{marcas(a)} de {zona}" + (f" y {b} con locales" if b else "") if a else f"{marcas(b)} con locales")
            + f". Cuáles encajan {lugares} y cuánto cuesta abrirlas." if a + b else
            f"{titulo}: qué marcas encajan {lugares}, cuánto cuesta abrirlas y qué preguntar antes de firmar.")
    if len(desc) > 155 and len(p["municipios"]) > 1:
        desc = desc.replace(lugares, "en cada municipio según su población")
    html = _doc(S, ruta=ruta, titulo=titulo, titulo_seo=titulo_seo, descripcion=desc,
                cuerpo=cuerpo, datos_pagina={"tipo": "provincia", "provincia": p["id"]},
                jsonld=[seo.migas(S, m), seo.lista(S, titulo, lista, en_pagina(lista))])
    return _pg(S, ruta, html)


# ── Ficha de franquicia ──────────────────────────────────────────────────

def _lista_humana(nombres) -> str:
    nombres = list(nombres)
    if len(nombres) <= 1:
        return "".join(nombres)
    # «Palma e Ibiza», pero «Pan y Hielo»: la «y» cambia delante del sonido i, no del diptongo ni del inglés «I Love»
    ultimo = normalizar(re.sub(r"<[^>]+>", "", nombres[-1]))
    y = "e" if re.match(r"h?i(?![aeou ])", ultimo) else "y"
    return ", ".join(nombres[:-1]) + f" {y} " + nombres[-1]


# Lo que dice la ficha cuando no conocemos las provincias en las que la marca busca franquiciados
PREGUNTA_ZONA = "Pregúntanos sobre la exclusividad de tu zona"


def _zonas_txt(S, f) -> str:
    """Provincias en las que la marca busca franquiciados. Solo si las conocemos (f["zonas"] no es None)."""
    zonas = f["zonas"]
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


def _presencia(S, f) -> str:
    """Provincia de la marca y otras en las que sabemos que ya trabaja, con enlaces a sus páginas. Vacío si no lo sabemos."""
    def enlace(pid) -> str:
        return f'<a href="{S.url(f"/franquicias-en/{pid}/")}">{esc(S.provincia[pid]["nombre"])}</a>'
    otras = ("ya trabaja en " if f["_sin_local"] else "tiene locales en ") + _lista_humana(enlace(p) for p in f["locales_en"])
    if f["sede"]:
        return f"Nació en {enlace(f['sede'])} o tiene allí su sede" + (f", y {otras}" if f["locales_en"] else "") + "."
    return otras[0].upper() + otras[1:] + "." if f["locales_en"] else ""


def _respuesta_local(f) -> str:
    """Qué local pide la marca: los metros y, si no los sabemos, si hace falta local o vale otra fórmula."""
    if f["superficie"]:
        return f"Superficie del local: {minuscula(f['superficie'])}."
    if not f["_local_txt"]:
        return "No tenemos el dato de la superficie mínima del local."
    if f["_local_txt"] == "Sí, con local":
        return "Necesita un local, pero no tenemos el dato de la superficie mínima."
    if f["_sin_local"]:
        return f"{f['_local_txt']}."
    return f"Local: {minuscula(f['_local_txt'])}. No tenemos el dato de la superficie mínima."


def _respuesta_duracion(texto: str) -> str:
    """«El contrato dura 5 años.», pero «Duración del contrato: sin permanencia.»"""
    d = minuscula(texto)
    return f"El contrato dura {d}." if re.match(r"(de )?\d", d) else f"Duración del contrato: {d}."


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
    local = _respuesta_local(f)
    if f["poblacion"]:
        local += f" Población mínima: {minuscula(f['poblacion'])}."
    if f["zonas"] is None:
        p_zona, zona = f"¿Puedo abrir una franquicia {n} en mi zona?", f"{PREGUNTA_ZONA} con el formulario de esta ficha."
    else:
        p_zona, zona = f"¿Dónde busca franquiciados {n}?", _zonas_txt(S, f)
    faqs = [{"p": f"¿Cuánto cuesta abrir una franquicia {n}?", "r": f"{inv} {canon} {royalty}"},
            {"p": f"¿Qué local necesita una franquicia {n}?", "r": local},
            {"p": p_zona, "r": " ".join(x for x in (zona, re.sub(r"<[^>]+>", "", _presencia(S, f))) if x)}]
    if f["destaca"]:
        faqs.append({"p": f"¿Qué ofrece {n} a sus franquiciados?",
                     "r": "Lo más destacado: " + "; ".join(minuscula(x) for x in f["destaca"]) + "."})
    if f["perfil"]:
        faqs.append({"p": f"¿Qué perfil de franquiciado busca {n}?", "r": f["perfil"]})
    faqs.append({"p": f"¿Cuánto dura el contrato de franquicia de {n}?",
                 "r": _respuesta_duracion(f["duracion"]) if f["duracion"]
                 else "No tenemos el dato de la duración del contrato."})
    faqs += f.get("preguntas") or []  # las propias de la marca, en datos/franquicias.json
    revision = f"Los revisamos el {fecha_larga(f['_consultado'])}." if f["_consultado"] else "Los revisamos de forma periódica."
    faqs.append({"p": "¿Están actualizados los datos de esta ficha?",
                 "r": f"{revision} Son cifras orientativas."})
    return faqs


def _tabla_datos(filas) -> str:
    """Filas (etiqueta, valor, texto si falta). Con texto None, la fila solo aparece si tenemos el dato."""
    return "".join(f'<div><dt>{a}</dt><dd>{dato(b, vacio)}</dd></div>' for a, b, vacio in filas
                   if b not in (None, "") or vacio)


def _formatos(f) -> str:
    """Tipos de franquicia o formatos de tienda, con los datos de cada uno. Vacío si la marca solo tiene uno."""
    if not f.get("formatos"):
        return ""
    items = "".join(f'<li><h3>{esc(x["nombre"])}</h3><p>{esc(x["texto"])}</p><dl>'
                    + "".join(f"<div><dt>{esc(a)}</dt><dd>{esc(b)}</dd></div>" for a, b in x["datos"]) + "</dl></li>"
                    for x in f["formatos"])
    return f'<section class="bloque" id="tipos"><h2>Tipos de franquicia {esc(f["nombre"])}</h2><ul class="formatos">{items}</ul></section>'


def _pasos_abrir(f) -> str:
    """Pasos desde el primer contacto hasta la apertura. Vacío si no los conocemos."""
    if not f.get("pasos"):
        return ""
    items = "".join(f'<li><p class="paso-t">{esc(t)}</p><p>{esc(d)}</p></li>' for t, d in f["pasos"])
    plazo = f'<p class="bloque-lead">{esc(f["plazo"])}</p>' if f.get("plazo") else ""
    return f'<section class="bloque" id="pasos"><h2>Cómo abrir una franquicia {esc(f["nombre"])}, paso a paso</h2>{plazo}<ol class="pasos">{items}</ol></section>'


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
    revision_corta = fecha_corta(f["_consultado"]) if f["_consultado"] else None
    calc = S.url("/calculadora-de-rentabilidad/?franquicia=" + f["slug"])
    tipo = f["_tipo"]
    actividad = f'<a href="{S.url(tipo["url"])}">{esc(f["subsector"])}</a>' if tipo else esc(f["subsector"])
    ver_todas = ((f"Ver las {len(tipo['marcas'])} franquicias de {tipo['nombre']}", S.url(tipo["url"])) if tipo
                 else ("Ver todas las de " + s["corto"].lower(), S.url(s["url"])))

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
                 '<p class="nota">Orientativo, según el modelo y la inversión de la marca.</p>') if perfiles else ""
        sub_perfil = f'<h3>Perfil del franquiciado</h3>{texto}{chips}'
    sec_resumen = (f'<section class="bloque" id="resumen"><h2>Modelo de negocio de {nombre}</h2>'
                   f'<p class="bloque-lead">{esc(f["descripcion"])}</p>{opcionales}{sub_destaca}{sub_perfil}</section>')

    economicos = [("Inversión", f["_inv_txt"], "Sin datos"), ("Canon de entrada", f["_canon_txt"], "Sin datos"),
                  ("Royalty", f["royalty"], "Sin datos"), ("Canon de publicidad", f["publicidad"], "Sin datos"),
                  ("Capital propio", f.get("capital_propio"), None), ("Financiación", f.get("financiacion"), None),
                  ("Garantías", f.get("garantias"), None),
                  ("Otros costes", f.get("otros_costes"), None)]
    nota_inv = esc(f["inversion_nota"]) + " " if f["inversion_nota"] else ""
    revisadas = f", revisadas el {consulta}" if consulta else ""
    sec_eco = f'''<section class="bloque" id="datos-economicos"><h2>¿Cuánto cuesta abrir una franquicia {nombre}?</h2>
      <dl class="tabla-datos">{_tabla_datos(economicos)}</dl>
      <p class="nota">{nota_inv}Cifras orientativas{revisadas}.</p>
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

    if f["zonas"] is None:
        zonas_html = f'<p class="vacio-linea"><a href="#informacion">{PREGUNTA_ZONA}</a></p>'
    else:
        activas = {p["id"] for p in S.provincias} if f["_zonas_todas"] else set(f["zonas"])
        mapa = ui.mapa(S, modo="zonas", activas=activas, etiqueta="Provincias donde " + f["nombre"] + " busca franquiciados")
        zonas_html = f'<div class="zonas"><figure class="mapa-caja mapa-caja--mini">{mapa}</figure><p>{esc(_zonas_txt(S, f))}</p></div>'
    if _presencia(S, f):
        zonas_html += f'<p class="ficha-presencia">{_presencia(S, f)}</p>'

    noticias = posts_relacionados(S, f["sector"], n=2, marcas=(f,))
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
                     f'la red, el contrato y tu zona antes de que firmes.</p>'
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
    sec_formatos, sec_pasos = _formatos(f), _pasos_abrir(f)
    secciones = [("resumen", "Resumen")] + ([("tipos", "Tipos")] if sec_formatos else [])
    secciones += [("datos-economicos", "Datos económicos"), ("negocio", "Negocio"), ("contrato", "Contrato")]
    if sec_pasos:
        secciones.append(("pasos", "Pasos"))
    if frente:
        secciones.append(("frente-al-sector", "Frente al sector"))
    secciones += [("revisar", "Antes de decidir"), ("zonas", "Zonas")]
    if sec_empresa:
        secciones.append(("empresa", "Empresa"))
    secciones.append(("preguntas", "Preguntas"))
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
          <p class="eyebrow"><a href="{S.url(s['url'])}">{esc(s['nombre'])}</a> · {actividad}</p>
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
        <div class="cifra-fecha"><dt>Última revisión</dt><dd>{dato(revision_corta)}</dd></div>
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
    {sec_formatos}
    {sec_eco}
    {sec_negocio}
    {sec_contrato}
    {sec_pasos}
    {frente}
    <section class="bloque" id="revisar"><h2>Antes de decidir: qué revisar</h2><ul class="razones">{revisar}</ul></section>
    <section class="bloque" id="zonas"><h2>Zonas de expansión</h2>{zonas_html}</section>
    {sec_empresa}
    <section class="bloque" id="preguntas"><h2>Preguntas frecuentes sobre {nombre}</h2><div class="faqs">{faqs_html}</div></section>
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
  {ui.seccion_cab("Franquicias relacionadas", "", ver_todas)}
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
        desc = f"Franquicia {f['nombre']} ({sub}): {', '.join(detalles)}."
        # El cierre más largo que quepa sin cortar la descripción en los resultados de búsqueda
        cierres = ("Requisitos, local, contrato y zonas de expansión.", "Requisitos, local y contrato.", "Requisitos y contrato.")
        desc += next((f" {c}" for c in cierres if len(desc) + len(c) < 158), "")
    else:
        desc = f"Franquicia {f['nombre']} ({sub}): requisitos, local, contrato, zonas de expansión y preguntas frecuentes."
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
    titulo_seo = f.get("titulo_seo") or titulo_seo
    # El nombre del portal solo se añade si el título sigue cabiendo en los resultados de búsqueda
    if len(titulo_seo) + len(S.nombre) + 3 <= 65:
        titulo_seo += f" | {S.nombre}"
    html = _doc(S, ruta=ruta, titulo=f"Franquicia {f['nombre']}", titulo_seo=titulo_seo, descripcion=desc,
                cuerpo=cuerpo, clase="pagina-ficha", datos_pagina={"tipo": "ficha", "franquicia": f["slug"], "sector": f["sector"]},
                jsonld=[seo.migas(S, m), seo.ficha(S, f), seo.faq(S, faqs)])
    # «actualizado» es para textos nuevos con cifras ya revisadas antes: cambia la fecha del mapa del sitio, no la de revisión
    cambio = dt.date.fromisoformat(f["actualizado"]) if f.get("actualizado") else None
    return _pg(S, ruta, html, lastmod=cambio or f["_consultado"] or S.hoy)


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
                             intro=f"En {esc(S.nombre)} buscas y comparas marcas. Si además quieres que alguien "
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
             "r": f"{nombre_c}, una consultora de franquicias."},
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


# ── Actualidad Franquicias ───────────────────────────────────────────────

def _con_posts(S, clave) -> bool:
    return any(p["categoria"] == clave for p in S.publicadas)


def _barra_diario(S, actual: str) -> str:
    """Secciones del diario: primero las de noticias, luego lo no confirmado y al final lo que no depende del día."""
    items = [("portada", "Portada", "/actualidad/")]
    items += [(k, CATEGORIAS[k]["nombre"], f"/actualidad/{k}/") for k in DIARIO if _con_posts(S, k)]
    if S.rumores:
        items.append(("sin-confirmar", "Sin confirmar", "/actualidad/sin-confirmar/"))
    items += [(k, v["nombre"], f"/actualidad/{k}/") for k, v in CATEGORIAS.items() if k not in DIARIO and _con_posts(S, k)]
    items.append(("archivo", "Archivo", "/actualidad/archivo/"))
    lis = "".join(f'<li><a href="{S.url(r)}"{" aria-current=" + chr(34) + "page" + chr(34) if k == actual else ""}>{t}</a></li>' for k, t, r in items)
    return f'<nav class="diario-barra" aria-label="Secciones de Actualidad Franquicias"><ul>{lis}</ul></nav>'


def _edicion(S) -> str:
    """Fecha y hora de la última edición. Es la de lo último publicado, no la del día en que se genera la web."""
    if not S.publicadas:
        return ""
    p = S.publicadas[0]
    return (f'<p class="diario-fecha"><time datetime="{seo.momento(p).isoformat()}">{DIAS[p["fecha"].weekday()].capitalize()}, '
            f'{fecha_larga(p["fecha"])}</time><span>Edición de las {p["hora"]}</span></p>')


def _aviso_ia(S, texto: str) -> str:
    return (f'<p class="aviso-ia"><span class="etq etq--ia" aria-hidden="true">IA</span><span>{texto} '
            f'<a href="{S.url("/politica-editorial/#inteligencia-artificial")}">Cómo trabajamos</a></span></p>')


def _cab_seccion(S, m, *, titulo, intro, actual, ia=False) -> str:
    """Cabecera de las páginas interiores del diario: rótulo, secciones y título."""
    aviso = _aviso_ia(S, "Los textos con esta etiqueta están elaborados con inteligencia artificial, sin revisión humana previa.") if ia else ""
    return (f'<section class="diario-cab"><div class="contenedor">{ui.migas(S, m)}'
            f'<p class="diario-nombre diario-nombre--sec"><a href="{S.url("/actualidad/")}">Actualidad <span>Franquicias</span></a></p>'
            f'{_barra_diario(S, actual)}<h1 class="diario-titulo">{titulo}</h1><p class="diario-lema">{intro}</p>{aviso}</div></section>')


def _breve(S, p, b, nivel=3) -> str:
    """Noticia corta. Enlaza la edición en la que salió y, si la hay, la ficha de su marca."""
    rumor = '<span class="etq etq--rumor">Sin confirmar</span>' if b["estado"] == "sin-confirmar" else ""
    fecha = "" if p["fecha"] == S.hoy else f'<time datetime="{p["fecha"].isoformat()}">{fecha_corta(p["fecha"])}</time>'
    meta = f'<p class="post-meta">{fecha}{rumor}</p>' if fecha or rumor else ""
    ficha = f' <a href="{S.url(b["marca"]["_url"])}">Ver la ficha<span class="sr"> de {esc(b["marca"]["nombre"])}</span></a>' if b["marca"] else ""
    return (f'<li class="breve">{meta}<h{nivel} class="breve-t">{esc(b["titulo"])}</h{nivel}><p>{esc(b["texto"])}{ficha}</p></li>')


def _breves_recientes(S, dias=7, tope=6, sin_confirmar=False) -> list:
    """(edición, breve) de los últimos días. Con sin_confirmar, solo los que no están confirmados, sin límite de días."""
    lista = [(p, b) for p in S.publicadas for b in p["breves"]
             if (b["estado"] == "sin-confirmar" if sin_confirmar else (S.hoy - p["fecha"]).days <= dias)]
    return lista[:tope]


def _lo_ultimo(S, excluir, tope: int = 4) -> str:
    """Titulares del resto del diario, para las secciones que todavía tienen pocas noticias."""
    lista = [p for p in S.publicadas if p not in excluir and not p["caducado"]][:tope]
    if not lista:
        return ""
    return _seccion(f'{ui.seccion_cab("Lo último del diario", "", ("Ir a la portada", S.url("/actualidad/")))}'
                    f'<div class="diario-columnas">{"".join(ui.titular(S, p, resumen=True) for p in lista)}</div>', "seccion--alt")


def actualidad_indice(S):
    """Portada del diario."""
    ruta = "/actualidad/"
    m = [("Inicio", "/"), ("Actualidad", ruta)]
    pubs = S.publicadas
    titulo = "Noticias de franquicias en España hoy"
    desc = "El diario de la franquicia en España: aperturas, marcas, inversión y oportunidades, con una edición nueva cada mañana a las 07:59."
    aviso = _aviso_ia(S, "Los textos con esta etiqueta están elaborados con inteligencia artificial, sin revisión humana previa.") if any(p["ia"] for p in pubs) else ""
    cab = f'''<section class="diario-cab diario-cab--portada"><div class="contenedor">
  {ui.migas(S, m)}
  <h1 class="diario-nombre">Actualidad <span>Franquicias</span><small>Noticias de franquicias en España: marcas, aperturas, inversión y oportunidades</small></h1>
  {_edicion(S)}
  {_barra_diario(S, "portada")}
  {aviso}
</div></section>'''
    if not pubs:
        cuerpo = cab + _seccion('<p class="nota">Muy pronto publicaremos las primeras noticias.</p>')
        return _pg(S, ruta, _doc(S, ruta=ruta, titulo=titulo, descripcion=desc, cuerpo=cuerpo, jsonld=[seo.migas(S, m)]))

    principal, segundas = pubs[0], pubs[1:4]
    vistas = [principal, *segundas]
    claves = "".join(f"<li>{esc(c)}</li>" for c in principal["claves"][:3])
    claves = f'<ul class="diario-claves">{claves}</ul>' if claves else ""
    abre = f'<div class="diario-principal">{ui.tarjeta_post(S, principal, grande=True, nivel=2)}{claves}</div>'
    breves = _breves_recientes(S)
    if breves:
        lado = (f'<section class="diario-breves" aria-labelledby="breves-t"><h2 id="breves-t">Breves</h2>'
                f'<ul>{"".join(_breve(S, p, b) for p, b in breves)}</ul></section>')
        debajo = f'<div class="rejilla-posts rejilla-posts--tres diario-segundas">{"".join(ui.tarjeta_post(S, p, nivel=2) for p in segundas)}</div>'
    else:
        lado = f'<div class="actualidad-lista">{"".join(ui.tarjeta_post(S, p, nivel=2) for p in segundas)}</div>'
        debajo = ""
    primera = f'<section class="seccion seccion--diario"><div class="contenedor"><div class="diario-portada">{abre}{lado}</div>{debajo}</div></section>'

    rumores = S.rumores[:3]
    banda = ""
    if rumores:
        banda = (f'<section class="diario-rumores" aria-labelledby="rumores-t"><div class="contenedor">'
                 f'<div class="seccion-cab"><div><h2 id="rumores-t">Sin confirmar</h2><p>De lo que se habla en el sector y todavía no es oficial. No lo des por hecho.</p></div>'
                 f'<a class="enlace-flecha" href="{S.url("/actualidad/sin-confirmar/")}">Ver todo {icono("flecha")}</a></div>'
                 f'<div class="diario-columnas">{"".join(ui.titular(S, p, resumen=True) for p in rumores)}</div></div></section>')

    columnas = ""
    for k in DIARIO:
        lista = [p for p in pubs if p["categoria"] == k]
        # Lo que ya está arriba no se repite, salvo que la sección no tenga nada más
        lista = ([p for p in lista if p not in vistas] or lista)[:4]
        if lista:
            columnas += (f'<section class="diario-seccion"><h3 class="diario-seccion-t"><a href="{S.url(f"/actualidad/{k}/")}">{CATEGORIAS[k]["nombre"]} {icono("flecha")}</a></h3>'
                         + "".join(ui.titular(S, p, nivel=4, seccion=False) for p in lista) + "</section>")
    secciones = _seccion(f'{ui.seccion_cab("Por secciones", "", ("Archivo completo", S.url("/actualidad/archivo/")))}<div class="diario-columnas diario-columnas--secciones">{columnas}</div>', "seccion--alt") if columnas else ""

    fondo = [p for p in pubs if p["categoria"] not in DIARIO and p not in vistas][:6]
    utiles = _seccion(f'{ui.seccion_cab("Guías y análisis", "Lo que conviene saber antes de elegir una franquicia.", ("Ver las guías", S.url("/actualidad/guias/")))}'
                      f'<div class="rejilla-posts rejilla-posts--tres">{"".join(ui.tarjeta_post(S, p) for p in fondo)}</div>') if fondo else ""
    pie = f'''<section class="seccion seccion--alt"><div class="contenedor diario-pie">
  <div class="lateral-caja"><h2>¿Tienes una noticia?</h2><p>Si trabajas en una marca, cuéntanos aperturas, cambios o novedades. También para corregir o aclarar algo que hemos publicado.</p><a class="enlace-flecha" href="{S.url('/contacto/')}">Escribir a la redacción {icono('flecha')}</a></div>
  <div class="lateral-caja"><h2>¿Buscas franquicia?</h2><p>El asistente te propone marcas según tu inversión, tu provincia y tu perfil.</p><a class="btn btn-senal btn-sm" href="{S.url('/asistente/')}">Probar el asistente</a></div>
  <div class="lateral-caja"><h2>Cada mañana, a las 07:59</h2><p>Sigue el diario con tu lector de noticias por <a href="{S.url('/rss.xml')}">RSS</a>. Y si quieres saber qué publicamos y cómo, lee nuestra <a href="{S.url('/politica-editorial/')}">política editorial</a>.</p></div>
</div></section>'''
    html = _doc(S, ruta=ruta, titulo=titulo, descripcion=desc, cuerpo=cab + primera + banda + secciones + utiles + pie, clase="pagina-diario",
                jsonld=[seo.migas(S, m), seo.coleccion(S, "Actualidad Franquicias", ruta, desc, [(p["titulo"], p["url"]) for p in pubs[:20]])])
    return _pg(S, ruta, html, lastmod=principal["fecha"])


def categoria_pagina(S, clave):
    cat = CATEGORIAS[clave]
    ruta = f"/actualidad/{clave}/"
    m = [("Inicio", "/"), ("Actualidad", "/actualidad/"), (cat["nombre"], ruta)]
    lista = [p for p in S.publicadas if p["categoria"] == clave]
    if lista:
        contenido = f'<div class="rejilla-posts rejilla-posts--tres">{"".join(ui.tarjeta_post(S, p, nivel=2) for p in lista[:30])}</div>'
        if len(lista) > 30:
            contenido += f'<p class="mt"><a class="enlace-flecha" href="{S.url("/actualidad/archivo/")}">Ver las anteriores en el archivo {icono("flecha")}</a></p>'
    else:
        que = "noticia" if clave in DIARIO else cat["singular"].lower()
        contenido = (f'<div class="vacio vacio--visible"><p class="vacio-t">Todavía no hemos publicado nada en esta sección</p>'
                     f'<p>Mientras tanto, lee las últimas publicaciones o, si eres franquiciador y quieres contarnos algo, escríbenos.</p>'
                     f'<div class="vacio-acciones"><a class="btn btn-marca btn-sm" href="{S.url("/actualidad/")}">Ver toda la actualidad</a>'
                     f'<a class="btn btn-linea btn-sm" href="{S.url("/contacto/")}">Proponer una {que}</a></div></div>')
    cuerpo = (_cab_seccion(S, m, titulo=cat["nombre"], intro=cat["desc"], actual=clave, ia=any(p["ia"] for p in lista[:30]))
              + f'<section class="seccion seccion--diario"><div class="contenedor">{contenido}</div></section>'
              + (_lo_ultimo(S, lista) if len(lista) < 4 else ""))
    html = _doc(S, ruta=ruta, titulo=cat["titulo"], descripcion=f"{cat['desc']} Actualidad de la franquicia en España.",
                cuerpo=cuerpo, clase="pagina-diario", jsonld=[seo.migas(S, m)], noindex=not lista)
    return _pg(S, ruta, html, lastmod=lista[0]["fecha"] if lista else S.hoy, indexable=bool(lista))


def sin_confirmar_pagina(S):
    """Lo que se ha publicado sin confirmar y en qué quedó lo anterior."""
    ruta = "/actualidad/sin-confirmar/"
    m = [("Inicio", "/"), ("Actualidad", "/actualidad/"), ("Sin confirmar", ruta)]
    cortos = _breves_recientes(S, tope=20, sin_confirmar=True)
    cerrados = [p for p in S.publicadas if p["estado"] == "sin-confirmar" and p not in S.rumores][:12]
    bloques = ""
    if S.rumores or cortos:
        bloques += f'<div class="rejilla-posts rejilla-posts--tres">{"".join(ui.tarjeta_post(S, p, nivel=2) for p in S.rumores)}</div>' if S.rumores else ""
        bloques += (f'<div class="diario-breves diario-breves--ancho mt"><h2>En pocas palabras</h2><ul>{"".join(_breve(S, p, b) for p, b in cortos)}</ul></div>' if cortos else "")
    else:
        bloques = ('<div class="vacio vacio--visible"><p class="vacio-t">Ahora mismo no hay nada sin confirmar</p>'
                   '<p>Aquí aparecen las aperturas, los cierres, los movimientos y las inversiones de los que se habla y que todavía no son oficiales.</p>'
                   f'<div class="vacio-acciones"><a class="btn btn-marca btn-sm" href="{S.url("/actualidad/")}">Ver la portada</a></div></div>')
    cierre = _seccion(f'{ui.seccion_cab("En qué quedó", "Lo que publicamos sin confirmar y ya se ha resuelto, o lleva 60 días sin novedades.")}'
                      f'<div class="diario-columnas">{"".join(ui.titular(S, p) for p in cerrados)}</div>', "seccion--alt") if cerrados else ""
    intro = "Aperturas, cierres, movimientos e inversiones de los que se habla en el sector y que todavía no son oficiales. No los des por hechos: los seguimos y contamos en qué quedan."
    con = bool(S.rumores or cortos or cerrados)
    cuerpo = (_cab_seccion(S, m, titulo="Sin confirmar", intro=intro, actual="sin-confirmar", ia=any(p["ia"] for p in S.rumores))
              + f'<section class="seccion seccion--diario"><div class="contenedor">{bloques}</div></section>{cierre}'
              + (_lo_ultimo(S, S.rumores + cerrados) if len(S.rumores) < 4 else ""))
    html = _doc(S, ruta=ruta, titulo="Rumores de franquicias sin confirmar", cuerpo=cuerpo, clase="pagina-diario",
                descripcion="Aperturas, cierres, movimientos e inversiones de franquicias en España de los que se habla y que todavía no son oficiales.",
                jsonld=[seo.migas(S, m)], noindex=not con)
    return _pg(S, ruta, html, lastmod=S.rumores[0]["fecha"] if S.rumores else S.hoy, indexable=con)


def archivo_pagina(S):
    """Todo lo publicado, mes a mes."""
    ruta = "/actualidad/archivo/"
    m = [("Inicio", "/"), ("Actualidad", "/actualidad/"), ("Archivo", ruta)]
    meses = {}
    for p in S.publicadas:
        meses.setdefault((p["fecha"].year, p["fecha"].month), []).append(p)

    def fila(p):
        etq = ui.etiquetas_post(p)
        return (f'<li><time datetime="{p["fecha"].isoformat()}">{p["fecha"].day} {MESES_CORTOS[p["fecha"].month - 1]}</time>'
                f'<span class="archivo-t"><a href="{S.url(p["url"])}">{esc(p["titulo"])}</a>{etq}</span>'
                f'<span class="archivo-cat">{CATEGORIAS[p["categoria"]]["nombre"]}</span></li>')

    bloques = "".join(f'<section class="archivo-mes"><h2 id="{a}-{mes:02d}">{MESES[mes - 1].capitalize()} de {a}</h2><ul>{"".join(fila(p) for p in lista)}</ul></section>'
                      for (a, mes), lista in meses.items())
    cuerpo = (_cab_seccion(S, m, titulo="Archivo", intro=f"Todo lo publicado en Actualidad Franquicias, mes a mes: {miles(len(S.publicadas))} publicaciones.", actual="archivo",
                           ia=any(p["ia"] for p in S.publicadas))
              + f'<section class="seccion seccion--diario"><div class="contenedor archivo">{bloques}</div></section>')
    html = _doc(S, ruta=ruta, titulo="Archivo de noticias de franquicias", cuerpo=cuerpo, clase="pagina-diario",
                descripcion="Todas las noticias, guías, reportajes y rankings de Actualidad Franquicias, ordenados por mes.",
                jsonld=[seo.migas(S, m)], noindex=not S.publicadas)
    return _pg(S, ruta, html, lastmod=S.publicadas[0]["fecha"] if S.publicadas else S.hoy, indexable=bool(S.publicadas))


def _aviso_estado(S, p) -> str:
    """Recuadro que explica que una noticia no está confirmada o en qué quedó."""
    if p["estado"] != "sin-confirmar":
        return ""
    q = p["desenlace_post"]
    if q:
        clase, texto = diario.etiqueta(p)
        return (f'<div class="aviso-estado aviso-estado--{clase}"><p class="aviso-estado-t">{texto} el {fecha_larga(q["fecha"])}</p>'
                f'<p>Lo publicamos sin confirmar el {fecha_larga(p["fecha"])}. Así quedó: <a href="{S.url(q["url"])}">{esc(q["titulo"])}</a>.</p></div>')
    if p["caducado"]:
        return (f'<div class="aviso-estado aviso-estado--no"><p class="aviso-estado-t">No se confirmó</p>'
                f'<p>Lo publicamos sin confirmar el {fecha_larga(p["fecha"])} y, {diario.DIAS_RUMOR} días después, no nos consta que haya ocurrido.</p></div>')
    return ('<div class="aviso-estado aviso-estado--rumor"><p class="aviso-estado-t">Sin confirmar</p>'
            '<p>Es una información que circula y que no nos consta confirmada. No la des por hecha: puede cambiar o no llegar a ocurrir. Si se aclara, lo contaremos aquí.</p></div>')


def _fuentes(S, p) -> str:
    """Quién lo publicó antes. Solo si config.json lo permite: publicacion.mostrar_fuentes («nunca», «rumores» o «siempre»)."""
    modo = S.cfg.get("publicacion", {}).get("mostrar_fuentes", "nunca")
    if not p["fuentes"] or not (modo == "siempre" or (modo == "rumores" and p["estado"] == "sin-confirmar")):
        return ""
    enlaces = ", ".join(f'<a href="{esc(x["url"])}" target="_blank" rel="nofollow noopener">{esc(x.get("nombre") or "enlace")}</a>' for x in p["fuentes"][:4])
    return f'<p class="nota">Publicado antes en: {enlaces}.</p>'


def post_pagina(S, p):
    cat = CATEGORIAS[p["categoria"]]
    ruta = p["url"]
    m = [("Inicio", "/"), ("Actualidad", "/actualidad/"), (cat["nombre"], f"/actualidad/{p['categoria']}/"), (p["titulo"], ruta)]
    html_cuerpo, indice = _md(S, diario.con_enlaces(p))
    estado = _aviso_estado(S, p)
    breves = ""
    if p["breves"]:
        breves = (f'<section class="diario-breves diario-breves--ancho" id="breves" aria-labelledby="breves-t"><h2 id="breves-t">Breves del día</h2>'
                  f'<ul>{"".join(_breve(S, dict(p, fecha=S.hoy), b) for b in p["breves"])}</ul></section>')
    texto_ia = diario.AVISO_IA
    S.contenidos[p["slug"]] = (f"<p><em>{texto_ia}</em></p>" if p["ia"] else "") + estado + html_cuerpo + breves
    imagen = S.og.get(p["slug"], "/assets/img/og-por-defecto.png")
    share = ui.compartir(S, ruta, p["titulo"])
    toc = ""
    if len(indice) >= 3 and not p["claves"]:
        toc = '<nav class="indice" aria-label="En este artículo"><p class="indice-t">En este artículo</p><ol>' + "".join(
            f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in indice) + "</ol></nav>"
    claves = ""
    if p["claves"]:
        claves = ('<section class="claves" aria-labelledby="claves-t"><h2 class="claves-t" id="claves-t">Las claves</h2><ul>'
                  + "".join(f"<li>{esc(c)}</li>" for c in p["claves"]) + "</ul></section>")
    sector = S.sector[p["sector"]] if p["sector"] else (p["marcas"][0]["_sector"] if p["marcas"] else None)
    if p["marcas"]:
        marcas = p["marcas"][:3]
        if len(marcas) == 1:
            marcas = marcas + [f for f in sector["marcas"] if f not in marcas][:2]
            titulo_marcas = f"{esc(marcas[0]['nombre'])} y otras franquicias de {sector['corto'].lower()}"
        else:
            titulo_marcas = "Las marcas de esta noticia"
    elif sector and sector["marcas"]:
        marcas = sector["marcas"][:3]
        titulo_marcas = f"Franquicias de {sector['corto'].lower()} en el directorio"
    else:
        marcas = S.coleccion("condiciones")[:3]
        titulo_marcas = "Marcas con las condiciones a la vista"
    otros = posts_relacionados(S, p["sector"], excluir=p["slug"], n=3, marcas=p["marcas"], categoria=p["categoria"])
    patro = '<p class="aviso-patrocinado">Contenido patrocinado</p>' if p["patrocinado"] else ""
    clase, texto = diario.etiqueta(p)
    etq = f' <span class="etq etq--{clase}">{texto}</span>' if texto else ""
    ia = _aviso_ia(S, texto_ia) if p["ia"] else ""
    correccion = f'<p class="correccion"><strong>Corrección.</strong> {esc(p["correccion"])}</p>' if p["correccion"] else ""
    if sector and sector["marcas"]:
        t_ases = f"¿Estás valorando una franquicia de {esc(sector['corto'].lower())}?"
    else:
        t_ases = "¿Estás valorando una franquicia?"
    asesoria = ui.bloque_asesoria(S, origen="articulo", sector=p["sector"] or None, areas=False, clase="asesoria--compacta",
                                  titulo=t_ases, texto=f"{_consultora(S)}, consultora de franquicias, te ayuda a analizar la marca que te interesa antes de firmar.")
    # Si esta noticia aclara algo que se publicó sin confirmar, lo dice y enlaza
    anterior = next((x for x in S.publicadas if x["desenlace_post"] is p), None)
    viene_de = (f'<p class="nota">Lo publicamos sin confirmar el {fecha_larga(anterior["fecha"])}: <a href="{S.url(anterior["url"])}">{esc(anterior["titulo"])}</a>.</p>'
                if anterior else "")
    cuerpo = f'''<article class="articulo">
  <header class="articulo-cab"><div class="contenedor contenedor--texto">
    {ui.migas(S, m)}
    <p class="eyebrow"><a href="{S.url('/actualidad/' + p['categoria'] + '/')}">{cat['nombre']}</a>{etq}</p>
    {patro}
    <h1 class="articulo-titulo">{esc(p['titulo'])}</h1>
    <p class="articulo-entradilla">{esc(p['resumen'])}</p>
    <div class="articulo-meta"><span>{esc(p['autor'])}</span><time datetime="{seo.momento(p).isoformat()}">{fecha_larga(p['fecha'])}{f", {p['hora']}" if p["categoria"] in DIARIO or p["ia"] else ""}</time><span>{tiempo_lectura(p['cuerpo'])} min de lectura</span></div>
    {ia}
    {share}
  </div></header>
  <div class="contenedor contenedor--texto">
    {estado}{correccion}
    <div class="articulo-portada">{ui.cubierta(S, p, diferida=False)}</div>
    {claves}{toc}
    <div class="prosa">{html_cuerpo}</div>
    {viene_de}{_fuentes(S, p)}
    {breves}
    <div class="articulo-pie"><p class="nota">¿Has visto un error o quieres aclarar algo? <a href="{S.url('/contacto/')}">Escríbenos</a>.</p>{share}</div>
    <aside class="articulo-cta"><div><p class="articulo-cta-t">¿Buscas franquicia?</p><p>El asistente te propone marcas según tu inversión, tu provincia y tu perfil.</p></div><a class="btn btn-senal" href="{S.url('/asistente/')}">Probar el asistente</a></aside>
  </div>
</article>
<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab(titulo_marcas)}{ui.rejilla(S, marcas)}</div></section>
{_seccion(asesoria)}
<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Sigue leyendo", "", ("Toda la actualidad", S.url("/actualidad/")))}<div class="rejilla-posts rejilla-posts--tres">{"".join(ui.tarjeta_post(S, x) for x in otros)}</div></div></section>'''
    # Lo que no llegó a confirmarse se puede visitar, pero sale de los buscadores
    html = _doc(S, ruta=ruta, titulo=p["titulo"], titulo_seo=p["titulo_seo"] or None, descripcion=p["resumen"], cuerpo=cuerpo, imagen=imagen,
                tipo_og="article", publicado=seo.momento(p).isoformat(), modificado=seo.cambio(p).isoformat(), clase="pagina-articulo",
                datos_pagina={"tipo": "articulo", "categoria": p["categoria"]}, noindex=p["caducado"],
                jsonld=[seo.migas(S, m), seo.articulo(S, p, imagen)])
    return _pg(S, ruta, html, lastmod=seo.cambio(p).date(), indexable=not p["caducado"])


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
                                 intro=f"Con los datos de las {miles(len(F))} marcas del directorio, revisados {_consulta(S)}. Cada lista incluye solo las marcas de las que tenemos ese dato.",
                                 extra=f'<ul class="chips chips--enlaces chips--claro">{nav}</ul>')
              + f'<section class="seccion"><div class="contenedor rankings">{secciones}'
              + '<p class="nota">Cifras orientativas. Pide siempre la información precontractual antes de decidir.</p></div></section>'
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
        ("documento", "Un diario del sector", "Cada mañana publicamos noticias, guías y análisis que atraen a quien está decidiendo dónde invertir."),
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
        # Sin la dirección: el buzón se fija en el programa de envío, que se publica aparte de la web
        envio = ("Al pulsar el botón de envío de un formulario, lo que has escrito nos llega por correo electrónico. "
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
    for t in S.tipos_por_marcas:
        desde = f" · desde {euros(t['inv_min'])}" if t["inv_min"] is not None else ""
        items.append({"t": "Tipo de negocio", "n": t["titulo"], "u": S.url(t["url"]), "d": f"{len(t['marcas'])} marcas{desde}",
                      "k": f"{t['corto']} {t['nombre']} " + " ".join(f"{sub} {sinonimos_sub(sub)}" for _, sub in t["incluye"])})
    for p in S.provincias:
        items.append({"t": "Provincia", "n": f"Franquicias en {p['nombre']}", "u": S.url(f"/franquicias-en/{p['id']}/"),
                      "d": p["comunidad"], "k": p["comunidad"]})
    for p in S.publicadas:
        items.append({"t": "Publicación", "n": p["titulo"], "u": S.url(p["url"]),
                      "d": " · ".join(x for x in (CATEGORIAS[p["categoria"]]["singular"], fecha_corta(p["fecha"]), diario.etiqueta(p)[1]) if x),
                      "k": p["resumen"]})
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
    paginas += [tipo_pagina(S, t) for t in S.tipos]
    paginas += [ficha_pagina(S, f) for f in S.franquicias]
    paginas += [coleccion_pagina(S, c) for c in COLECCIONES]
    paginas += [inversion_pagina(S, r) for r in RANGOS]
    paginas += [provincias_indice(S)] + [provincia_pagina(S, p) for p in S.provincias]
    paginas += [post_pagina(S, p) for p in S.publicadas]
    paginas += [actualidad_indice(S)] + [categoria_pagina(S, k) for k in CATEGORIAS]
    paginas += [sin_confirmar_pagina(S), archivo_pagina(S)]
    paginas += [rankings_pagina(S), guia_pagina(S), faq_pagina(S), asistente_pagina(S), comparador_pagina(S),
                calculadora_pagina(S), asesoramiento_pagina(S), anunciate_pagina(S), registra_pagina(S), contacto_pagina(S),
                buscar_pagina(S), pagina_404(S)]
    paginas += [pagina_md(S, "quienes-somos", "/quienes-somos/"),
                pagina_md(S, "politica-editorial", "/politica-editorial/"),
                pagina_md(S, "aviso-legal", "/aviso-legal/", indexable=False),
                pagina_md(S, "politica-de-privacidad", "/politica-de-privacidad/", indexable=False),
                pagina_md(S, "politica-de-cookies", "/politica-de-cookies/", indexable=False)]
    return paginas
