"""Carga de configuración, datos y contenidos, y cálculos derivados."""
from __future__ import annotations

import datetime as dt
import hashlib
import math
import re
from pathlib import Path

from .base import RAIZ, ahora_madrid, euros, iniciales, leer_json, miles, normalizar, porcentaje, slug, unir_unidades
from . import pictos
from .md import front_matter

CATEGORIAS = {
    "noticias": {"nombre": "Noticias", "singular": "Noticia",
                 "desc": "Aperturas, novedades de las marcas y movimientos del sector de la franquicia."},
    "entrevistas": {"nombre": "Entrevistas", "singular": "Entrevista",
                    "desc": "Fundadores y directores de expansión explican su modelo, sus cifras y sus planes."},
    "reportajes": {"nombre": "Reportajes", "singular": "Reportaje",
                   "desc": "Análisis de sectores, tendencias y oportunidades de inversión."},
    "historias": {"nombre": "Historias", "singular": "Historia",
                  "desc": "Franquiciados que cuentan cómo abrieron su negocio y qué aprendieron por el camino."},
    "rankings": {"nombre": "Rankings", "singular": "Ranking",
                 "desc": "Listas elaboradas con los datos del directorio, siempre con el criterio explicado."},
    "guias": {"nombre": "Guías", "singular": "Guía",
              "desc": "Conceptos, trámites y consejos prácticos para elegir y abrir una franquicia."},
}

RANGOS = [
    {"id": "hasta-60000-euros", "min": 0, "max": 60000, "nombre": "Hasta 60.000 €", "param": "0-60000"},
    {"id": "60000-a-120000-euros", "min": 60000, "max": 120000, "nombre": "De 60.000 a 120.000 €", "param": "60000-120000"},
    {"id": "120000-a-250000-euros", "min": 120000, "max": 250000, "nombre": "De 120.000 a 250.000 €", "param": "120000-250000"},
    {"id": "mas-de-250000-euros", "min": 250000, "max": None, "nombre": "Más de 250.000 €", "param": "250000-"},
]

PERFILES = {
    "autoempleo": {"nombre": "Autoempleo", "titulo": "Franquicia para autoempleo",
                   "texto": "Para quien quiere trabajar en su propio negocio, gestionar el equipo y atender a los clientes cada día."},
    "inversor": {"nombre": "Inversión", "titulo": "Franquicia para inversores",
                 "texto": "Para quien aporta el capital y delega la gestión diaria en un gerente, con informes y control remoto."},
    "multifranquicia": {"nombre": "Multifranquicia", "titulo": "Multifranquicia y máster",
                        "texto": "Para inversores con estructura que abren varias unidades o la máster de una zona."},
}

COLECCIONES = [
    {"id": "condiciones", "ruta": "/franquicias-con-condiciones-publicadas/", "titulo": "Condiciones a la vista", "corto": "Condiciones a la vista",
     "h1": "Franquicias con las condiciones a la vista", "lema": "Inversión, canon y royalty conocidos",
     "intro": "Marcas de las que conocemos la inversión, el canon de entrada y el royalty: los tres datos básicos para comparar.",
     "criterio": "Incluimos las marcas de las que conocemos la inversión, el canon de entrada y el royalty, o que no cobran alguno de ellos. Ordenadas de menor a mayor inversión."},
    {"id": "sin-canon", "ruta": "/franquicias-sin-canon/", "titulo": "Franquicias sin canon", "corto": "Sin canon",
     "h1": "Franquicias sin canon de entrada", "lema": "No cobran por entrar en la red",
     "intro": "Marcas que no cobran canon de entrada. Suelen ganar con el suministro de producto o con otras cuotas, así que revísalas.",
     "criterio": "Incluimos las marcas que no cobran canon de entrada. Las marcas sin este dato no aparecen."},
    {"id": "sin-local", "ruta": "/franquicias-sin-local/", "titulo": "Franquicias sin local", "corto": "Sin local",
     "h1": "Franquicias sin local", "lema": "Para empezar desde casa o a domicilio",
     "titulo_seo": "Franquicias sin local: {n} marcas para empezar desde casa",
     "intro": "Marcas con las que puedes empezar sin alquilar un local: desde casa, a domicilio o con un vehículo. Bajan los gastos fijos, a cambio de salir tú a buscar a los clientes.",
     "criterio": "Incluimos las marcas que permiten empezar sin local comercial. Algunas lo piden más adelante o solo en uno de sus formatos: lo verás en cada ficha. Ordenadas de menor a mayor inversión; al final van las que no tienen ese dato."},
    {"id": "baratas", "ruta": "/franquicias-baratas/", "titulo": "Franquicias baratas", "corto": "Más baratas",
     "h1": "Franquicias baratas: qué puedes abrir con 60.000 € o menos", "lema": "Inversión de 60.000 € o menos",
     "intro": "Las franquicias más económicas de cada sector, para que compares negocios parecidos y no solo precios.",
     "criterio": "Incluimos las marcas cuya inversión conocemos y es de 60.000 € o menos. En cada sector van, de menor a mayor, las seis que menos piden."},
    {"id": "exito", "ruta": "/franquicias-de-exito/", "titulo": "Franquicias de éxito", "corto": "De éxito",
     "h1": "Franquicias de éxito con modelo probado", "lema": "Más de 50 locales o 15 años de historia",
     "intro": "Redes consolidadas: tienen al menos 50 establecimientos o 15 años de historia.",
     "criterio": "Incluimos las marcas con al menos 50 establecimientos o que se fundaron hace 15 años o más. Ordenadas por el tamaño de su red en España."},
    {"id": "internacionales", "ruta": "/franquicias-internacionales/", "titulo": "Franquicias internacionales", "corto": "Internacionales",
     "h1": "Franquicias internacionales", "lema": "Marcas extranjeras o presentes en varios países",
     "intro": "Marcas de origen extranjero o que operan en varios países.",
     "criterio": "Incluimos las marcas cuyo país de origen no es España o que están presentes en más de un país."},
]

