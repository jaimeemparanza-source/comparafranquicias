"""Reglas fijas que pasa la edición del día antes de publicarse sola (docs/redaccion-automatica.md).

El artículo llega con unas notas: los hechos sueltos en los que se apoya, cada uno con la página de la que sale. Aquí se
comprueba que el texto no dice nada que no esté en ellas, que lo que está sin confirmar se cuenta como tal y que se
respetan las normas de la casa. Los errores impiden publicar; los avisos se corrigen si se está a tiempo.
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

from . import diario, pauta
from .base import normalizar

# De qué se fía cada noticia. «directorio» es para los análisis propios
CONFIRMAN = ("organismo", "empresa", "varios-medios")
BASES = (*CONFIRMAN, "un-medio", "directorio")
CLASES = {"noticia": "confirmada", "internacional": "confirmada", "rumor": "sin-confirmar", "analisis": "analisis"}
# Días que puede tener una noticia y días durante los que no se repite
ANTIGUEDAD = 8
REPETIR = 45

VETADO = [
    (r"<\s*/?\s*[a-z][^>]*>", "lleva código HTML"),
    (r"https?://|www\.|[a-z0-9-]\.(?:com|es|net|org)\b", "cita una dirección web"),
    ("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B50\u2B55\uFE0F]", "lleva emojis"),
    (r"(?m)(?:^|\s)#[^\W\d_]\w+", "lleva hashtags"),
    (r"(?:según|(?<!principio )de acuerdo con) (?:la|el|los|las|su|sus) (?:propi[ao] )?(?:marca|empresa|compañía|enseña|"
     r"cadena|firma|web|página|medio|diario|periódico|prensa|fuentes?|grupo|informaci[oó]n)", "dice de dónde sale la información"),
    (r"ha podido saber|ha sabido este|fuentes (?:del|de|cercanas|consultadas|conocedoras|próximas)|nota de prensa|"
     r"comunicado de prensa|página web (?:oficial|de)|investigación propia|hemos (?:consultado|investigado|encontrado|preguntado)",
     "dice de dónde sale la información"),
    (r"\brentab|payback|\bebitda\b|\bROI\b|\bTIR\b|retorno de la inversi|recuper\w* (?:la|tu|su|el) (?:inversi|dinero)|"
     r"margen (?:bruto|neto|operativo|comercial|de beneficio)|beneficios? (?:neto|bruto|anual|de \d)",
     "habla de rentabilidad o beneficios"),
    (r"\bfactur(?:a|an|ó|aron|ará|arán|aba|aban|aría|ado) (?:más de |menos de |cerca de |alrededor de |unos |unas |casi )?"
     r"(?:\d|un mill|millones)|facturación (?:media|anual|mensual|prevista|estimada|total|conjunta|superior|cercana|"
     r"de (?:más|unos|unas|casi|cerca|\d))", "da cifras de facturación"),
    (r"\bl[ií]der(?:es|esa)?\b|número uno|imparable|revolucion(?:a|ari|ó)|\breferentes?\b|\bpioner[ao]s?\b|un éxito|exitos[ao]|"
     r"espectacular|increíble|sin precedentes|(?:el|la|los|las) mejor(?:es)? (?:franquicia|marca|cadena|opción|negocio)",
     "suena a publicidad"),
]
HECHAS = (r"cabe destacar|en un mundo|en el panorama|sin duda|no es de extrañar|apuesta (?:por|decidida|firme)|"
          r"marca un (?:hito|antes)|a la vanguardia|en definitiva|en constante|no solo [^.]{3,80} sino")

_CONDICIONAL = ("hab|pod|esta|se|tend|vend|compra|cerra|abri|entra|sald|llega|deja|pasa|negocia|estudia|ultima|prepara|planea|"
                "quer|busca|pond|ha|da|amplia|reduci|inverti|paga|perde|lanza|cambia|suma|gana|absorbe|aportar?|converti|"
                "instala|retira|abandona|recupera|asumi|toma|controla|vende|valora")
TANTEO = re.compile(rf"\b(?:(?:{_CONDICIONAL})rían?|(?:negocia|estudia|valora|ultima|tantea|baraja|sopesa|explora|planea)n?|"
                    r"sin confirmar|posibles?|se habla de)\b", re.I)
SIN_CONFIRMAR = re.compile(r"\b(?:no|ni|nadie|ning[uú]n[ao]?)\b[^.]{0,90}confirm|sin confirmar|(?:sin|falta de) confirmación", re.I)
DELICADO = re.compile(r"insolven|concurso de acreedores|quiebra|impag|deud(?:a|as|or)|embarg|estafa|fraude|delito|denuncia|"
                      r"querella|despid|despedi|\bERE\b", re.I)
# Medios que se llaman como una palabra corriente: solo se buscan junto a «diario», «según»…
_COMUN = re.compile(r"(?:expansi[oó]n|la raz[oó]n|el mundo|el pa[ií]s|el peri[oó]dico|la voz|sur|hoy|marca|cotizalia|negocio)$", re.I)

_CIFRA = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?(?!\d)|\d+(?:,\d+)?(?:\.\d+)?")
EN_LETRA = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11,
            "doce": 12, "trece": 13, "catorce": 14, "quince": 15, "veinte": 20, "treinta": 30, "cuarenta": 40, "cincuenta": 50,
            "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100}
FICHA = [("_inv_txt", "Inversión"), ("_canon_txt", "Canon de entrada"), ("royalty", "Royalty"), ("publicidad", "Canon de publicidad"),
         ("duracion", "Contrato"), ("superficie", "Local"), ("poblacion", "Población"), ("_red_corta", "Red")]


def datos_ficha(f) -> list:
    """Las condiciones de una marca que ya enseña su ficha, en frases."""
    return [f"{nombre}: {f[clave]}" for clave, nombre in FICHA if f.get(clave)]


def enlaces(S) -> dict:
    """Páginas de la web que puede enlazar un artículo: {dirección: a qué lleva}."""
    e = {u: p for u, p in pauta.PAGINAS}
    e.update({s["url"]: f"franquicias de {s['nombre'].lower()}" for s in S.sectores})
    e.update({t["url"]: f"franquicias de {t['nombre']}" for t in S.tipos})
    e.update({p["url"]: p["titulo"] for p in S.publicadas})
    e.update({f["_url"]: f["nombre"] for f in S.franquicias})
    return e


def cifras(texto) -> dict:
    """Las cifras de un texto, {valor: como está escrita}. «1.250», «1 250» y «1250» son la misma."""
    texto = re.sub(r"(\d)[\u00a0\u202f ](\d{3})(?!\d)", r"\1.\2", str(texto))
    salida = {}
    for m in _CIFRA.finditer(texto):
        v = m.group(0)
        n = v.replace(".", "") if re.fullmatch(r"\d+(?:\.\d{3})+(?:,\d+)?", v) else v
        salida.setdefault(float(n.replace(",", ".")), v)
    return salida


def _conocidas(respaldo: str) -> set:
    v = set(cifras(respaldo))
    v |= {round(float(m.group(1).replace(",", ".")) * 1e6) for m in re.finditer(r"(\d+(?:,\d+)?) (?:millones|M€)", respaldo)}
    v |= {x / 1e6 for x in list(v) if x >= 1e6}
    return v | {n for palabra, n in EN_LETRA.items() if re.search(rf"\b{palabra}\b", respaldo, re.I)}


def _legible(t: str) -> str:
    return re.sub(r"[\[\]*]", "", re.sub(r"(?m)^#{1,6}\s", "", re.sub(r"\]\([^)]*\)", "", t)))


def _dominio(url: str) -> str:
    return re.sub(r"^https?://(?:www\.)?", "", str(url).lower()).split("/")[0]


def _parecido(a: str, b: str) -> float:
    x, y = ({p for p in re.split(r"\W+", normalizar(t)) if len(p) > 3} for t in (a, b))
    return len(x & y) / max(1, min(len(x), len(y)))


def _repetida(S, titulo: str, marcas: set, menos: set):
    """La publicación reciente que ya contaba esto, si la hay."""
    for q in S.publicadas:
        suyas = {f["slug"] for f in q["marcas"]}
        if q["slug"] in menos or (S.hoy - q["fecha"]).days > REPETIR or (marcas and suyas and not marcas & suyas):
            continue
        if any(_parecido(titulo, t) > 0.6 for t in (q["titulo"], *(b["titulo"] for b in q["breves"]))):
            return q
    return None


def _apoyo(S, notas: dict, que: str, malos: list) -> str:
    """Comprueba de dónde sale una noticia y cuándo pasó. Devuelve el estado que le corresponde."""
    base = notas.get("base")
    if base not in BASES[:-1]:
        malos.append(f"{que}: «base» debe ser una de estas: {', '.join(BASES[:-1])}.")
        return "sin-confirmar"
    hechos = [h for h in notas.get("hechos") or [] if isinstance(h, dict) and h.get("dato")]
    urls = [str(h.get("url", "")) for h in hechos]
    if len(hechos) < 2:
        malos.append(f"{que}: hacen falta al menos dos hechos en las notas.")
    if any(not u.startswith("https://") for u in urls):
        malos.append(f"{que}: cada hecho de las notas lleva la dirección https de la página donde se ha leído.")
    if base == "varios-medios" and len({_dominio(u) for u in urls}) < 2:
        malos.append(f"{que}: dice que la dan varios medios, pero los hechos salen de uno solo. Es «un-medio».")
        base = "un-medio"
    try:
        dias = (S.hoy - dt.date.fromisoformat(str(notas.get("fecha_hecho")))).days
        if not 0 <= dias <= ANTIGUEDAD:
            malos.append(f"{que}: la fecha del hecho ({notas['fecha_hecho']}) tiene que ser de los últimos {ANTIGUEDAD} días.")
    except ValueError:
        malos.append(f"{que}: falta «fecha_hecho» (AAAA-MM-DD) en las notas.")
    return "confirmada" if base in CONFIRMAN else "sin-confirmar"


def revisar(S, ruta: Path, notas: dict) -> tuple:
    """(errores, avisos) de la edición de S.hoy."""
    malos, leves, avisos = [], [], []
    # La propia edición no cuenta como ya publicada
    S.posts, S.publicadas = ([q for q in x if q["archivo"] != ruta.name] for x in (S.posts, S.publicadas))
    marcas = {f["slug"]: f for f in S.franquicias}
    p = diario.leer(ruta, S.sector, marcas, avisos)
    if not p:
        return avisos, []
    malos += avisos
    cuerpo = p["cuerpo"].strip()
    clase = notas.get("clase")

    # Cabecera
    if not re.fullmatch(r"\d{4}-\d\d-\d\d-[a-z0-9]+(-[a-z0-9]+){1,8}\.md", ruta.name) or not ruta.name.startswith(S.hoy.isoformat()):
        malos.append(f"El archivo se llama {S.hoy.isoformat()}-direccion.md, con tres a siete palabras sin tildes en la dirección.")
    if p["fecha"] != S.hoy:
        malos.append(f"La fecha del artículo es {p['fecha']} y la edición es la del {S.hoy}.")
    if p["slug"] in diario.RESERVADOS or any(q["slug"] == p["slug"] for q in S.posts):
        malos.append(f"La dirección «{p['slug']}» ya está usada. Elige otra.")
    if not p["ia"]:
        malos.append("Falta «ia: si». Es obligatorio en todo texto que se publica sin revisión.")
    if p["categoria"] not in diario.DIARIO:
        malos.append(f"La categoría debe ser una de estas: {', '.join(diario.DIARIO)}.")
    for nombre, texto, minimo, maximo in (("titulo", p["titulo"], 30, 100), ("resumen", p["resumen"], 80, 170)):
        if not minimo <= len(texto) <= maximo:
            malos.append(f"«{nombre}» tiene {len(texto)} caracteres y debe tener entre {minimo} y {maximo}.")
    if len(p["titulo_seo"]) > 65:
        malos.append(f"«titulo_seo» tiene {len(p['titulo_seo'])} caracteres y debe tener 60 como mucho.")
    if len(p["destacado"]) > 24:
        malos.append("«destacado» pasa de 20 caracteres.")
    if not 2 <= len(p["claves"]) <= 4:
        malos.append("Las claves deben ser tres.")
    if any(len(c) > 150 for c in p["claves"]):
        leves.append("Alguna clave pasa de 110 caracteres.")
    linkedin = " ".join(p["linkedin"])
    if not linkedin and not avisos:
        leves.append("Falta «linkedin», el resumen que se publica en LinkedIn.")
    if not p["tema"]:
        malos.append("Falta «tema».")

    # Apoyo de la noticia y de cada breve
    hechos, breves_notas = [h for h in notas.get("hechos") or [] if isinstance(h, dict)], notas.get("breves") or []
    analisis = None
    if clase not in CLASES:
        malos.append(f"«clase» debe ser una de estas en las notas: {', '.join(CLASES)}.")
    elif p["estado"] != CLASES[clase]:
        malos.append(f"Las notas dicen que es «{clase}», así que «estado» debe ser «{CLASES[clase]}».")
    if clase == "analisis":
        analisis = next((a for a in pauta.analisis(S, 8) if a["tema"] == p["tema"]), None)
        if not analisis:
            malos.append("«tema» debe ser el de uno de los análisis preparados, copiado tal cual.")
    elif _apoyo(S, notas, "La noticia", malos) != p["estado"]:
        malos.append("El estado no corresponde a en qué se apoya: un solo medio, o un plan que nadie ha confirmado, es «sin-confirmar».")
    if len(breves_notas) != len(p["breves"]):
        malos.append(f"Hay {len(p['breves'])} breves en el artículo y {len(breves_notas)} en las notas: van en el mismo orden.")
    for i, (b, n) in enumerate(zip(p["breves"], breves_notas), 1):
        if _apoyo(S, n, f"Breve {i}", malos) != b["estado"]:
            malos.append(f"Breve {i}: el estado no corresponde a en qué se apoya.")
        if b["estado"] == "sin-confirmar" and (not TANTEO.search(b["titulo"] + " " + b["texto"]) or DELICADO.search(b["titulo"] + " " + b["texto"])):
            malos.append(f"Breve {i}: está sin confirmar. Ponla en condicional y sin deudas, despidos ni delitos, o quítala.")
        if len(b["texto"]) > 340 or len(b["titulo"]) > 100:
            leves.append(f"Breve {i}: es demasiado larga.")
        q = _repetida(S, b["titulo"], {b["marca"]["slug"]} if b["marca"] else set(), set())
        if q:
            malos.append(f"Breve {i}: ya lo contamos el {q['fecha']} en {q['url']}.")
    hechos += [h for n in breves_notas if isinstance(n, dict) for h in n.get("hechos") or [] if isinstance(h, dict)]
    leidas = {str(h.get("url", "")) for h in hechos}
    if clase != "analisis" and not p["fuentes"]:
        malos.append("Falta «fuentes»: las páginas en las que se apoya.")
    tipos = {str(f.get("url", "")): f.get("tipo") for f in notas.get("fuentes") or [] if isinstance(f, dict)}
    for f in p["fuentes"]:
        if f["url"] not in leidas:
            malos.append(f"La fuente {f['url']} no está en los hechos de las notas.")
        if tipos.get(f["url"]) not in ("medio", "empresa", "organismo"):
            malos.append(f"La fuente {f['url']} debe estar también en «fuentes» de las notas, con su tipo: medio, empresa u organismo.")

    # Texto
    propios = {f["_url"] for f in p["marcas"]} | {fila[1] for fila in (analisis or {}).get("filas", [])}
    validos, puestos, previas = enlaces(S), 0, []
    for m in re.finditer(r"!?\[([^\]]*)\]\(([^)]*)\)", cuerpo):
        if m.group(0).startswith("!"):
            malos.append("El texto lleva una imagen: quítala.")
        elif m.group(2) not in validos:
            malos.append(f"El enlace {m.group(2)} no es de los que se pueden usar.")
        else:
            puestos += m.group(2) not in propios
            previas += [q for q in S.publicadas if q["url"] == m.group(2)]
    previas += [q for q in S.publicadas if q["slug"] == p["resuelve"]]
    if p["resuelve"] and not any(q["slug"] == p["resuelve"] and q["estado"] == "sin-confirmar" for q in S.publicadas):
        malos.append("«resuelve» debe ser la dirección de un artículo nuestro sin confirmar.")
    if bool(p["resuelve"]) != (p["desenlace"] in diario.DESENLACES):
        malos.append("«resuelve» y «desenlace» (confirmado o desmentido) van juntos.")
    q = clase != "analisis" and _repetida(S, p["titulo"], {f["slug"] for f in p["marcas"]}, {x["slug"] for x in previas})
    if q:
        malos.append(f"Ya lo contamos el {q['fecha']} en {q['url']}. Si hay una novedad clara, dilo en el titular y enlaza ese artículo.")
    prosa = _legible("\n".join(x for x in cuerpo.split("\n") if not x.strip().startswith("|")))
    palabras = len(re.findall(r"\w+", prosa))
    if not 240 <= palabras <= 720:
        malos.append(f"El cuerpo tiene {palabras} palabras sin contar tablas. Debe tener entre 300 y 550.")
    if len(re.findall(r"(?m)^## ", cuerpo)) < 2:
        malos.append("Faltan apartados: debe haber al menos dos con «## ».")
    if re.search(r"(?m)^#(?!# )", cuerpo):
        malos.append("Los apartados solo pueden ir con «## ».")
    if cuerpo.startswith("#"):
        leves.append("El cuerpo debe empezar con un párrafo, no con un apartado.")
    if not puestos:
        leves.append("Falta un enlace a una página de la lista.")
    breves = "\n".join(f"{b['titulo']}. {b['texto']}" for b in p["breves"])
    propio = diario.CATEGORIAS[p["categoria"]]["singular"]
    todo = "\n".join([p["titulo"], p["titulo_seo"], p["resumen"], p["destacado"] if p["destacado"] != propio else "", *p["claves"], linkedin,
                      prosa, breves])
    examen = re.sub(r"calculadora de rentabilidad", "calculadora", todo, flags=re.I)
    for patron, motivo in VETADO:
        m = re.search(patron, examen, re.I)
        if m:
            malos.append(f"El texto {motivo}: «{' '.join(m.group(0).split())[:60]}».")
    m = re.search(HECHAS, todo, re.I)
    if m:
        leves.append(f"Cambia esta frase hecha: «{m.group(0)[:60]}».")
    for f in [x for x in notas.get("fuentes") or [] if isinstance(x, dict) and x.get("tipo") == "medio"]:
        medio = re.split(r"[,(·]", str(f.get("nombre", "")))[0].strip()
        comun = len(medio) < 4 or _COMUN.match(medio)
        if medio and (re.search(rf"(?:diario|periódico|agencia|según|informa|publica) {re.escape(medio)}\b", todo, re.I) if comun else medio in todo):
            malos.append(f"Nombra un medio: «{medio}».")

    # Cada cifra tiene que estar en las notas, en las fichas o en el análisis preparado
    respaldo = "\n".join(map(str, [
        S.hoy.isoformat(), S.hoy.year - 1, notas.get("fecha_hecho", ""), *(h.get("dato", "") for h in hechos),
        *(n.get("fecha_hecho", "") for n in breves_notas if isinstance(n, dict)),
        *(x for f in p["marcas"] for x in (f["nombre"], *datos_ficha(f))), *(b["marca"]["nombre"] for b in p["breves"] if b["marca"]),
        *(analisis or {}).get("hechos", []), *(c for fila in (analisis or {}).get("filas", []) for c in fila),
        *(f"{q['titulo']} {q['resumen']} {q['fecha'].isoformat()}" for q in previas), *(t for _, t in pauta.PAGINAS)]))
    conocidas = _conocidas(respaldo)
    escritas = cifras(todo + "\n" + "\n".join(_legible(x) for x in cuerpo.split("\n") if x.strip().startswith("|")))
    # Un 1, un 2 o un 3 sueltos se dejan pasar; con unidad detrás, no
    nuevas = [t for v, t in escritas.items() if v not in conocidas and (v > 3 or re.search(
        rf"(?<![\d.,]){re.escape(t)}\s?(?:%|€|mil|locales|tiendas|restaurantes|centros|franquicias)", todo))]
    if nuevas:
        malos.append(f"Estas cifras no están en las notas: {', '.join(nuevas)}. Quítalas o añade el hecho que las respalda, con su página.")

    # Lo que está sin confirmar
    if p["estado"] == "sin-confirmar":
        entrada = p["resumen"] + " " + cuerpo.split("\n## ")[0]
        if not TANTEO.search(p["titulo"]):
            malos.append("El titular cuenta como un hecho algo sin confirmar. Ponlo en condicional o con un verbo de tanteo.")
        if p["titulo_seo"] and not TANTEO.search(p["titulo_seo"]):
            malos.append("«titulo_seo» cuenta como un hecho algo sin confirmar.")
        if not SIN_CONFIRMAR.search(entrada):
            malos.append("El primer párrafo debe decir que las empresas no lo han confirmado.")
        if linkedin and not (TANTEO.search(linkedin) and SIN_CONFIRMAR.search(linkedin)):
            malos.append("«linkedin» debe ir en condicional y decir que las empresas no lo han confirmado.")
        if not re.search(r"(?m)^## Qué se ha publicado", cuerpo) or not re.search(r"(?m)^## Qué falta por saber", cuerpo):
            malos.append("Faltan los apartados «Qué se ha publicado» y «Qué falta por saber».")
        m = DELICADO.search(f"{p['titulo']} {p['resumen']} {linkedin} {prosa}")
        if m:
            malos.append(f"Si está sin confirmar no se habla de deudas, despidos ni delitos: «{m.group(0)}».")

    # Segunda lectura, de quien no lo ha escrito
    v = notas.get("verificacion") or {}
    if v.get("personas"):
        malos.append(f"Quita los nombres de personas ({', '.join(map(str, v['personas']))}) y usa el cargo o la empresa.")
    if v.get("veredicto") != "publicar":
        (leves if clase == "analisis" else malos).append("Falta el visto bueno de la verificación en las notas.")
    return malos, leves
