"""Plantillas de página. Cada función devuelve un dict con ruta, html, fecha y si se indexa."""
from __future__ import annotations

import datetime as dt
import json
from urllib.parse import quote

from . import seo, ui
from .base import DIAS, esc, euros, fecha_corta, fecha_larga, miles, minuscula, normalizar, porcentaje, tiempo_lectura
from .md import markdown
from .sitio import CATEGORIAS, COLECCIONES, PASOS_UNIRSE, PERFILES, RANGOS
from .ui import dato, icono

ORDENES = [("relevancia", "Más datos publicados"), ("inversion-asc", "Menor inversión"), ("inversion-desc", "Mayor inversión"),
           ("establecimientos", "Más locales"), ("nombre", "Nombre (A-Z)")]


def _consulta(S) -> str:
    """Cuándo se consultaron las webs: «el 3 de diciembre de 2026» o «entre el 2 y el 3 de diciembre de 2026»."""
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


def _md(S, texto):
    def bloque(nombre, params):
        return bloque_franquicias(S, params) if nombre == "franquicias" else ""
    return markdown(texto, url=S.url, bloque=bloque)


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
        # Un ranking por locales, canon o royalty solo incluye a las marcas que publican ese dato
        lista = [f for f in lista if f[campo] is not None]
    con_dato = sorted([f for f in lista if f[campo] is not None], key=lambda f: f[campo], reverse=desc)
    sin_dato = sorted([f for f in lista if f[campo] is None], key=lambda f: normalizar(f["nombre"]))
    lista = con_dato + sin_dato
    if params.get("limite"):
        lista = lista[:int(params["limite"])]
    if not lista:
        return ('<p class="nota">Todavía no hay marcas en el directorio que cumplan este criterio. '
                'Las iremos incorporando a medida que publiquen sus condiciones.</p>')
    columnas = {"inversion": ("sector", "inversion", "canon", "royalty"),
                "establecimientos": ("sector", "establecimientos", "inversion"),
                "canon": ("sector", "canon", "royalty", "inversion"),
                "royalty": ("sector", "royalty", "canon", "inversion")}[orden]
    barra = {"inversion": "inversion", "establecimientos": "establecimientos"}.get(orden)
    return (f'<figure class="figura-ranking">{ui.tabla_ranking(S, lista, columnas, barra=barra)}'
            f'<figcaption>Datos de la web oficial de cada marca, consultados {_consulta(S)}. '
            '«No publicado» indica que la marca no da ese dato en su web.</figcaption></figure>')


# ── Bloques reutilizables ────────────────────────────────────────────────

def buscador(S, pref) -> str:
    return f'''<form class="buscador" action="{S.url('/franquicias/')}" method="get" data-buscador>
  <div class="buscador-campo"><label for="{pref}-sector">Sector</label><select id="{pref}-sector" name="sector" data-sector-select><option value="">Todos los sectores</option>{ui.opciones_sectores(S, solo_con_marcas=True)}</select></div>
  <div class="buscador-campo"><label for="{pref}-sub">Subsector</label><select id="{pref}-sub" name="subsector" data-subsector-select><option value="">Todos los subsectores</option></select></div>
  <div class="buscador-campo"><label for="{pref}-inv">Inversión</label><select id="{pref}-inv" name="inversion"><option value="">Cualquier inversión</option>{ui.opciones_rangos()}</select></div>
  <button class="btn btn-senal buscador-boton" type="submit">{icono('buscar')}<span>Buscar</span></button>
</form>'''


def listado(S, lista, *, pref="ls", sector_fijo=None) -> str:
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
    n = len(lista)
    return f'''<div class="listado" data-listado>
  <form class="filtros" data-filtros aria-label="Filtrar franquicias">
    {campo_sector}
    <div class="filtro"><label for="{pref}-sub">Subsector</label><select id="{pref}-sub" name="subsector" {attr_sub}><option value="">Todos</option>{subs}</select></div>
    <div class="filtro"><label for="{pref}-inv">Inversión</label><select id="{pref}-inv" name="inversion"><option value="">Cualquiera</option>{ui.opciones_rangos()}</select></div>
    <div class="filtro"><label for="{pref}-perfil">Perfil</label><select id="{pref}-perfil" name="perfil"><option value="">Todos</option>{perfiles}</select></div>
    <div class="filtro filtro--q"><label for="{pref}-q">Marca</label><input id="{pref}-q" name="q" type="search" placeholder="Busca por nombre" autocomplete="off"></div>
    <div class="filtro"><label for="{pref}-orden">Ordenar por</label><select id="{pref}-orden" name="orden">{ordenes}</select></div>
  </form>
  <div class="listado-barra"><p class="listado-conteo" data-conteo aria-live="polite"><strong>{n}</strong> {'franquicia' if n == 1 else 'franquicias'}</p><button class="btn-texto" type="button" data-limpiar hidden>Quitar filtros</button></div>
  <div class="rejilla rejilla--tarjetas" data-rejilla>{"".join(ui.tarjeta(S, f) for f in lista)}</div>
  <div class="vacio" data-vacio hidden><p class="vacio-t">Ninguna franquicia cumple todos los filtros</p><p>Prueba con otro rango de inversión o quita algún filtro.</p><button class="btn btn-linea btn-sm" type="button" data-limpiar>Quitar filtros</button></div>
</div>'''


def pasos_unirse() -> str:
    items = "".join(f'<li><p class="paso-t">{t}</p><p>{d}</p></li>' for t, d in PASOS_UNIRSE)
    return f'<ol class="pasos">{items}</ol>'


def caja_lead_sector(S, s, pref="sec") -> str:
    return f'''<div class="caja-lead">
  <p class="eyebrow">Sin compromiso</p>
  <h2 class="caja-lead-titulo">Recibe información de franquicias de {esc(s['corto'].lower())}</h2>
  <p class="caja-lead-sub">Te enviamos las marcas del sector que encajan con tu zona e inversión.</p>
  {ui.formulario_lead(S, pref=pref, tipo="sector", sector=s["id"], subsectores=s["subsectores"], llamada=False, boton="Quiero recibir información")}
</div>'''


def posts_relacionados(S, sector=None, excluir=None, n=3) -> list:
    lista = [p for p in S.publicadas if p["slug"] != excluir]
    del_sector = [p for p in lista if sector and p["sector"] == sector]
    resto = [p for p in lista if p not in del_sector]
    return (del_sector + resto)[:n]


# ── Portada ──────────────────────────────────────────────────────────────