# Palabras con las que la gente busca cada sector. El buscador del directorio las suma al texto
# de cada marca para que «restaurante», «coches» o «niños» encuentren las fichas aunque no lo digan.
# Aquí solo van palabras que valen para TODO el sector: las de una actividad concreta («pizza»,
# «peluquería») van en SINONIMOS_SUB, para que no devuelvan el sector entero.
SINONIMOS = {
    "hosteleria": "restaurante restauracion hosteleria bar comida",
    "alimentacion": "supermercado tienda de alimentacion comestibles ultramarinos conveniencia proximidad",
    "agencias-de-viaje": "viajes vacaciones turismo",
    "automovil": "coches vehiculos motor",
    "consultoria": "asesoria gestoria servicios profesionales empresas",
    "decoracion": "hogar muebles interiorismo casa",
    "educacion": "academia formacion clases ninos cursos",
    "energias-renovables": "energia solar placas solares fotovoltaica eficiencia energetica autoconsumo",
    "estetica": "belleza centro de estetica tratamientos",
    "gimnasios": "fitness deporte entrenamiento gym ejercicio",
    "informatica": "tecnologia ordenadores moviles reparacion electronica software",
    "inmobiliarias": "inmobiliaria pisos viviendas alquiler compraventa",
    "lavanderias": "lavanderia lavado de ropa limpieza de ropa",
    "moda-intima": "ropa interior moda",
    "opticas": "optica gafas vista audiologia lentes",
    "panaderias": "panaderia pasteleria pan bolleria horno",
    "papeleria": "oficina material escolar",
    "perfumes": "perfumeria cosmetica belleza maquillaje",
    "reciclaje": "reciclaje reutilizacion",
    "salud": "salud bienestar",
    "telefonia": "moviles telecomunicaciones fibra operador",
    "tiendas-especializadas": "tienda comercio retail",
    "transporte": "mensajeria paqueteria envios logistica courier",
    "servicios": "limpieza reparaciones mantenimiento",
    "servicios-financieros": "finanzas creditos seguros hipotecas",
    "turismo": "hoteles alojamiento viajes",
    "vending": "maquinas expendedoras autoservicio",
    "ecologicas": "ecologico bio organico natural",
    "online": "internet ecommerce comercio electronico digital",
    "moda-infantil": "ropa infantil ninos bebes",
    "calzado-y-complementos": "zapatos zapateria bolsos complementos",
    "bisuteria": "joyeria accesorios",
    "publicidad": "marketing agencia",
    "ropa": "moda textil boutique",
    "administracion-de-fincas": "comunidades de vecinos fincas",
}

# Palabras de cada actividad (subsector), con su nombre sin tildes y en minúscula
SINONIMOS_SUB = {
    "pizzerias": "pizza pizzeria",
    "italianos": "italiano pasta pizza",
    "hamburgueserias": "hamburguesa burger comida rapida",
    "pollo frito": "pollo comida rapida",
    "bocadillerias": "bocadillo",
    "cervecerias": "cerveza",
    "tapas y pintxos": "tapas tapeo pinchos",
    "mexicanos": "mexicano tacos burritos",
    "cafeterias": "cafe coffee desayunos",
    "heladerias": "helado yogur",
    "asiaticos": "asiatico japones sushi noodles",
    "talleres": "taller mecanico neumaticos",
    "academias de idiomas": "idiomas ingles",
    "refuerzo escolar": "matematicas lectura",
    "depilacion": "depilacion laser",
    "peluquerias": "peluqueria peluquero barberia",
    "tintorerias": "tintoreria",
    "lenceria": "lenceria",
    "bano": "banadores bikinis",
    "droguerias": "drogueria",
    "segunda mano": "compraventa usados",
    "dietetica y nutricion": "dieta nutricion",
    "cuidado de mayores": "mayores ayuda a domicilio dependencia",
    "tiendas multioperador": "moviles",
    "tes e infusiones": "infusiones",
    "movilidad electrica": "patinetes bicicletas scooters electricos",
    "escuelas infantiles": "guarderia guarderias",
    "nutricion deportiva": "proteinas suplementos deportivos",
    "servicio domestico": "asistenta empleada de hogar limpieza del hogar",
    "asadores de pollos": "pollo asado comida para llevar",
    "ferreterias": "herramientas",
    "bricolaje": "ferreteria herramientas",
    "recambios y repuestos": "piezas electrodomesticos",
    "fotografia": "fotos revelado",
    "coctelerias": "cocteles copas pub discoteca",
    "masajes y bienestar": "masaje spa relajacion",
    "bronceado": "solarium rayos uva autobronceador",
    "tatuajes y piercings": "tatuaje tatuador piercing tattoo",
    "padel": "pistas club de padel raquetas",
    "articulos deportivos": "tienda de deporte palas zapatillas",
    "pinturas": "tienda de pintura esmaltes",
    "floristerias": "flores ramos rosas plantas floristeria",
    "gasolineras": "gasolinera estacion de servicio carburante combustible",
    "lunas": "lunas parabrisas cristales de coche",
    "escape rooms": "escape room sala de escape salas juego ocio",
    "compraventa de vehiculos": "concesionario coches de ocasion segunda mano",
    "psicologia": "psicologo terapia consulta psicologica",
    "terapia infantil": "atencion temprana logopedia psicologo infantil",
    "seguridad y alarmas": "alarma videovigilancia camaras cerrajeria",
    "bodas y eventos": "boda organizacion de eventos wedding planner",
    "mercancia paletizada": "palets transporte de mercancias",
    "librerias": "libros libreria",
    "reformas": "obras albanileria piscinas",
    "carnicerias": "carniceria carne charcuteria embutidos",
    "congelados": "congelado alimentos congelados",
    "escuelas y eventos deportivos": "escuela deportiva campus torneos carreras futbol",
    "pickleball": "pistas palas raquetas",
    "escalada": "rocodromo boulder escalar",
    "ortopedias": "ortopedia sillas de ruedas scooters movilidad reducida",
    "reconocimientos medicos": "psicotecnico certificado medico carnet de conducir",
    "ecografias 5d": "ecografia embarazo embarazadas",
    "galerias de arte": "galeria arte cuadros",
    "construccion de viviendas": "constructora casas prefabricadas modulares",
    "centros de negocios": "coworking oficinas despachos oficina virtual",
    "aparcamientos": "parking garaje aparcamiento",
    "maquinas expendedoras": "maquina expendedora",
}


def sinonimos_sub(subsector: str) -> str:
    return SINONIMOS_SUB.get(normalizar(subsector or ""), "")


# Actividades con bastantes marcas que no llevan página propia en /franquicias-de/: la del sector ya responde a lo
# mismo (agencias de viaje, inmobiliarias, ropa infantil, calzado, marketing), no tienen datos que comparar (moda de
# hombre) o reúnen negocios que no se parecen (medicina estética, otros servicios).
SIN_PAGINA_DE_TIPO = {"agencias-de-viaje", "agencias-inmobiliarias", "ropa-infantil", "calzado", "marketing-digital",
                      "moda-hombre", "medicina-estetica", "otros-servicios"}


def superficie_min(texto: str | None) -> int | None:
    """Metros desde los que vale un local, según el texto de la ficha: «Desde 60 m²» o «De 40 a 70 m²» dan 60 y 40."""
    if not texto or normalizar(texto).startswith(("hasta", "menos de")):
        return None
    m = re.search(r"(\d[\d.]*)(?:(?: a | y | o | u | – |, )\d[\d.]*)*\s*m²", texto)
    return int(m.group(1).replace(".", "")) if m else None