def inicio(S):
    F = S.franquicias
    con_marcas = sum(1 for s in S.sectores if s["marcas"])
    atajos = [("Hasta 60.000 €", "/franquicias-baratas/"), ("Sin canon de entrada", "/franquicias-sin-canon/"),
              ("Condiciones a la vista", "/franquicias-con-condiciones-publicadas/"), ("Por provincia", "/franquicias-por-provincias/")]
    atajos_html = "".join(f'<li><a href="{S.url(r)}">{t}</a></li>' for t, r in atajos)
    hero = f'''<section class="hero">
  <div class="contenedor hero-in">
    <div class="hero-texto">
      <p class="hero-datos"><span><strong>{len(F)}</strong> franquicias</span><span><strong>{con_marcas}</strong> sectores</span><span><strong>52</strong> provincias</span></p>
      <h1 class="hero-titulo">Encuentra la franquicia que encaja con tu inversión</h1>
      <p class="hero-sub">Compara marcas con los mismos datos, tomados de sus webs oficiales y con la fuente a la vista. Gratis y sin registrarte.</p>
      {buscador(S, "h")}
      <ul class="hero-atajos" aria-label="Búsquedas rápidas">{atajos_html}</ul>
    </div>
    <figure class="hero-mapa">
      {ui.mapa(S, modo="hero")}
      <figcaption><span class="leyenda-punto" aria-hidden="true"></span><span><strong>{len(F)}</strong> fichas con la fuente oficial de cada dato, con webs consultadas {_consulta(S)}</span></figcaption>
    </figure>
  </div>
</section>'''

    colecciones = "".join(
        f'<a class="coleccion" href="{S.url(c["ruta"])}"><span class="coleccion-num">{len(S.coleccion(c["id"]))}</span>'
        f'<span class="coleccion-t">{c["titulo"]}</span><span class="coleccion-d">{c["lema"]}</span>'
        f'{icono("flecha", "ico coleccion-flecha")}</a>' for c in COLECCIONES)
    sec_colecciones = f'''<section class="seccion">
  <div class="contenedor">
    {ui.seccion_cab("Empieza por lo que más te importa", "Listas elaboradas con los datos del directorio. Cada una explica su criterio.", ("Ver todas las franquicias", S.url("/franquicias/")))}
    <div class="colecciones">{colecciones}</div>
  </div>
</section>'''

    publican = [("La inversión", lambda f: f["inversion"] is not None),
                ("El canon de entrada", lambda f: f["_canon_txt"] is not None),
                ("El royalty", lambda f: f["royalty"] is not None),
                ("La superficie del local", lambda f: f["superficie"] is not None),
                ("El tamaño de su red", lambda f: f["_red_corta"] is not None),
                ("La duración del contrato", lambda f: f["duracion"] is not None)]
    total = len(F) or 1
    filas = "".join(
        f'<li><div class="exp-fila"><span class="exp-nombre">{t}<small>{k} de {len(F)} marcas</small></span>'
        f'<span class="exp-barra" style="--v:{k / total:.3f}"><span></span></span><span class="exp-num">{round(k / total * 100)} %</span></div></li>'
        for t, k in ((t, sum(1 for f in F if cond(f))) for t, cond in publican))
    sec_metodo = f'''<section class="seccion seccion--oscura">
  <div class="contenedor exp-in">
    <div class="exp-texto">
      <p class="eyebrow">Cómo hacemos las fichas</p>
      <h2>Datos de las webs oficiales, con la fuente a la vista</h2>
      <p>Cada ficha resume con nuestras palabras lo que la marca publica en su web oficial, con el enlace y la fecha de consulta. Si un dato no aparece, lo marcamos como «No publicado» en lugar de estimarlo. A la derecha, cuántas marcas del directorio publican cada dato.</p>
      <a class="btn btn-claro" href="{S.url('/quienes-somos/')}">Cómo trabajamos</a>
    </div>
    <ol class="exp-lista" aria-label="Datos que publican las marcas en su web">{filas}</ol>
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
  <span class="rango-n"><strong>{len(lista)}</strong> franquicias</span>
  <span class="tira" aria-hidden="true">{puntos}</span>
  <span class="tira-escala" aria-hidden="true"><span>{euros(lo)}</span><span>{euros(hi)}</span></span>
  <span class="rango-cta">Ver franquicias {icono('flecha')}</span>
</a>''')
    sec_inversion = f'''<section class="seccion seccion--alt">
  <div class="contenedor">
    {ui.seccion_cab("¿Cuánto quieres invertir?", "Cada punto es una marca del directorio colocada según la inversión inicial que publica. Las que no la publican no aparecen aquí.")}
    <div class="rangos">{"".join(rangos)}</div>
  </div>
</section>'''

    sectores = "".join(ui.tile_sector(S, s) for s in sorted(S.sectores, key=lambda x: (-len(x["marcas"]), x["nombre"])))
    sec_sectores = f'''<section class="seccion">
  <div class="contenedor">
    {ui.seccion_cab("Elige el sector que más encaja contigo", f"{len(S.sectores)} sectores. El código de tres letras te acompaña en fichas, rankings y publicaciones.")}
    <div class="rejilla-sectores">{sectores}</div>
  </div>
</section>'''

    destacadas = S.coleccion("condiciones")
    sec_destacadas = f'''<section class="seccion seccion--alt">
  <div class="contenedor">
    {ui.seccion_cab("Condiciones a la vista", "Marcas que publican en su web la inversión, el canon de entrada y el royalty.", ("Ver la lista", S.url("/franquicias-con-condiciones-publicadas/")))}
    <div class="carrusel" data-carrusel>
      <div class="carrusel-pista" data-carrusel-pista tabindex="0" role="region" aria-label="Marcas que publican sus condiciones">{"".join(ui.tarjeta(S, f) for f in destacadas)}</div>
      <div class="carrusel-ctrl"><button class="icono-boton" type="button" data-carrusel-prev aria-label="Ver anteriores">{icono('izquierda')}</button><button class="icono-boton" type="button" data-carrusel-next aria-label="Ver siguientes">{icono('derecha')}</button></div>
    </div>
  </div>
</section>'''

    radios = "".join(
        f'<label class="opcion-seg"><input type="radio" name="perfil" value="{k}"{" checked" if k == "autoempleo" else ""}><span>{v["nombre"]}</span></label>'
        for k, v in PERFILES.items())
    sec_pasos = f'''<section class="seccion" id="encuentra">
  <div class="contenedor pasos-in">
    <div class="pasos-texto">
      <p class="eyebrow">Asistente en cinco preguntas</p>
      <h2>Encuentra tu franquicia ideal en 5 pasos</h2>
      <p>Responde y te proponemos las marcas del directorio que mejor encajan contigo, con el motivo de cada recomendación. Sin registrarte.</p>
      <ul class="lista-check">
        <li>Descarta las marcas que excluyen tu provincia</li>
        <li>Un porcentaje de encaje y los motivos de cada propuesta</li>
        <li>Compara las finalistas dato a dato</li>
      </ul>
    </div>
    <form class="pasos-form" action="{S.url('/asistente/')}" method="get">
      <div class="campo"><label for="p-inv"><span class="paso-n">1</span>¿Cuánto quieres invertir?</label><select id="p-inv" name="inversion"><option value="">Aún no lo sé</option>{ui.opciones_rangos()}</select></div>
      <div class="campo"><label for="p-prov"><span class="paso-n">2</span>¿Dónde te gustaría abrir?</label><select id="p-prov" name="provincia"><option value="">Cualquier provincia</option>{ui.opciones_provincias(S)}</select></div>
      <fieldset class="campo"><legend><span class="paso-n">3</span>¿Qué perfil encaja contigo?</legend><div class="segmentado">{radios}</div></fieldset>
      <div class="campo"><label for="p-sector"><span class="paso-n">4</span>¿Qué sector te interesa?</label><select id="p-sector" name="sector" data-sector-select><option value="">Cualquier sector</option>{ui.opciones_sectores(S, solo_con_marcas=True)}</select></div>
      <div class="campo"><label for="p-sub"><span class="paso-n">5</span>¿Algún subsector?</label><select id="p-sub" name="subsector" data-subsector-select><option value="">Cualquier subsector</option></select></div>
      <button class="btn btn-senal btn-bloque" type="submit">Ver mi selección {icono('flecha')}</button>
    </form>
  </div>
</section>'''

    herramientas = [
        ("/asistente/", "brujula", "Asistente", "Te propone marcas según tu inversión, tu provincia y tu perfil, y te explica por qué."),
        ("/comparador/", "columnas", "Comparador", "Enfrenta hasta tres franquicias dato a dato: inversión, cuotas, local y red."),
        ("/calculadora-de-rentabilidad/", "calculadora", "Calculadora", "Estima el beneficio mensual y el plazo de recuperación con tus propias cifras."),
    ]
    herr = "".join(f'<a class="herramienta" href="{S.url(r)}">{icono(i, "ico herramienta-ico")}<span class="herramienta-t">{t}</span><span class="herramienta-d">{d}</span><span class="enlace-flecha">Abrir {icono("flecha")}</span></a>'
                   for r, i, t, d in herramientas)
    sec_herr = f'''<section class="seccion seccion--alt">
  <div class="contenedor">
    {ui.seccion_cab("Herramientas para decidir con datos")}
    <div class="herramientas">{herr}</div>
  </div>
</section>'''

    recientes = S.publicadas[:4]
    cats = "".join(f'<li><a class="chip" href="{S.url("/actualidad/" + k + "/")}">{v["nombre"]}</a></li>' for k, v in CATEGORIAS.items())
    if recientes:
        principal = ui.tarjeta_post(S, recientes[0], grande=True)
        otras = "".join(ui.tarjeta_post(S, p) for p in recientes[1:])
        actualidad = f'<div class="actualidad"><div class="actualidad-principal">{principal}</div><div class="actualidad-lista">{otras}</div></div>'
    else:
        actualidad = '<p class="nota">Muy pronto publicaremos las primeras noticias.</p>'
    sec_actualidad = f'''<section class="seccion">
  <div class="contenedor">
    {ui.seccion_cab("Noticias de franquicias, cada día", f"Una publicación nueva cada mañana: noticias, guías, análisis de sectores y rankings con datos. Actualizado el {fecha_larga(S.hoy)}.", ("Todas las noticias", S.url("/actualidad/")))}
    {actualidad}
    <ul class="chips chips--enlaces chips--centro">{cats}</ul>
  </div>
</section>'''

    sec_marcas = f'''<section class="seccion seccion--marca">
  <div class="contenedor marcas-in">
    <div>
      <p class="eyebrow">Para franquiciadores</p>
      <h2>¿Tienes una franquicia? Encuentra a tus próximos franquiciados</h2>
      <p>Ficha completa con datos comparables, solicitudes con inversión y zona, reuniones agendadas con tu director de expansión e informes cada mes.</p>
    </div>
    <div class="marcas-cta">
      <a class="btn btn-senal" href="{S.url('/anunciate/')}">Ver planes</a>
      <a class="btn btn-claro" href="{S.url('/registra-tu-franquicia/')}">Registrar mi marca</a>
    </div>
  </div>
</section>'''

    def mini(titulo, lista, valor):
        lis = "".join(f'<li><a href="{S.url(f["_url"])}">{esc(f["nombre"])}</a><span>{valor(f)}</span></li>' for f in lista)
        return f'<div class="mini-ranking"><h3>{titulo}</h3><ol>{lis}</ol></div>'

    con_red = sorted([f for f in F if f["establecimientos"] is not None], key=lambda f: -f["establecimientos"])
    con_inv = sorted([f for f in F if f["inversion"] is not None], key=lambda f: f["inversion"])
    con_canon = sorted([f for f in F if f["canon_entrada"] is not None], key=lambda f: (f["canon_entrada"], normalizar(f["nombre"])))
    sec_rankings = f'''<section class="seccion seccion--alt">
  <div class="contenedor">
    {ui.seccion_cab("Rankings de franquicias", "Con los datos que publica cada marca en su web. Solo entran las que publican el dato.", ("Ver los rankings completos", S.url("/rankings/")))}
    <div class="mini-rankings">
      {mini("Redes más grandes", con_red[:5], lambda f: esc(f["_red_corta"]))}
      {mini("Menor inversión", con_inv[:5], lambda f: euros(f["inversion"]))}
      {mini("Menor canon de entrada", con_canon[:5], lambda f: esc(f["_canon_corto"]))}
    </div>
  </div>
</section>'''

    perfiles = "".join(
        f'''<a class="perfil" href="{S.url('/franquicias/?perfil=' + k)}"><span class="perfil-n">{len(S.por_perfil(k))} franquicias</span><span class="perfil-t">{v['titulo']}</span><span class="perfil-d">{v['texto']}</span><span class="perfil-cta">Ver franquicias {icono('flecha')}</span></a>'''
        for k, v in PERFILES.items())
    sec_perfiles = f'''<section class="seccion">
  <div class="contenedor">
    {ui.seccion_cab("¿Qué tipo de franquicia buscas?", "Orientación de la redacción según el modelo y la inversión de cada marca. Confírmala con la marca.")}
    <div class="perfiles">{perfiles}</div>
    <p class="nota nota--centro">¿No sabes cuál es tu perfil? Lee la guía <a href="{S.url('/actualidad/perfil-de-franquiciado/')}">Autoempleo, inversor o multifranquicia</a> o <a href="{S.url('/contacto/')}">escríbenos</a>.</p>
  </div>
</section>'''

    faqs = "".join(f'<details class="faq"><summary>{esc(x["p"])}</summary><p>{esc(x["r"])}</p></details>' for x in S.faqs[:8])
    sec_faq = f'''<section class="seccion seccion--alt">
  <div class="contenedor faq-in">
    <div>{ui.seccion_cab("Resolvemos tus dudas", "Lo que más nos preguntan quienes buscan su primera franquicia.", ("Todas las preguntas", S.url("/preguntas-frecuentes/")))}</div>
    <div class="faqs">{faqs}</div>
  </div>
</section>'''

    c = S.cfg["contacto"]
    sec_contacto = f'''<section class="seccion">
  <div class="contenedor">
    {ui.seccion_cab("Hablemos", c["horario"] + ".")}
    <div class="contactos">
      <div class="contacto-caja"><p class="contacto-t">Si buscas franquicia</p>{ui.linea_contacto('correo', c['email'])}{ui.linea_contacto('telefono', c.get('telefono'))}</div>
      <div class="contacto-caja"><p class="contacto-t">Si eres franquiciador</p>{ui.linea_contacto('correo', c['email_marcas'])}<p><a class="enlace-flecha" href="{S.url('/anunciate/')}">Ver planes {icono('flecha')}</a></p></div>
      <div class="contacto-caja"><p class="contacto-t">Prensa y comunicación</p>{ui.linea_contacto('correo', c['email_prensa'])}{ui.linea_contacto('pin', c.get('direccion'))}</div>
    </div>
  </div>
</section>'''

    cuerpo = (hero + sec_colecciones + sec_metodo + sec_inversion + sec_sectores + sec_destacadas + sec_pasos
              + sec_herr + sec_actualidad + sec_marcas + sec_rankings + sec_perfiles + sec_faq + ui.newsletter(S) + sec_contacto)
    html = _doc(S, ruta="/", titulo=S.nombre, titulo_seo=f"{S.nombre}: directorio de franquicias en España",
                descripcion=S.cfg["descripcion"], cuerpo=cuerpo, clase="pagina-inicio",
                jsonld=[seo.organizacion(S), seo.sitio_web(S), seo.faq(S, S.faqs[:8])])
    return _pg(S, "/", html)