def poblacion_min(texto: str | None) -> int | None:
    """Habitantes desde los que abre una marca, según el texto de su ficha: «Más de 30.000 habitantes» da 30000 y, si
    acepta cualquier tamaño, 0. None si no hay una cifra que comparar con la de un municipio."""
    t = normalizar(texto or "")
    if "poblaciones pequenas" in t:
        return 0
    if "menos de" in t or t.startswith("territorios"):
        return None
    cifras = [int(x.replace(".", "")) for x in re.findall(r"\d{1,3}(?:\.\d{3})+", texto or "")]
    return min(cifras) if cifras else None


def distancia_km(a: dict, b: dict) -> float:
    """Kilómetros en línea recta entre dos provincias (aproximados: basta para saber cuáles están cerca)."""
    dx = (a["lon"] - b["lon"]) * math.cos(math.radians((a["lat"] + b["lat"]) / 2))
    return math.hypot(dx, a["lat"] - b["lat"]) * 111


def mediana(valores: list) -> int | None:
    """Valor que deja a la mitad de la lista igual o por debajo (el inferior de los dos centrales si son pares)."""
    orden = sorted(valores)
    return orden[(len(orden) - 1) // 2] if orden else None

PASOS_UNIRSE = [
    ("Define tu presupuesto y tu perfil", "Calcula cuánto puedes invertir entre ahorros y financiación, y decide si vas a gestionar el negocio o a delegarlo."),
    ("Compara marcas con los mismos datos", "Inversión, canon, royalty y tamaño de la red. Usa el comparador para enfrentar tus finalistas y pregunta a cada marca por sus aperturas y cierres recientes."),
    ("Pide información y habla con franquiciados", "Solicita el dossier y llama a franquiciados actuales, también a alguno que haya dejado la red."),
    ("Revisa la información precontractual", "La marca debe entregártela por escrito al menos 20 días hábiles antes de firmar o pagar. Revísala con un abogado."),
    ("Valida el local, financia y firma", "Cierra la financiación, consigue el visto bueno del local y la licencia, y firma solo cuando todo esté por escrito."),
]


def en_rango(inversion, rango: dict) -> bool:
    if inversion is None:
        return False
    minimo, maximo = rango["min"], rango["max"]
    return (inversion > minimo or minimo == 0) and (maximo is None or inversion <= maximo)


class Sitio:
    """Todo lo que necesita una plantilla: configuración, datos, contenidos y rutas."""

    def __init__(self, raiz: Path = RAIZ, hoy: dt.date | None = None):
        self.raiz = raiz
        self.cfg = leer_json(raiz / "config.json")
        self.nombre = self.cfg["nombre"]
        # Servicio de asesoramiento al que llevan los botones de las fichas (vacío: web oficial de la marca)
        self.asesoria = self.cfg.get("asesoria") or {}
        base = self.cfg.get("ruta_base", "/").strip("/")
        self.prefijo = f"/{base}" if base else ""
        self.dominio = self.cfg["url"].rstrip("/")
        self.ahora = ahora_madrid()
        self.hoy = hoy or self.ahora.date()
        self.anio = self.hoy.year
        self.demo = bool(self.cfg.get("modo_demo"))
        self.avisos: list[str] = []
        self._turnos: dict = {}

        datos = raiz / "datos"
        self.sectores = leer_json(datos / "sectores.json")
        self.provincias = leer_json(datos / "provincias.json")
        self.franquicias = leer_json(datos / "franquicias.json")
        # Logotipo o icono oficial de cada marca: el archivo está en estaticos/logos y su origen, en datos/logos.json
        self.logos = leer_json(datos / "logos.json") if (datos / "logos.json").exists() else {}
        self.faqs = leer_json(datos / "faqs.json")
        self.servicios = leer_json(datos / "servicios.json")
        self.tipos = leer_json(datos / "tipos.json")

        self.sector = {s["id"]: s for s in self.sectores}
        self.provincia = {p["id"]: p for p in self.provincias}
        for s in self.sectores:
            s["slug"] = slug(s["nombre"])
            s["url"] = f"/franquicias/{s['slug']}/"
        self._derivar_franquicias()
        for s in self.sectores:
            s["subs"] = [{"nombre": n, "slug": slug(n)} for n in s["subsectores"]]
            s["marcas"] = [f for f in self.franquicias if f["sector"] == s["id"]]
            s["_picto"] = pictos.picto_sector(s["id"])
            s["_color"] = pictos.color_sector(s)
            invs = [f["inversion"] for f in s["marcas"] if f["inversion"] is not None]
            s["inv_min"] = min(invs) if invs else None
            s["inv_max"] = max(invs) if invs else None
            s["con_inv"] = len(invs)
        self._cargar_tipos()
        self._emparejar_fichas()
        # Sectores con marcas, de más a menos, para la portada, el menú y la página de sectores
        self.sectores_activos = sorted([s for s in self.sectores if s["marcas"]],
                                       key=lambda x: (-len(x["marcas"]), normalizar(x["nombre"])))
        self._cargar_posts()
        self._cargar_paginas()

    def _logo(self, marca: str) -> dict | None:
        """Logotipo de la marca listo para pintar, o None si no lo tenemos (entonces se usa su emblema)."""
        info = self.logos.get(marca)
        if not info:
            return None
        archivo = self.raiz / "estaticos" / "logos" / info["archivo"]
        if not archivo.exists():
            self.avisos.append(f"Falta el logotipo de {marca}: estaticos/logos/{info['archivo']}")
            return None
        ruta = f"/assets/logos/{info['archivo']}"
        version = hashlib.sha1(archivo.read_bytes()).hexdigest()[:10]
        return {"url": f"{self.url(ruta)}?v={version}", "abs": self.absoluta(ruta), "ancho": int(info["ancho"]),
                "alto": int(info["alto"]), "fondo": info.get("fondo")}

    # ── Rutas ────────────────────────────────────────────────────────────
    def url(self, ruta: str) -> str:
        if ruta.startswith(("http://", "https://", "mailto:", "tel:", "#")):
            return ruta
        return self.prefijo + ruta

    def absoluta(self, ruta: str) -> str:
        if ruta.startswith(("http://", "https://")):
            return ruta
        return self.dominio + self.url(ruta)

    # ── Franquicias ──────────────────────────────────────────────────────
    def _derivar_franquicias(self) -> None:
        for f in self.franquicias:
            s = self.sector.get(f["sector"])
            if not s:
                raise ValueError(f"La franquicia {f['slug']} usa un sector que no existe: {f['sector']}")
            if f["subsector"] not in s["subsectores"]:
                s["subsectores"].append(f["subsector"])
                self.avisos.append(f"Subsector añadido a {s['id']}: {f['subsector']}")
            # Lo que no sabemos de una marca queda en None
            for clave in ("inversion", "inversion_txt", "inversion_nota", "canon_entrada", "royalty", "publicidad",
                          "duracion", "superficie", "poblacion", "establecimientos", "fundacion", "pais", "empresa",
                          "perfil", "zonas", "web"):
                f.setdefault(clave, None)
            f.setdefault("perfiles", [])
            f.setdefault("destaca", [])
            f.setdefault("fuentes", [f["web"]] if f["web"] else [])
            # Provincia donde nació o tiene su sede, y otras en las que ya tiene algún local (pueden ser más)
            f.setdefault("sede", None)
            f.setdefault("locales_en", [])
            for pid in [f["sede"]] * bool(f["sede"]) + f["locales_en"]:
                if pid not in self.provincia:
                    raise ValueError(f"La franquicia {f['slug']} usa una provincia que no existe: {pid}")
            f["_sector"] = s
            f["_url"] = f"{s['url']}{f['slug']}/"
            f["_iniciales"] = iniciales(f["nombre"])
            f["_picto"] = pictos.picto_marca(f)
            f["_tono"] = pictos.tono_marca(f)
            f["_logo"] = self._logo(f["slug"])
            f["_sub_slug"] = slug(f["subsector"])
            f["_m2"] = superficie_min(f["superficie"])
            f["_pob_min"] = poblacion_min(f["poblacion"])
            f["_anios"] = self.anio - f["fundacion"] if f["fundacion"] else None
            f["_internacional"] = bool(f.get("internacional")) or f["pais"] not in (None, "España")
            f["_sin_local"] = bool(f.get("sin_local"))
            canon, inv = f["canon_entrada"], f["inversion"]
            f["_canon_corto"] = f.get("canon_corto") or ("No hay" if canon == 0 else euros(canon) if canon else None)
            f["_canon_txt"] = f.get("canon_txt") or f["_canon_corto"]
            f["_inv_txt"] = f["inversion_txt"] or (f"Desde {euros(inv)}" if inv else None)
            f["_sin_royalty"] = normalizar(f["royalty"] or "").startswith("no hay")
            f["_sin_publicidad"] = normalizar(f["publicidad"] or "").startswith("no hay")
            # Si además del porcentaje hay una cuota fija, el porcentaje solo no vale para comparar ni para ordenar
            mixto = f.get("royalty_pct") is not None and f.get("royalty_fijo")
            f["_royalty_num"] = 0 if f["_sin_royalty"] else None if mixto else f.get("royalty_pct")
            if f.get("royalty_corto"):
                f["_royalty_corto"] = f["royalty_corto"]
            elif f["_royalty_num"] is not None:
                f["_royalty_corto"] = "No hay" if f["_sin_royalty"] else porcentaje(f["_royalty_num"])
            elif f.get("royalty_fijo"):
                f["_royalty_corto"] = f"{euros(f['royalty_fijo'])}/mes"
            else:
                f["_royalty_corto"] = f["royalty"]
            f["_red_corta"] = f.get("red_corta") or (miles(f["establecimientos"]) if f["establecimientos"] else None)
            for k in ("_inv_txt", "_canon_txt", "_canon_corto", "_royalty_corto", "royalty", "publicidad"):
                f[k] = unir_unidades(f[k])
            f["_rango"] = next((r["id"] for r in RANGOS if en_rango(inv, r)), None)
            f["_zonas_todas"] = f["zonas"] is not None and "*" in f["zonas"]
            f["_consultado"] = dt.date.fromisoformat(f["consultado"]) if f.get("consultado") else None
            # Fecha en que la marca entró en el directorio (no cambia aunque se vuelva a consultar su web)
            f["_alta"] = dt.date.fromisoformat(f["alta"]) if f.get("alta") else f["_consultado"]
            if f.get("local_txt"):
                f["_local_txt"] = f["local_txt"]
            elif f["_sin_local"]:
                f["_local_txt"] = "Puede empezar sin local"
            elif f["superficie"]:
                f["_local_txt"] = "Sí, con local"
            else:
                f["_local_txt"] = None
            conocidos = (f["_inv_txt"], f["_canon_txt"], f["royalty"], f["publicidad"], f["duracion"],
                         f["superficie"], f["poblacion"], f["_red_corta"], f["zonas"])
            f["_completo"] = sum(1 for x in conocidos if x is not None)
            # Texto en el que busca el directorio: nombre, actividad, sector y sinónimos del sector
            extras = []
            if f["_sin_local"]:
                extras.append("sin local")
            if f["canon_entrada"] == 0:
                extras.append("sin canon")
            if f["_sin_royalty"]:
                extras.append("sin royalty")
            if f["_internacional"]:
                extras.append("internacional")
            f["_claves"] = " ".join(x for x in (SINONIMOS.get(s["id"], ""), sinonimos_sub(f["subsector"]), *extras) if x)
            f["_texto"] = normalizar(" ".join([f["nombre"], f["subsector"], s["nombre"], s["corto"], f["lema"], f["_claves"]]))
        self.franquicia = {f["slug"]: f for f in self.franquicias}
        # Orden por defecto del directorio: primero las marcas que publican más datos
        self.franquicias.sort(key=lambda x: (-x["_completo"], normalizar(x["nombre"])))
        for i, f in enumerate(self.franquicias):
            f["_orden"] = i
        fechas = [f["_consultado"] for f in self.franquicias if f["_consultado"]]
        self.consulta = max(fechas) if fechas else None
        self.consulta_min = min(fechas) if fechas else None
        # Últimas incorporaciones: por fecha de alta y, el mismo día, por nombre
        self.nuevas = sorted(self.franquicias, key=lambda x: (-(x["_alta"] or dt.date.min).toordinal(), normalizar(x["nombre"])))

    def _cargar_tipos(self) -> None:
        """Tipos de negocio con página propia (/franquicias-de/cafeterias/): agrupan uno o varios subsectores."""
        self.tipo_de = {}
        for t in self.tipos:
            t["url"] = f"/franquicias-de/{t['id']}/"
            t["_sector"] = self.sector[t["sector"]]
            claves = {(sector, slug(sub)) for sector, sub in t["incluye"]}
            for clave in claves:
                if clave in self.tipo_de:
                    raise ValueError(f"El subsector {clave} está en dos tipos: {self.tipo_de[clave]['id']} y {t['id']}")
                self.tipo_de[clave] = t
            t["marcas"] = [f for f in self.franquicias if (f["sector"], f["_sub_slug"]) in claves]
            invs = [f["inversion"] for f in t["marcas"] if f["inversion"] is not None]
            t["con_inv"] = len(invs)
            t["inv_min"], t["inv_max"], t["inv_media"] = (min(invs), max(invs), mediana(invs)) if invs else (None,) * 3
            if len(t["marcas"]) < 5:
                self.avisos.append(f"El tipo {t['id']} solo tiene {len(t['marcas'])} marcas: revisa si merece página propia.")
        cuenta: dict = {}
        for f in self.franquicias:
            f["_tipo"] = self.tipo_de.get((f["sector"], f["_sub_slug"]))
            if not f["_tipo"]:
                cuenta[(f["sector"], f["_sub_slug"])] = cuenta.get((f["sector"], f["_sub_slug"]), 0) + 1
        for (sector, sub), n in cuenta.items():
            if n >= 8 and sub not in SIN_PAGINA_DE_TIPO:
                self.avisos.append(f"{sector}/{sub} ya tiene {n} marcas y no tiene página en datos/tipos.json.")
        # De más a menos marcas, para la portada, el menú y el buscador
        self.tipos_por_marcas = sorted(self.tipos, key=lambda t: (-len(t["marcas"]), normalizar(t["nombre"])))

    def _emparejar_fichas(self) -> None:
        """Las tres franquicias relacionadas de cada ficha: dos de su misma actividad y una de su sector con inversión.

        Cada grupo se recorre en círculo, en un orden fijo: una ficha enlaza a las que le siguen y recibe enlaces
        de las que van delante. Así todas reciben alguno, que es lo que ayuda a los buscadores a encontrarlas.
        """
        ruedas: dict = {}
        for f in sorted(self.franquicias, key=lambda x: hashlib.sha1(x["slug"].encode("utf-8")).hexdigest()):
            for clave in ((f["sector"], f["_sub_slug"]), f["sector"], None):
                ruedas.setdefault(clave, []).append(f)
        puesto = {clave: {f["slug"]: i for i, f in enumerate(rueda)} for clave, rueda in ruedas.items()}

        def siguientes(f, clave) -> list:
            i = puesto[clave][f["slug"]]
            return ruedas[clave][i + 1:] + ruedas[clave][:i]

        def tercera(x) -> bool:
            # Con inversión conocida; o la única de su actividad, que no recibe enlaces de otro modo
            return x["inversion"] is not None or len(ruedas[(x["sector"], x["_sub_slug"])]) == 1

        for f in self.franquicias:
            del_sector = siguientes(f, f["sector"])
            elegidas = {x["slug"]: x for x in siguientes(f, (f["sector"], f["_sub_slug"]))[:2]}
            otra = next((x for x in del_sector if tercera(x) and x["slug"] not in elegidas), None)
            resto = del_sector if len(del_sector) >= 3 else del_sector + siguientes(f, None)
            for x in ([otra] if otra else []) + resto:
                if len(elegidas) == 3:
                    break
                elegidas.setdefault(x["slug"], x)
            f["_relacionadas"] = list(elegidas.values())

    def coleccion(self, cid: str) -> list:
        F = self.franquicias
        por_nombre = lambda f: normalizar(f["nombre"])  # noqa: E731
        if cid == "condiciones":
            return sorted([f for f in F if f["inversion"] is not None and f["canon_entrada"] is not None
                           and (f["_royalty_num"] is not None or f.get("royalty_fijo"))], key=lambda f: f["inversion"])
        if cid == "sin-canon":
            return sorted([f for f in F if f["canon_entrada"] == 0], key=por_nombre)
        if cid == "sin-local":
            return sorted([f for f in F if f["_sin_local"]],
                          key=lambda f: (f["inversion"] is None, f["inversion"] or 0, por_nombre(f)))
        if cid == "baratas":
            return sorted([f for f in F if f["inversion"] is not None and f["inversion"] <= 60000], key=lambda f: f["inversion"])
        if cid == "exito":
            return sorted([f for f in F if (f["establecimientos"] or 0) >= 50 or (f["_anios"] or 0) >= 15],
                          key=lambda f: (-(f["establecimientos"] or 0), -(f["_anios"] or 0)))
        if cid == "internacionales":
            return sorted([f for f in F if f["_internacional"]], key=por_nombre)
        raise KeyError(cid)

    def en_provincia(self, pid: str) -> list:
        """Marcas que no excluyen la provincia: la incluyen, buscan en toda España o no publican sus zonas."""
        lista = [f for f in self.franquicias if f["zonas"] is None or f["_zonas_todas"] or pid in f["zonas"]]
        return sorted(lista, key=lambda f: (f["zonas"] is None, -f["_completo"], normalizar(f["nombre"])))

    def de_provincia(self, pid: str) -> tuple:
        """Dos listas: las marcas nacidas en la provincia o con sede en ella, y las de fuera que ya tienen algún local."""
        return ([f for f in self.franquicias if f["sede"] == pid], [f for f in self.franquicias if pid in f["locales_en"]])

    def con_sede_cerca(self, pid: str, km: int = 220) -> list:
        """Marcas con sede en las cuatro provincias más próximas, de la más cercana a la más lejana."""
        aqui = self.provincia[pid]
        cerca = sorted((distancia_km(aqui, p), p["id"]) for p in self.provincias if p is not aqui)
        return [f for d, x in cerca[:4] if d <= km for f in self.franquicias if f["sede"] == x]

    def para_provincia(self, pid: str, n: int) -> list:
        """Las marcas de en_provincia en el orden en que las enseña su página.

        Abren la lista n marcas con bastantes datos que caben por población en algún municipio. Se reparten por turnos
        entre las provincias: cada página empieza por unas distintas y todas las marcas pasan por varias.
        """
        lista = self.en_provincia(pid)
        propias = {f["slug"] for grupo in self.de_provincia(pid) for f in grupo}
        mayor = max(hab for _, hab in self.provincia[pid]["municipios"])
        valen = {f["slug"] for f in lista if f["slug"] not in propias and (f["_pob_min"] or 0) <= mayor}
        turno = [f for f in self.franquicias if f["_completo"] >= 3]
        inicio = self.provincias.index(self.provincia[pid]) * n
        primeras: dict = {}
        for i in range(inicio, inicio + 4 * len(turno)):
            if len(primeras) == n:
                break
            vuelta, puesto = divmod(i, len(turno))
            f = self._turno(turno, vuelta)[puesto]
            if f["slug"] in valen:
                primeras.setdefault(f["slug"], f)
        return sorted(primeras.values(), key=lambda f: f["_orden"]) + [f for f in lista if f["slug"] not in primeras]

    def _turno(self, marcas: list, vuelta: int) -> list:
        """Las marcas barajadas siempre igual en cada vuelta del reparto de para_provincia."""
        if vuelta not in self._turnos:
            self._turnos[vuelta] = sorted(marcas, key=lambda f: hashlib.sha1(f"{vuelta}-{f['slug']}".encode("utf-8")).hexdigest())
        return self._turnos[vuelta]

    def por_rango(self, rid: str) -> list:
        rango = next(r for r in RANGOS if r["id"] == rid)
        return sorted([f for f in self.franquicias if en_rango(f["inversion"], rango)], key=lambda f: f["inversion"])

    def por_perfil(self, perfil: str) -> list:
        return [f for f in self.franquicias if perfil in f["perfiles"]]

    # ── Contenidos ───────────────────────────────────────────────────────
    def _cargar_posts(self) -> None:
        self.posts = []
        carpeta = self.raiz / "contenido" / "actualidad"
        for ruta in sorted(carpeta.glob("*.md")):
            meta, cuerpo = front_matter(ruta.read_text(encoding="utf-8"))
            try:
                fecha = dt.date.fromisoformat(str(meta.get("fecha", ""))[:10])
            except ValueError:
                self.avisos.append(f"{ruta.name}: falta la fecha o no tiene el formato AAAA-MM-DD; se omite.")
                continue
            if not meta.get("titulo"):
                self.avisos.append(f"{ruta.name}: falta el título; se omite.")
                continue
            categoria = meta.get("categoria", "noticias")
            if categoria not in CATEGORIAS:
                self.avisos.append(f"{ruta.name}: categoría desconocida '{categoria}', se usa 'noticias'.")
                categoria = "noticias"
            sector = meta.get("sector") or None
            if sector and sector not in self.sector:
                self.avisos.append(f"{ruta.name}: sector desconocido '{sector}'.")
                sector = None
            ident = meta.get("slug") or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", ruta.stem)
            self.posts.append({
                "slug": ident,
                "archivo": ruta.name,
                "titulo": meta["titulo"],
                "fecha": fecha,
                "categoria": categoria,
                "sector": sector,
                "resumen": meta.get("resumen", ""),
                "gancho": meta.get("gancho") or meta.get("resumen", ""),
                "destacado": meta.get("destacado") or CATEGORIAS[categoria]["singular"],
                "autor": meta.get("autor") or "Redacción",
                "patrocinado": str(meta.get("patrocinado", "")).lower() in ("si", "sí", "true", "1"),
                "cuerpo": cuerpo,
                "url": f"/actualidad/{ident}/",
            })
        vistos = set()
        for p in self.posts:
            if p["slug"] in vistos or p["slug"] in CATEGORIAS:
                raise ValueError(f"Slug de publicación repetido o reservado: {p['slug']}")
            vistos.add(p["slug"])
        self.posts.sort(key=lambda p: (p["fecha"], p["slug"]), reverse=True)
        self.publicadas = [p for p in self.posts if p["fecha"] <= self.hoy]
        self.programadas = sorted([p for p in self.posts if p["fecha"] > self.hoy], key=lambda p: p["fecha"])

    def _cargar_paginas(self) -> None:
        self.paginas = {}
        for ruta in sorted((self.raiz / "contenido" / "paginas").glob("*.md")):
            meta, cuerpo = front_matter(ruta.read_text(encoding="utf-8"))
            self.paginas[ruta.stem] = {"meta": meta, "cuerpo": cuerpo}