# ── Directorio y listados ────────────────────────────────────────────────

def directorio(S):
    ruta = "/franquicias/"
    m = [("Inicio", "/"), ("Franquicias", ruta)]
    tiles = "".join(ui.tile_sector(S, s) for s in sorted(S.sectores, key=lambda x: x["nombre"]))
    cuerpo = (ui.cabecera_pagina(S, titulo="Todas las franquicias", eyebrow="Directorio", ruta_migas=m,
                                 intro=f"{len(S.franquicias)} marcas con los datos que publican en su web oficial y la fuente de cada uno. Filtra por sector, inversión o perfil y pulsa «Añadir» en las que te interesen para compararlas.")
              + f'<section class="seccion seccion--listado"><div class="contenedor">{listado(S, S.franquicias, pref="dir")}</div></section>'
              + f'<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Explora por sector")}<div class="rejilla-sectores">{tiles}</div></div></section>')
    html = _doc(S, ruta=ruta, titulo="Directorio de franquicias en España",
                descripcion=f"Directorio con {len(S.franquicias)} franquicias en España: inversión, canon, royalty y requisitos según la web oficial de cada marca, con la fuente enlazada.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m), seo.lista(S, "Directorio de franquicias", S.franquicias)])
    return _pg(S, ruta, html)


def sector_pagina(S, s):
    ruta = s["url"]
    marcas = s["marcas"]
    n = len(marcas)
    titulo = titulo_sector(s)
    m = [("Inicio", "/"), ("Franquicias", "/franquicias/"), (s["nombre"], ruta)]
    inversiones = [f["inversion"] for f in marcas if f["inversion"] is not None]
    minima = min(inversiones) if inversiones else None
    datos = (f'<dl class="pcab-datos"><div><dt>Marcas</dt><dd>{n}</dd></div>'
             f'<div><dt>Inversión desde</dt><dd>{euros(minima) if minima is not None else "—"}</dd></div>'
             f'<div><dt>Publican su inversión</dt><dd>{f"{len(inversiones)} de {n}" if n else "—"}</dd></div></dl>')
    extra = f'<div class="pcab-sector"><span class="sector-cod sector-cod--grande" aria-hidden="true">{s["codigo"]}</span>{datos}</div>'
    cab = ui.cabecera_pagina(S, titulo=titulo, eyebrow="Sector", intro=esc(s["intro"]), ruta_migas=m, extra=extra, clase="pcab--sector")
    if n:
        conteo = {}
        for f in marcas:
            conteo[f["_sub_slug"]] = conteo.get(f["_sub_slug"], 0) + 1
        chips = "".join(f'<li><button class="chip" type="button" data-chip-sub="{x["slug"]}" aria-pressed="false">{esc(x["nombre"])} <span>{conteo[x["slug"]]}</span></button></li>'
                        for x in s["subs"] if x["slug"] in conteo)
        chips_html = f'<ul class="chips chips--filtro" aria-label="Subsectores">{chips}</ul>' if len(conteo) > 1 else ""
        bloque = chips_html + listado(S, marcas, pref="sec-l", sector_fijo=s)
    else:
        bloque = (f'<div class="vacio vacio--visible"><p class="vacio-t">Aún no hay marcas de {esc(s["corto"].lower())} en el directorio</p>'
                  f'<p>Déjanos tus datos y te avisaremos en cuanto se incorpore la primera. Si eres franquiciador de este sector, puedes ser el primero en aparecer.</p>'
                  f'<a class="btn btn-senal btn-sm" href="{S.url("/registra-tu-franquicia/")}">Registrar mi franquicia</a></div>')
    claves = "".join(f"<li>{esc(c)}</li>" for c in s["claves"])
    relacionados = posts_relacionados(S, s["id"], n=2)
    posts_html = "".join(ui.tarjeta_post(S, p) for p in relacionados)
    otros = "".join(f'<li><a class="chip" href="{S.url(x["url"])}">{esc(x["nombre"])}</a></li>' for x in sorted(S.sectores, key=lambda y: y["nombre"]) if x["id"] != s["id"])
    cuerpo = f'''{cab}
<section class="seccion seccion--listado"><div class="contenedor">{bloque}</div></section>
<section class="seccion seccion--alt"><div class="contenedor dos-col">
  <div><h2>Claves del sector</h2><ul class="lista-check">{claves}</ul><h2 class="mt">Lecturas recomendadas</h2><div class="posts-mini">{posts_html}</div></div>
  <div><h2>Cómo unirte a una franquicia en 5 pasos</h2>{pasos_unirse()}</div>
</div></section>
<section class="seccion"><div class="contenedor dos-col dos-col--lead">
  <div><p class="eyebrow">{s['codigo']} · {esc(s['nombre'])}</p><h2>¿Te interesa este sector?</h2><p>Cuéntanos tu zona y qué tipo de negocio buscas. Te enviaremos las marcas que encajen, incluidas las que se incorporen al directorio más adelante.</p></div>
  {caja_lead_sector(S, s)}
</div></section>
<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Otros sectores")}<ul class="chips chips--enlaces">{otros}</ul></div></section>'''
    if n:
        desc = (f"{titulo} en España: {n} {'marca' if n == 1 else 'marcas'}"
                + (f" con inversión desde {euros(minima)}" if minima is not None else "")
                + ". Compara inversión, canon y royalty con los datos de sus webs oficiales.")
    else:
        desc = f"{titulo}: claves del sector, cómo elegir marca y aviso de nuevas franquicias en el directorio."
    jsonld = [seo.migas(S, m)] + ([seo.lista(S, titulo, marcas)] if n else [])
    html = _doc(S, ruta=ruta, titulo=titulo, descripcion=desc, cuerpo=cuerpo, jsonld=jsonld)
    return _pg(S, ruta, html, indexable=bool(n))


def coleccion_pagina(S, c):
    lista = S.coleccion(c["id"])
    m = [("Inicio", "/"), ("Dónde invertir", "/franquicias/"), (c["titulo"], c["ruta"])]
    extra = f'<details class="criterio"><summary>Cómo hacemos esta lista</summary><p>{esc(c["criterio"])}</p></details>'
    otras = "".join(f'<li><a class="chip" href="{S.url(x["ruta"])}">{x["titulo"]}</a></li>' for x in COLECCIONES if x["id"] != c["id"])
    cuerpo = (ui.cabecera_pagina(S, titulo=c["h1"], eyebrow="Dónde invertir", intro=esc(c["intro"]), ruta_migas=m, extra=extra)
              + f'<section class="seccion seccion--listado"><div class="contenedor">{listado(S, lista, pref="col")}</div></section>'
              + f'<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Otras listas")}<ul class="chips chips--enlaces">{otras}</ul></div></section>')
    html = _doc(S, ruta=c["ruta"], titulo=c["h1"],
                descripcion=f"{c['intro']} {len(lista)} marcas con los datos de sus webs oficiales.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m), seo.lista(S, c["h1"], lista)])
    return _pg(S, c["ruta"], html)


def inversion_pagina(S, r):
    ruta = f"/franquicias-por-inversion/{r['id']}/"
    lista = S.por_rango(r["id"])
    titulo = f"Franquicias con inversión {r['nombre'][0].lower() + r['nombre'][1:]}"
    m = [("Inicio", "/"), ("Franquicias", "/franquicias/"), (r["nombre"], ruta)]
    otras = "".join(f'<li><a class="chip" href="{S.url("/franquicias-por-inversion/" + x["id"] + "/")}">{x["nombre"]}</a></li>' for x in RANGOS if x["id"] != r["id"])
    intro = (f"{len(lista)} franquicias cuya inversión inicial publicada está en este rango, ordenadas de menor a mayor. "
             "Las marcas que no publican su inversión no aparecen. Recuerda sumar el alquiler, las fianzas y un colchón de tesorería para los primeros meses.")
    cuerpo = (ui.cabecera_pagina(S, titulo=titulo, eyebrow="Por inversión", intro=intro, ruta_migas=m)
              + f'<section class="seccion seccion--listado"><div class="contenedor">{listado(S, lista, pref="inv")}</div></section>'
              + f'<section class="seccion seccion--alt"><div class="contenedor">{ui.seccion_cab("Otros rangos de inversión")}<ul class="chips chips--enlaces">{otras}</ul></div></section>')
    html = _doc(S, ruta=ruta, titulo=titulo, descripcion=f"{titulo}: {len(lista)} marcas con inversión, canon y royalty según sus webs oficiales.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m), seo.lista(S, titulo, lista)])
    return _pg(S, ruta, html)


def provincias_indice(S):
    ruta = "/franquicias-por-provincias/"
    m = [("Inicio", "/"), ("Franquicias por provincias", ruta)]
    comunidades = {}
    for p in sorted(S.provincias, key=lambda x: x["nombre"]):
        comunidades.setdefault(p["comunidad"], []).append(p)
    bloques = []
    for com in sorted(comunidades):
        lis = "".join(f'<li><a href="{S.url("/franquicias-en/" + p["id"] + "/")}">{esc(p["nombre"])}</a><span>{len(S.en_provincia(p["id"]))}</span></li>'
                      for p in comunidades[com])
        bloques.append(f'<div class="comunidad"><h2>{esc(com)}</h2><ul>{lis}</ul></div>')
    cuerpo = (ui.cabecera_pagina(S, titulo="Franquicias por provincias", eyebrow="Expansión", ruta_migas=m,
                                 intro="Elige tu provincia para ver qué marcas del directorio no la excluyen. Pocas marcas publican sus zonas de expansión, así que confirma siempre con cada una si hay zona disponible.")
              + f'''<section class="seccion"><div class="contenedor provincias-in">
  <figure class="mapa-caja">{ui.mapa(S, modo="indice", enlaces=True, etiqueta="Mapa de provincias de España con franquicias en expansión")}<figcaption>Cada punto es una provincia. Las marcas que no publican sus zonas aparecen en todas.</figcaption></figure>
  <div class="comunidades">{"".join(bloques)}</div>
</div></section>''')
    html = _doc(S, ruta=ruta, titulo="Franquicias por provincias",
                descripcion="Franquicias por provincia en España: elige la tuya y compara las marcas que no la excluyen, con los datos de sus webs oficiales.",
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
    intro = (f"{len(lista)} marcas del directorio no excluyen {p['nombre']} ({p['comunidad']}) en la información que publican. "
             + (f"{nombres_esp} {'la incluye entre las zonas de expansión que publica' if len(especificas) == 1 else 'la incluyen entre las zonas de expansión que publican'}. " if especificas else "")
             + "La mayoría no publica sus zonas, así que pregunta a cada marca si tiene zona disponible.")
    chips = "".join(f'<li><a class="chip" href="{S.url(S.sector[k]["url"])}">{esc(S.sector[k]["corto"])} <span>{v}</span></a></li>' for k, v in top_sect)
    vecinas = [x for x in S.provincias if x["comunidad"] == p["comunidad"] and x["id"] != p["id"]]
    otras = vecinas or sorted(S.provincias, key=lambda x: abs(x["lat"] - p["lat"]) + abs(x["lon"] - p["lon"]))[1:7]
    otras_html = "".join(f'<li><a class="chip" href="{S.url("/franquicias-en/" + x["id"] + "/")}">{esc(x["nombre"])}</a></li>' for x in otras)
    extra = f'<ul class="chips chips--enlaces chips--claro" aria-label="Sectores con más marcas">{chips}</ul>'
    cuerpo = f'''{ui.cabecera_pagina(S, titulo=titulo, eyebrow=esc(p["comunidad"]), intro=esc(intro), ruta_migas=m, extra=extra)}
<section class="seccion seccion--listado"><div class="contenedor">{listado(S, lista, pref="prov")}</div></section>
<section class="seccion seccion--alt"><div class="contenedor dos-col dos-col--lead">
  <div><figure class="mapa-caja mapa-caja--mini">{ui.mapa(S, modo="provincia", marcada=p["id"], etiqueta="Ubicación de " + p["nombre"])}</figure>
  <h2>Otras provincias {"de " + esc(p["comunidad"]) if vecinas else "cercanas"}</h2><ul class="chips chips--enlaces">{otras_html}</ul></div>
  <div class="caja-lead"><p class="eyebrow">{esc(p['nombre'])}</p><h2 class="caja-lead-titulo">Te avisamos de nuevas franquicias en tu zona</h2>{ui.formulario_lead(S, pref="pv", tipo="provincia", llamada=False, boton="Avisarme")}</div>
</div></section>'''
    html = _doc(S, ruta=ruta, titulo=titulo,
                descripcion=f"{titulo}: {len(lista)} marcas que no excluyen la provincia. Compara inversión, canon y royalty con los datos de sus webs oficiales.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m), seo.lista(S, titulo, lista)])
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
        return "La marca no publica en qué provincias busca franquiciados. Pregúntale si hay zona disponible en la tuya."
    if "*" in zonas:
        return "Según su web, busca franquiciados en toda España."
    fuera = {p["id"] for p in S.provincias} - set(zonas)
    if len(fuera) <= 4:
        nombres = []
        canarias = {"las-palmas", "santa-cruz-de-tenerife"}
        if canarias <= fuera:
            nombres.append("Canarias")
            fuera -= canarias
        nombres += sorted(S.provincia[i]["nombre"] for i in fuera)
        return f"Según su web, busca franquiciados en toda España salvo {_lista_humana(nombres)}."
    return ("Según su web, busca franquiciados en "
            + _lista_humana(S.provincia[z]["nombre"] for z in zonas if z in S.provincia) + ".")


def _revisar(f) -> list:
    """Lo que el candidato debería comprobar con la marca, empezando por lo que su web no publica."""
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
        r.append(f"Su web no publica {_lista_humana(faltan)}: pídelo por escrito.")
    if f.get("aviso"):
        r.append(f["aviso"])
    r += ["Pide el desglose de la inversión (obra, equipamiento, stock, canon y fianzas) y suma un colchón de tesorería para los primeros meses.",
          "Habla con franquiciados actuales y pregunta cuántos locales se han abierto y cerrado en los últimos tres años.",
          "Exige la información precontractual por escrito al menos 20 días hábiles antes de firmar o pagar nada."]
    return r


def _comparativa_sector(S, f) -> str:
    """Compara la marca con la media de su sector (o del directorio) en los datos que publica."""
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
            f'<span class="cs-punto"></span>Media de las marcas que publican el dato</p>'
            f'<div class="comparar-sector">{"".join(filas)}</div></section>')


def _faqs_ficha(S, f) -> list:
    n = f["nombre"]
    inv = (f"Inversión indicada en su web: {minuscula(f['_inv_txt'])}." if f["_inv_txt"]
           else f"{n} no publica la inversión total en su web.")
    if f["inversion_nota"]:
        inv += " " + f["inversion_nota"]
    if f["canon_entrada"] == 0:
        canon = "No cobra canon de entrada."
    elif f["_canon_txt"]:
        canon = f"Canon de entrada: {minuscula(f['_canon_txt'])}."
    else:
        canon = "No publica el canon de entrada."
    if f["_sin_royalty"]:
        royalty = "No cobra royalty."
    elif f["royalty"]:
        royalty = f"Royalty: {minuscula(f['royalty'])}."
    else:
        royalty = "No publica el royalty."
    local = (f"Superficie indicada por la marca: {minuscula(f['superficie'])}." if f["superficie"]
             else "La marca no publica la superficie mínima del local.")
    if f["poblacion"]:
        local += f" Población mínima: {minuscula(f['poblacion'])}."
    faqs = [{"p": f"¿Cuánto cuesta abrir una franquicia {n}?", "r": f"{inv} {canon} {royalty}"},
            {"p": f"¿Qué local necesita una franquicia {n}?", "r": local},
            {"p": f"¿Dónde busca franquiciados {n}?", "r": _zonas_txt(S, f)}]
    if f["destaca"]:
        faqs.append({"p": f"¿Qué ofrece {n} a sus franquiciados?",
                     "r": "Según su web: " + "; ".join(minuscula(x) for x in f["destaca"]) + "."})
    if f["perfil"]:
        faqs.append({"p": f"¿Qué perfil de franquiciado busca {n}?", "r": f["perfil"]})
    faqs.append({"p": f"¿Cuánto dura el contrato de franquicia de {n}?",
                 "r": f"Según su web, el contrato dura {f['duracion']}." if f["duracion"]
                 else "La marca no publica la duración del contrato en su web."})
    consulta = f" el {fecha_larga(f['_consultado'])}" if f["_consultado"] else ""
    faqs.append({"p": "¿De dónde salen los datos de esta ficha?",
                 "r": f"De la web oficial de {n}, consultada{consulta}. Los resumimos con nuestras palabras y no están "
                      "verificados por la marca: confírmalos en la información precontractual antes de decidir."})
    return faqs


def _url_corta(u: str) -> str:
    return u.split("://", 1)[-1].rstrip("/")


def ficha_pagina(S, f):
    s = f["_sector"]
    ruta = f["_url"]
    m = [("Inicio", "/"), ("Franquicias", "/franquicias/"), (s["nombre"], s["url"]), (f["nombre"], ruta)]
    nombre = esc(f["nombre"])
    externo = ' target="_blank" rel="noopener"'
    web = f["web"]
    insig = "".join(f"<li>{x}</li>" for x in ui.insignias(f, 5))
    consulta = fecha_larga(f["_consultado"]) if f["_consultado"] else ""
    consulta_corta = fecha_corta(f["_consultado"]) if f["_consultado"] else "sin fecha"
    calc = S.url("/calculadora-de-rentabilidad/?franquicia=" + f["slug"])

    destaca = "".join(f"<li>{esc(v)}</li>" for v in f["destaca"])
    sec_destaca = (f'<section class="bloque"><h2>Lo que destaca {nombre} en su web</h2><ul class="lista-check">{destaca}</ul></section>'
                   if destaca else "")
    perfiles = "".join(f'<li><a class="chip" href="{S.url("/franquicias/?perfil=" + p)}">{PERFILES[p]["nombre"]}</a></li>'
                       for p in f["perfiles"])
    sec_perfil = ""
    if f["perfil"] or perfiles:
        texto = f'<p>{esc(f["perfil"])}</p>' if f["perfil"] else ""
        chips = (f'<ul class="chips chips--enlaces">{perfiles}</ul>'
                 '<p class="nota">Orientación de la redacción según el modelo y la inversión de la marca.</p>') if perfiles else ""
        sec_perfil = f'<section class="bloque"><h2>Perfil del franquiciado</h2>{texto}{chips}</section>'

    economicos = [("Inversión", f["_inv_txt"], "No publicada"), ("Canon de entrada", f["_canon_txt"], "No publicado"),
                  ("Royalty", f["royalty"], "No publicado"), ("Canon de publicidad", f["publicidad"], "No publicado"),
                  ("Duración del contrato", f["duracion"], "No publicada"), ("Superficie del local", f["superficie"], "No publicada"),
                  ("Población mínima", f["poblacion"], "No publicada"), ("Datos consultados", consulta or None, "Sin fecha")]
    tabla_eco = "".join(f'<div><dt>{a}</dt><dd>{dato(b, vacio)}</dd></div>' for a, b, vacio in economicos)
    nota_inv = esc(f["inversion_nota"]) + " " if f["inversion_nota"] else ""

    empresa = [("Grupo o empresa", f["empresa"]), ("Año de fundación", str(f["fundacion"]) if f["fundacion"] else None),
               ("País de origen", f["pais"]), ("Red", f.get("red_txt") or f.get("red_corta")),
               ("Expansión reciente", f.get("expansion_txt"))]
    empresa = [(a, b) for a, b in empresa if b]
    tabla_emp = "".join(f'<div><dt>{a}</dt><dd>{esc(b)}</dd></div>' for a, b in empresa)
    sec_empresa = f'<section class="bloque"><h2>Datos de la empresa</h2><dl class="tabla-datos">{tabla_emp}</dl></section>' if empresa else ""

    zonas_txt = _zonas_txt(S, f)
    if f["zonas"] is None:
        zonas_html = f'<p class="vacio-linea">{esc(zonas_txt)}</p>'
    else:
        activas = {p["id"] for p in S.provincias} if f["_zonas_todas"] else set(f["zonas"])
        mapa = ui.mapa(S, modo="zonas", activas=activas, etiqueta="Provincias donde " + f["nombre"] + " busca franquiciados")
        zonas_html = f'<div class="zonas"><figure class="mapa-caja mapa-caja--mini">{mapa}</figure><p>{esc(zonas_txt)}</p></div>'

    relacionadas = [x for x in s["marcas"] if x["slug"] != f["slug"]]
    if len(relacionadas) < 3:
        relacionadas += [x for x in S.franquicias if x["slug"] != f["slug"] and x not in relacionadas][:3 - len(relacionadas)]
    noticias = posts_relacionados(S, f["sector"], n=2)
    noticias_html = "".join(ui.tarjeta_post(S, p) for p in noticias)
    faqs = _faqs_ficha(S, f)
    faqs_html = "".join(f'<details class="faq"><summary>{esc(x["p"])}</summary><p>{esc(x["r"])}</p></details>' for x in faqs)
    revisar = "".join(f"<li>{esc(r)}</li>" for r in _revisar(f))
    # data-interes marca las acciones que cuentan como interés en la ficha (evento franchise_interest de app.js)
    fuentes = "".join(f'<li><a href="{esc(u)}"{externo} data-interes="fuente_oficial">{esc(_url_corta(u))}</a></li>'
                      for u in f["fuentes"])
    reclamar = S.url("/registra-tu-franquicia/?marca=" + quote(f["nombre"]))

    contacto = f.get("contacto") or {}
    lineas = []
    if contacto.get("email"):
        lineas.append(f'<li>{icono("correo")}<a href="mailto:{esc(contacto["email"])}" data-interes="email">{esc(contacto["email"])}</a></li>')
    if contacto.get("telefono"):
        tel = "".join(c for c in contacto["telefono"] if c.isdigit() or c == "+")
        lineas.append(f'<li>{icono("telefono")}<a href="tel:{tel}" data-interes="telefono">{esc(contacto["telefono"])}</a></li>')
    contacto_html = f'<ul class="contacto-marca">{"".join(lineas)}</ul>' if lineas else ""
    asesoria = ui.url_asesoria(S, f)
    caja_asesoria = ""
    if asesoria:
        # Los botones llevan al asesoramiento para inversores; la web de la marca queda en las fuentes
        consultora = esc(S.asesoria.get("nombre") or "")

        def destino(ubicacion):
            return f' href="{esc(asesoria)}"{externo}{ui.datos_asesoria(f, ubicacion)} data-interes="asesoramiento"'
        cab_web = f'<a class="btn btn-senal"{destino("cabecera")}>{icono("enlace")} Solicitar asesoramiento</a>'
        caja_lead = (f'<h2 class="caja-lead-titulo">Asesórate antes de invertir</h2>'
                     f'<p class="caja-lead-sub">{consultora}, consultora de franquicias, revisa contigo la marca, los números, '
                     f'la red, el contrato y tu zona antes de que firmes. El asesoramiento lo presta {consultora}, no {nombre}.</p>'
                     f'<a class="btn btn-senal btn-bloque"{destino("lateral")}>Solicitar asesoramiento {icono("flecha")}</a>')
        if lineas:
            caja_lead += (f'<p class="caja-lead-sub">{esc(S.nombre)} no tramita solicitudes para {nombre}. Si prefieres '
                          f'escribir a la marca, su web indica este contacto para candidatos:</p>{contacto_html}')
        barra_movil = f'<a class="btn btn-senal btn-bloque"{destino("barra_movil")}>Solicitar asesoramiento</a>'
        etiqueta_lateral = f"Asesoramiento para invertir en {nombre}"
        # Bloque del final de la ficha (brief de captación de inversores, diciembre de 2026)
        caja_asesoria = f'''<div class="caja-asesoria">
      <div>
        <p class="eyebrow">Asesoramiento de {consultora}</p>
        <p class="caja-asesoria-t">¿Quieres saber más sobre esta franquicia?</p>
        <p class="caja-asesoria-txt">Te ayudamos a analizar oportunidades de inversión, comparar franquicias y encontrar la opción que mejor se adapte a tus objetivos.</p>
      </div>
      <a class="btn btn-marca"{destino("final")}>Quiero saber más {icono("flecha")}<span class="sr"> sobre {nombre} (se abre en otra pestaña)</span></a>
    </div>'''
    else:
        via = ("Su web indica este contacto para candidatos:" if lineas
               else "Usa el contacto para candidatos que indica su web oficial.")
        boton_web = (f'<a class="btn btn-senal btn-bloque" href="{esc(web)}"{externo} data-interes="web_oficial">'
                     f'Ir a la web oficial {icono("flecha")}</a>') if web else ""
        cab_web = (f'<a class="btn btn-senal" href="{esc(web)}"{externo} data-interes="web_oficial">'
                   f'{icono("enlace")} Web oficial</a>') if web else ""
        caja_lead = (f'<h2 class="caja-lead-titulo">Pide las condiciones a la marca</h2>'
                     f'<p class="caja-lead-sub">{esc(S.nombre)} no tramita solicitudes para {nombre}. {via}</p>'
                     f'{contacto_html}{boton_web}')
        barra_movil = f'<a class="btn btn-senal btn-bloque" href="#contactar" data-interes="como_contactar">Cómo contactar con {nombre}</a>'
        etiqueta_lateral = f"Cómo contactar con {nombre}"
    cifra_clase = "caja-lead-cifra" if f["_inv_txt"] else "caja-lead-cifra caja-lead-cifra--np"
    cifra = esc(f["_inv_txt"]) if f["_inv_txt"] else "Inversión no publicada"
    lecturas = (f'<section class="bloque"><h2>Lecturas relacionadas</h2><div class="posts-mini">{noticias_html}</div></section>'
                if noticias else "")

    cuerpo = f'''<section class="ficha-cab" style="--marca-f:{f['color']}" data-ficha="{esc(f['slug'])}" data-ficha-nombre="{nombre}" data-ficha-sector="{esc(s['nombre'])}">
  <div class="contenedor">
    {ui.migas(S, m)}
    <div class="ficha-cab-in">
      <div class="ficha-logo" aria-hidden="true">{esc(f['_iniciales'])}</div>
      <div class="ficha-titulos">
        <p class="eyebrow"><a href="{S.url(s['url'])}">{esc(s['nombre'])}</a> · {esc(f['subsector'])}</p>
        <h1>{nombre}</h1>
        <p class="ficha-lema">{esc(f['lema'])}</p>
        <ul class="ficha-insignias">{insig}</ul>
      </div>
      <div class="ficha-acciones">
        {cab_web}
        <a class="btn btn-linea" href="#contactar" data-interes="como_contactar">Cómo contactar</a>
        <div class="ficha-acciones-sec">
          <button type="button" class="btn-add" data-add="{f['slug']}" data-nombre="{nombre}" aria-pressed="false" data-interes="comparar">{icono('mas', 'ico ico-add')}{icono('check', 'ico ico-ok')}<span>Comparar</span></button>
          <a class="btn-texto" href="{calc}" data-interes="calculadora">{icono('calculadora')} Calcular rentabilidad</a>
        </div>
      </div>
    </div>
    <dl class="ficha-cifras">
      <div><dt>Inversión</dt><dd>{dato(f['_inv_txt'], 'No publicada')}</dd></div>
      <div><dt>Canon de entrada</dt><dd>{dato(f['_canon_corto'])}</dd></div>
      <div><dt>Royalty</dt><dd>{dato(f['_royalty_corto'])}</dd></div>
      <div><dt>Red</dt><dd>{dato(f['_red_corta'])}</dd></div>
      <div class="cifra-fuente"><dt>Fuente</dt><dd><a href="#fuentes">Web oficial de la marca</a><span>Consultada el {consulta_corta}</span></dd></div>
    </dl>
  </div>
</section>
<div class="contenedor ficha-cuerpo">
  <div class="ficha-main">
    <section class="bloque" id="modelo"><h2>Modelo de negocio de {nombre}</h2><p>{esc(f['descripcion'])}</p></section>
    {sec_destaca}
    {sec_perfil}
    <section class="bloque" id="datos-economicos"><h2>¿Cuánto cuesta abrir una franquicia {nombre}?</h2>
      <dl class="tabla-datos">{tabla_eco}</dl>
      <p class="nota">{nota_inv}Datos tomados de la web oficial de la marca y no verificados por {nombre}. Confírmalos en la información precontractual.</p>
      <a class="enlace-flecha" href="{calc}" data-interes="calculadora">Calcula tu rentabilidad con estos datos {icono('flecha')}</a>
    </section>
    {_comparativa_sector(S, f)}
    <section class="bloque" id="revisar"><h2>Antes de decidir: qué revisar</h2><ul class="razones">{revisar}</ul></section>
    <section class="bloque"><h2>Zonas de expansión</h2>{zonas_html}</section>
    {sec_empresa}
    <section class="bloque" id="preguntas"><h2>Preguntas frecuentes sobre {nombre}</h2><div class="faqs">{faqs_html}</div></section>
    <section class="bloque" id="fuentes"><h2>Fuentes</h2><ul class="fuentes">{fuentes}</ul>
      <p class="nota">Consultadas el {consulta}. Resumimos con nuestras palabras lo que publica la marca. Si detectas un error o un dato desactualizado, <a href="{S.url('/contacto/')}">escríbenos</a>.</p>
    </section>
    <section class="bloque" id="opiniones"><h2>Opiniones</h2>
      <p class="vacio-linea">Todavía no hay opiniones publicadas sobre {nombre}. Si eres o has sido franquiciado de la marca, tu experiencia ayudará a otros candidatos.</p>
      <details class="desplegable"><summary>Escribir una opinión</summary>
        <form class="form" data-form="opinion" novalidate>
          <input type="hidden" name="tipo" value="opinion"><input type="hidden" name="franquicias" value="{f['slug']}">
          <div class="campos">
            <div class="campo"><label for="op-nombre">Nombre</label><input id="op-nombre" name="nombre" autocomplete="name" required></div>
            <div class="campo"><label for="op-email">Email <span class="opcional">(no se publica)</span></label><input id="op-email" name="email" type="email" autocomplete="email" required></div>
            <div class="campo campo--ancho"><label for="op-texto">Tu opinión</label><textarea id="op-texto" name="opinion" rows="4" maxlength="512" required></textarea></div>
          </div>
          {ui.check_privacidad(S, "op")}
          <button class="btn btn-marca" type="submit">Enviar opinión</button>
          <p class="form-estado" role="status" aria-live="polite"></p>
          <p class="nota">Revisamos todas las opiniones antes de publicarlas.</p>
        </form>
      </details>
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
      {caja_lead}
      <p class="nota">Antes de firmar o pagar nada, la marca debe entregarte por escrito la información precontractual, al menos 20 días hábiles antes.</p>
    </div>
  </aside>
</div>
<section class="seccion seccion--alt"><div class="contenedor">
  {ui.seccion_cab("Franquicias relacionadas", "", ("Ver todas las de " + s["corto"].lower(), S.url(s["url"])))}
  {ui.rejilla(S, relacionadas[:3])}
</div></section>
<div class="barra-movil" data-barra-movil>{barra_movil}</div>'''

    detalles = []
    if f["_inv_txt"]:
        detalles.append(f"inversión {minuscula(f['_inv_txt'])}")
    if f["canon_entrada"] == 0:
        detalles.append("sin canon de entrada")
    elif f["_canon_corto"]:
        detalles.append(f"canon {minuscula(f['_canon_corto'])}")
    if f["_sin_royalty"]:
        detalles.append("sin royalty")
    elif f["_royalty_corto"]:
        detalles.append(f"royalty {minuscula(f['_royalty_corto'])}")
    sub = minuscula(f["subsector"])
    if detalles:
        desc = f"Franquicia {f['nombre']} ({sub}): {', '.join(detalles)}. Datos de su web oficial, con la fuente enlazada."
    else:
        desc = f"Franquicia {f['nombre']} ({sub}): requisitos, local y contacto según su web oficial, con la fuente enlazada."
    if not f["_inv_txt"]:
        titulo_seo = f"Franquicia {f['nombre']}: condiciones y requisitos | {S.nombre}"
    elif "inversion" in normalizar(f["_inv_txt"]):
        # Textos como «Sin inversión en local…»: no se antepone otra vez la palabra
        titulo_seo = f"Franquicia {f['nombre']}: {minuscula(f['_inv_txt'])} | {S.nombre}"
    else:
        titulo_seo = f"Franquicia {f['nombre']}: inversión {minuscula(f['_inv_txt'])} | {S.nombre}"
    html = _doc(S, ruta=ruta, titulo=f"Franquicia {f['nombre']}", titulo_seo=titulo_seo, descripcion=desc,
                cuerpo=cuerpo, clase="pagina-ficha", jsonld=[seo.migas(S, m), seo.ficha(S, f), seo.faq(S, faqs)])
    return _pg(S, ruta, html, lastmod=f["_consultado"] or S.hoy)


# ── Actualidad ───────────────────────────────────────────────────────────

def _proxima(S) -> str:
    if not S.programadas:
        return ""
    p = S.programadas[0]
    cuando = "Mañana" if p["fecha"] == S.hoy + dt.timedelta(days=1) else f"El {DIAS[p['fecha'].weekday()]} {p['fecha'].day}"
    return (f'<div class="proxima"><p class="eyebrow">{cuando} en {esc(S.nombre)}</p><p class="proxima-t">{esc(p["titulo"])}</p>'
            f'<p>Suscríbete a la newsletter para no perderte ninguna publicación.</p></div>')


def actualidad_indice(S):
    ruta = "/actualidad/"
    m = [("Inicio", "/"), ("Actualidad", ruta)]
    tabs = "".join(f'<li><a class="chip" href="{S.url("/actualidad/" + k + "/")}">{v["nombre"]} <span>{sum(1 for p in S.publicadas if p["categoria"] == k)}</span></a></li>'
                   for k, v in CATEGORIAS.items())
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
    <div class="lateral-caja"><h2>No te pierdas ninguna</h2><p><a href="{S.url('/rss.xml')}">{icono('rss')} Suscríbete por RSS</a></p></div></aside>
</div></section>
{ui.newsletter(S, "nla")}'''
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
    otras = "".join(f'<li><a class="chip" href="{S.url("/actualidad/" + k + "/")}">{v["nombre"]}</a></li>' for k, v in CATEGORIAS.items() if k != clave)
    cuerpo = (ui.cabecera_pagina(S, titulo=cat["nombre"], eyebrow="Actualidad", intro=cat["desc"], ruta_migas=m,
                                 extra=f'<ul class="chips chips--enlaces chips--claro">{otras}</ul>')
              + f'<section class="seccion"><div class="contenedor">{contenido}</div></section>' + ui.newsletter(S, "nlc"))
    html = _doc(S, ruta=ruta, titulo=f"{cat['nombre']} de franquicias", descripcion=f"{cat['desc']} {S.nombre}.",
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
    if p["sector"] and S.sector[p["sector"]]["marcas"]:
        marcas = S.sector[p["sector"]]["marcas"][:3]
        titulo_marcas = f"Franquicias de {S.sector[p['sector']]['corto'].lower()} en el directorio"
    else:
        marcas = S.coleccion("condiciones")[:3]
        titulo_marcas = "Marcas que publican sus condiciones"
    otros = posts_relacionados(S, p["sector"], excluir=p["slug"], n=3)
    patro = '<p class="aviso-patrocinado">Contenido patrocinado</p>' if p["patrocinado"] else ""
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
<section class="seccion"><div class="contenedor">{ui.seccion_cab("Sigue leyendo", "", ("Toda la actualidad", S.url("/actualidad/")))}<div class="rejilla-posts rejilla-posts--tres">{"".join(ui.tarjeta_post(S, x) for x in otros)}</div></div></section>
{ui.newsletter(S, "nlp")}'''
    publicado = seo.fecha_hora_madrid(p["fecha"], S.cfg.get("publicacion", {}).get("hora", "08:00")).isoformat()
    html = _doc(S, ruta=ruta, titulo=p["titulo"], descripcion=p["resumen"], cuerpo=cuerpo, imagen=imagen,
                tipo_og="article", publicado=publicado, clase="pagina-articulo",
                jsonld=[seo.migas(S, m), seo.articulo(S, p, imagen)])
    return _pg(S, ruta, html, lastmod=p["fecha"])


def rankings_pagina(S):
    ruta = "/rankings/"
    m = [("Inicio", "/"), ("Rankings", ruta)]
    F = S.franquicias

    def con(campo):
        return [f for f in F if f[campo] is not None]

    bloques = [
        ("mas-locales", "Redes con más locales", "Número de establecimientos que publica cada marca en su web. Algunas cuentan también los de Portugal o Andorra.",
         sorted(con("establecimientos"), key=lambda f: -f["establecimientos"])[:10], ("sector", "establecimientos", "inversion"), "establecimientos"),
        ("menor-inversion", "Menor inversión inicial", "Inversión de partida que publica cada marca. Algunas cifras no incluyen la obra del local: revisa la ficha.",
         sorted(con("inversion"), key=lambda f: f["inversion"])[:10], ("sector", "inversion", "canon", "royalty"), "inversion"),
        ("menor-canon", "Menor canon de entrada", "Pago único por entrar en la red, según la web de cada marca.",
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
                                 intro=f"Con los datos que publican las {len(F)} marcas del directorio en sus webs oficiales, consultadas {_consulta(S)}. Cada lista incluye solo las marcas que publican ese dato.",
                                 extra=f'<ul class="chips chips--enlaces chips--claro">{nav}</ul>')
              + f'<section class="seccion"><div class="contenedor rankings">{secciones}'
              + '<p class="nota">Datos de las webs oficiales de las marcas, no verificados por ellas. Pide siempre la información precontractual antes de decidir.</p></div></section>'
              + art_html)
    html = _doc(S, ruta=ruta, titulo="Rankings de franquicias",
                descripcion="Rankings de franquicias en España con datos de sus webs oficiales: redes con más locales, menor inversión, menor canon y menor royalty.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


# ── Páginas de contenido ─────────────────────────────────────────────────

def guia_pagina(S):
    ruta = "/guia-del-franquiciado/"
    pag = S.paginas["guia-del-franquiciado"]
    m = [("Inicio", "/"), ("Guía del franquiciado", ruta)]
    html_cuerpo, indice = _md(S, pag["cuerpo"])
    toc = "".join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in indice)
    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Guía del franquiciado", eyebrow="Guía", intro=esc(pag["meta"].get("resumen", "")), ruta_migas=m)}
<section class="seccion"><div class="contenedor guia">
  <nav class="indice indice--fijo" aria-label="Índice de la guía"><p class="indice-t">Índice</p><ol>{toc}</ol></nav>
  <div class="prosa">{html_cuerpo}
    <aside class="articulo-cta"><div><p class="articulo-cta-t">Del papel a los números</p><p>Calcula el beneficio y el plazo de recuperación de la franquicia que te interesa.</p></div><a class="btn btn-senal" href="{S.url('/calculadora-de-rentabilidad/')}">Abrir la calculadora</a></aside>
  </div>
</div></section>
{ui.newsletter(S, "nlg")}'''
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
    tarjetas = "".join(ui.tarjeta(S, f) for f in S.franquicias)
    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Asistente para elegir franquicia", eyebrow="Herramientas", ruta_migas=m,
                                  intro="Responde a cinco preguntas y verás al momento las marcas del directorio que mejor encajan, con el porcentaje de encaje y los motivos. Solo puntúan los datos que cada marca publica.")}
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
    <div class="asistente-resumen" data-asistente-resumen aria-live="polite"><p>Calculando tu selección…</p></div>
    <ol class="resultados" data-asistente-lista></ol>
    <div class="asistente-acciones" data-asistente-acciones hidden>
      <a class="btn btn-senal" href="{S.url('/comparador/')}" data-asistente-comparar>Comparar las 3 primeras</a>
    </div>
    <noscript><p class="nota">El asistente necesita JavaScript. Mientras tanto, puedes filtrar el <a href="{S.url('/franquicias/')}">directorio completo</a>.</p></noscript>
  </div>
  <template id="tpl-tarjetas">{tarjetas}</template>
</div></section>'''
    html = _doc(S, ruta=ruta, titulo="Asistente para elegir franquicia",
                descripcion="Responde a cinco preguntas y descubre qué franquicias encajan con tu inversión, tu provincia y tu perfil, con los motivos de cada recomendación.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


def comparador_pagina(S):
    ruta = "/comparador/"
    m = [("Inicio", "/"), ("Herramientas", "/asistente/"), ("Comparador", ruta)]
    opciones = "".join(f'<option value="{f["slug"]}">{esc(f["nombre"])}</option>' for f in sorted(S.franquicias, key=lambda x: x["nombre"]))
    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Comparador de franquicias", eyebrow="Herramientas", ruta_migas=m,
                                  intro="Enfrenta hasta tres marcas dato a dato. Añádelas desde aquí o con el botón «Añadir» de cualquier tarjeta del directorio.")}
<section class="seccion"><div class="contenedor" data-comparador>
  <div class="comp-barra"><div class="campo"><label for="comp-add">Añadir una franquicia</label><select id="comp-add" data-comp-add><option value="">Elige una marca</option>{opciones}</select></div><p class="nota" data-comp-nota></p></div>
  <div class="tabla-scroll"><table class="comparativa" data-comp-tabla><caption class="sr">Comparativa de franquicias</caption></table></div>
  <noscript><p class="nota">El comparador necesita JavaScript.</p></noscript>
</div></section>'''
    html = _doc(S, ruta=ruta, titulo="Comparador de franquicias",
                descripcion="Compara hasta tres franquicias dato a dato: inversión, canon, royalty, local, red y la fuente oficial de cada dato.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


def calculadora_pagina(S):
    ruta = "/calculadora-de-rentabilidad/"
    m = [("Inicio", "/"), ("Herramientas", "/asistente/"), ("Calculadora", ruta)]
    opciones = "".join(f'<option value="{f["slug"]}">{esc(f["nombre"])}</option>' for f in sorted(S.franquicias, key=lambda x: x["nombre"]))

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
    <p class="nota">Valores de ejemplo: sustitúyelos por los de la marca y tu local.</p>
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
    <p class="nota">Estimación orientativa antes de impuestos, sin cuota de préstamo ni amortizaciones. Pide a la marca cuentas reales de franquiciados.</p>
  </div>
</div></section>'''
    html = _doc(S, ruta=ruta, titulo="Calculadora de rentabilidad de franquicias",
                descripcion="Calcula el beneficio mensual, la rentabilidad anual y el plazo de recuperación de una franquicia con tus propias cifras.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)])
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
    valor = [
        ("usuario", "Candidatos cualificados", "Cada solicitud llega con provincia, inversión y perfil, y puedes pedir que la filtremos por teléfono."),
        ("columnas", "Fichas que generan confianza", "Datos homogéneos y comparables: los candidatos llegan sabiendo lo que cuesta tu franquicia."),
        ("documento", "Contenido cada día", "Publicamos a diario guías, rankings y análisis que atraen a quien está decidiendo dónde invertir."),
        ("subida", "Resultados medibles", "Informe mensual con visitas a tu ficha, solicitudes, reuniones agendadas y procedencia."),
    ]
    valor_html = "".join(f'<div class="valor">{icono(i, "ico valor-ico")}<h3>{t}</h3><p>{d}</p></div>' for i, t, d in valor)
    pasos = [("Nos cuentas tu proyecto", "Zonas de expansión, perfil de franquiciado y objetivos de aperturas."),
             ("Preparamos tu ficha", "Con todos los datos económicos y, si lo deseas, entrevista y artículo de marca."),
             ("Recibes candidatos", "Solicitudes y reuniones directamente en tu correo o en tu CRM."),
             ("Medimos y ajustamos", "Cada mes revisamos resultados y optimizamos la campaña.")]
    pasos_html = "".join(f'<li><p class="paso-t">{t}</p><p>{d}</p></li>' for t, d in pasos)
    opciones_plan = "".join(f'<option value="{p["id"]}">{esc(p["nombre"])}</option>' for p in sv["planes"])
    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Encuentra a tus próximos franquiciados", eyebrow="Para franquiciadores", ruta_migas=m, clase="pcab--marca",
                                  intro="Da visibilidad a tu marca ante personas que están decidiendo dónde invertir y recibe solicitudes con inversión, zona y perfil.",
                                  extra=f'<div class="pcab-cta"><a class="btn btn-senal" href="#planes">Ver planes</a><a class="btn btn-claro" href="{S.url("/registra-tu-franquicia/")}">Registrar mi marca</a></div>')}
<section class="seccion"><div class="contenedor"><div class="valores">{valor_html}</div></div></section>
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
  <form class="form" data-form="anunciante" novalidate>
    <input type="hidden" name="tipo" value="anunciante">
    <div class="campos">
      <div class="campo"><label for="an-marca">Marca</label><input id="an-marca" name="marca" required></div>
      <div class="campo"><label for="an-nombre">Tu nombre</label><input id="an-nombre" name="nombre" autocomplete="name" required></div>
      <div class="campo"><label for="an-email">Email</label><input id="an-email" name="email" type="email" autocomplete="email" required></div>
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
                descripcion="Planes para franquiciadores: ficha con datos comparables, candidatos cualificados, reuniones con tu director de expansión e informes mensuales.",
                cuerpo=cuerpo, jsonld=[seo.migas(S, m)])
    return _pg(S, ruta, html)


def registra_pagina(S):
    ruta = "/registra-tu-franquicia/"
    m = [("Inicio", "/"), ("Registra tu franquicia", ruta)]
    cuerpo = f'''{ui.cabecera_pagina(S, titulo="Registra tu franquicia", eyebrow="Para franquiciadores", ruta_migas=m,
                                  intro="Déjanos los datos básicos de tu marca y te llamaremos para completar la ficha. El alta básica es gratuita.")}
<section class="seccion"><div class="contenedor dos-col dos-col--lead">
  <div><h2>Qué necesitamos</h2><ul class="lista-check"><li>Inversión total, canon de entrada, royalty y canon de publicidad</li><li>Número de locales propios y franquiciados</li><li>Zonas en las que buscas franquiciados</li><li>Perfil de franquiciado ideal</li></ul>
  <p class="nota">Si tu marca ya está en el directorio, revisaremos contigo los datos de su ficha, que ahora proceden de tu web oficial.</p></div>
  <div class="caja-lead"><form class="form" data-form="registro" novalidate>
    <input type="hidden" name="tipo" value="registro">
    <div class="campos">
      <div class="campo"><label for="rg-marca">Nombre de la marca</label><input id="rg-marca" name="marca" required></div>
      <div class="campo"><label for="rg-web">Web <span class="opcional">(opcional)</span></label><input id="rg-web" name="web" type="url" placeholder="https://"></div>
      <div class="campo campo--ancho"><label for="rg-sector">Sector</label><select id="rg-sector" name="sector" required><option value="">Elige sector</option>{ui.opciones_sectores(S)}</select></div>
      <div class="campo"><label for="rg-inv">Inversión total (€)</label><input id="rg-inv" name="inversion" type="number" min="0" step="500" inputmode="numeric"></div>
      <div class="campo"><label for="rg-loc">Establecimientos</label><input id="rg-loc" name="establecimientos" type="number" min="0" inputmode="numeric"></div>
      <div class="campo"><label for="rg-nombre">Persona de contacto</label><input id="rg-nombre" name="nombre" autocomplete="name" required></div>
      <div class="campo"><label for="rg-cargo">Cargo</label><input id="rg-cargo" name="cargo" autocomplete="organization-title"></div>
      <div class="campo"><label for="rg-email">Email</label><input id="rg-email" name="email" type="email" autocomplete="email" required></div>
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
    <div class="contacto-caja"><p class="contacto-t">Si buscas franquicia</p>{ui.linea_contacto('correo', c['email'])}{ui.linea_contacto('telefono', c.get('telefono'))}</div>
    <div class="contacto-caja"><p class="contacto-t">Si eres franquiciador</p>{ui.linea_contacto('correo', c['email_marcas'])}</div>
    <div class="contacto-caja"><p class="contacto-t">Prensa</p>{ui.linea_contacto('correo', c['email_prensa'])}{ui.linea_contacto('pin', c.get('direccion'))}</div>
  </div>
  <div class="caja-lead"><h2 class="caja-lead-titulo">Escríbenos</h2><form class="form" data-form="contacto" novalidate>
    <input type="hidden" name="tipo" value="contacto">
    <div class="campos">
      <div class="campo"><label for="ct-nombre">Nombre</label><input id="ct-nombre" name="nombre" autocomplete="name" required></div>
      <div class="campo"><label for="ct-email">Email</label><input id="ct-email" name="email" type="email" autocomplete="email" required></div>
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
                 "y fichas se visitan y qué botones se pulsan. Solo si las aceptas"
                 if S.cfg.get("analitica", {}).get("ga4_id") else
                 "Ahora no usamos cookies analíticas. Si las activamos, te pediremos permiso antes")
    return texto.replace("%ANALITICA%", analitica)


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
    html = _doc(S, ruta=ruta, titulo="Buscar", descripcion=f"Buscador de {S.nombre}.", cuerpo=cuerpo, noindex=True)
    return _pg(S, ruta, html, indexable=False)


def pagina_404(S):
    cuerpo = f'''<section class="pcab pcab--404"><div class="contenedor pcab-in"><p class="eyebrow">Error 404</p><h1 class="pcab-titulo">Esta página no existe o ha cambiado de dirección</h1>
<p class="pcab-intro">Puede que la franquicia ya no esté en el directorio o que el enlace tenga un error.</p>
<form class="buscar-form" action="{S.url('/buscar/')}" method="get" role="search"><label class="sr" for="q404">Buscar</label><input id="q404" name="q" type="search" placeholder="Busca una marca o un tema"><button class="btn btn-senal" type="submit">Buscar</button></form>
<ul class="chips chips--enlaces chips--claro"><li><a class="chip" href="{S.url('/franquicias/')}">Directorio</a></li><li><a class="chip" href="{S.url('/actualidad/')}">Actualidad</a></li><li><a class="chip" href="{S.url('/asistente/')}">Asistente</a></li></ul></div></section>'''
    html = _doc(S, ruta="/404.html", titulo="Página no encontrada", descripcion="La página que buscas no existe.", cuerpo=cuerpo, noindex=True)
    return _pg(S, "/404.html", html, indexable=False)


# ── Datos para el navegador ──────────────────────────────────────────────

def json_franquicias(S) -> str:
    datos = []
    for f in sorted(S.franquicias, key=lambda x: x["nombre"]):
        np_m, np_f = "No publicado", "No publicada"
        inv_txt = f["_inv_txt"] or np_f
        if f["inversion"] is not None and miles(f["inversion"]) not in inv_txt:
            # Precio por m²: se muestra también la cifra con la superficie mínima, que es la que se compara
            inv_txt += f" (desde {euros(f['inversion'])} con la superficie mínima)"
        datos.append({
            "slug": f["slug"], "nombre": f["nombre"], "url": S.url(f["_url"]), "sector": f["sector"],
            "sectorNombre": f["_sector"]["nombre"], "sectorCorto": f["_sector"]["corto"], "subsector": f["subsector"],
            "sub": f["_sub_slug"], "color": f["color"], "iniciales": f["_iniciales"],
            "inversion": f["inversion"], "inversionTxt": inv_txt,
            "canon": f["canon_entrada"], "canonTxt": f["_canon_txt"] or np_m,
            "royaltyTxt": f["royalty"] or np_m, "royaltyNum": f["_royalty_num"], "royaltyPct": f.get("royalty_pct"),
            "royaltyFijo": f.get("royalty_fijo"), "sinRoyalty": f["_sin_royalty"],
            "publicidadTxt": f["publicidad"] or np_m, "publiPct": f.get("publicidad_pct"), "publiFijo": f.get("publicidad_fijo"),
            "sinPublicidad": f["_sin_publicidad"], "duracionTxt": f["duracion"] or np_f,
            "superficie": f["superficie"], "superficieTxt": f["superficie"] or np_f, "poblacionTxt": f["poblacion"] or np_f,
            "locales": f["establecimientos"], "redTxt": f.get("red_txt") or f["_red_corta"] or np_m,
            "fundacion": f["fundacion"], "pais": f["pais"], "perfiles": f["perfiles"], "zonas": f["zonas"],
            "sinLocal": f["_sin_local"], "completo": f["_completo"], "web": f["web"],
            "consultado": fecha_larga(f["_consultado"]) if f["_consultado"] else "",
        })
    return json.dumps(datos, ensure_ascii=False, separators=(",", ":"))


def json_buscador(S) -> str:
    items = []
    for f in S.franquicias:
        inversion = f"inversión {minuscula(f['_inv_txt'])}" if f["_inv_txt"] else "inversión no publicada"
        items.append({"t": "Franquicia", "n": f["nombre"], "u": S.url(f["_url"]),
                      "d": f"{f['subsector']} · {inversion}", "k": f"{f['_sector']['nombre']} {f['lema']}"})
    for s in S.sectores:
        items.append({"t": "Sector", "n": titulo_sector(s), "u": S.url(s["url"]),
                      "d": f"{len(s['marcas'])} marcas", "k": " ".join(s["subsectores"])})
    for p in S.provincias:
        items.append({"t": "Provincia", "n": f"Franquicias en {p['nombre']}", "u": S.url(f"/franquicias-en/{p['id']}/"),
                      "d": p["comunidad"], "k": p["comunidad"]})
    for p in S.publicadas:
        items.append({"t": "Publicación", "n": p["titulo"], "u": S.url(p["url"]),
                      "d": f"{CATEGORIAS[p['categoria']]['singular']} · {fecha_corta(p['fecha'])}", "k": p["resumen"]})
    for t, r in (("Guía del franquiciado", "/guia-del-franquiciado/"), ("Preguntas frecuentes", "/preguntas-frecuentes/"),
                 ("Calculadora de rentabilidad", "/calculadora-de-rentabilidad/"), ("Comparador", "/comparador/"),
                 ("Asistente", "/asistente/"), ("Anuncia tu franquicia", "/anunciate/"), ("Rankings", "/rankings/")):
        items.append({"t": "Página", "n": t, "u": S.url(r), "d": "", "k": ""})
    return json.dumps(items, ensure_ascii=False, separators=(",", ":"))


# ── Todas las páginas ────────────────────────────────────────────────────

def todas(S) -> list:
    S.contenidos = {}
    paginas = [inicio(S), directorio(S)]
    paginas += [sector_pagina(S, s) for s in S.sectores]
    paginas += [ficha_pagina(S, f) for f in S.franquicias]
    paginas += [coleccion_pagina(S, c) for c in COLECCIONES]
    paginas += [inversion_pagina(S, r) for r in RANGOS]
    paginas += [provincias_indice(S)] + [provincia_pagina(S, p) for p in S.provincias]
    paginas += [post_pagina(S, p) for p in S.publicadas]
    paginas += [actualidad_indice(S)] + [categoria_pagina(S, k) for k in CATEGORIAS]
    paginas += [rankings_pagina(S), guia_pagina(S), faq_pagina(S), asistente_pagina(S), comparador_pagina(S),
                calculadora_pagina(S), anunciate_pagina(S), registra_pagina(S), contacto_pagina(S), buscar_pagina(S), pagina_404(S)]
    paginas += [pagina_md(S, "quienes-somos", "/quienes-somos/"),
                pagina_md(S, "aviso-legal", "/aviso-legal/", indexable=False),
                pagina_md(S, "politica-de-privacidad", "/politica-de-privacidad/", indexable=False),
                pagina_md(S, "politica-de-cookies", "/politica-de-cookies/", indexable=False)]
    return paginas
