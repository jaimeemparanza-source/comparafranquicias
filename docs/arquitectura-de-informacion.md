# Arquitectura de la información

Compara Franquicias tiene cuatro funciones: **directorio** de marcas con sus datos oficiales, **comparador**, **medio** con una publicación al día y **puerta al asesoramiento** de IA Franquicias para quien quiere ayuda antes de invertir. Quien quiere saber más de una marca concreta deja sus datos en la ficha y le contacta el portal ([formularios.md](formularios.md)).

## Navegación principal

| Menú | Contenido |
| --- | --- |
| Franquicias | Directorio completo, búsqueda por inversión, por provincia, listas con criterio explicado (condiciones publicadas, sin canon, hasta 60.000 €, consolidadas, internacionales) |
| Sectores | Los sectores con marcas y sus actividades (subsectores) |
| Comparador | Hasta tres marcas lado a lado |
| Actualidad | Noticias, guías, reportajes, rankings, entrevistas e historias |
| Guías | Guía del franquiciado, preguntas frecuentes, asistente y calculadora |
| Asesoramiento (botón) | Página que explica el servicio de IA Franquicias y enlaza a él |
| Lupa | Buscador general (marcas, sectores, provincias y publicaciones) |

## Rutas

Las direcciones no cambian con el rediseño. GitHub Pages no permite redirecciones 301, así que cambiar una URL indexada la perdería.

| Ruta | Página |
| --- | --- |
| `/` | Portada |
| `/franquicias/` | Directorio con búsqueda, filtros y orden |
| `/franquicias/{sector}/` | Sector |
| `/franquicias/{sector}/{marca}/` | Ficha de la marca, con el formulario para recibir más información sobre ella (`#informacion`) |
| `/sectores/` | Todos los sectores |
| `/franquicias-por-inversion/` | Rangos de inversión |
| `/franquicias-por-provincias/`, `/franquicias-en/{provincia}/` | Provincias |
| `/franquicias-con-condiciones-publicadas/`, `/franquicias-sin-canon/`, `/franquicias-baratas/`, `/franquicias-de-exito/`, `/franquicias-internacionales/` | Listas, cada una con su criterio a la vista |
| `/comparador/?f=a,b,c` | Comparador (estado en la URL; `dif=1` activa «Solo diferencias») |
| `/asistente/` | Asistente que ordena las marcas según tus respuestas |
| `/calculadora-de-rentabilidad/?franquicia={marca}` | Calculadora con los datos de una marca y valores de ejemplo marcados |
| `/asesoramiento/` | Explicación del servicio de IA Franquicias |
| `/actualidad/…`, `/rankings/` | Publicaciones y categorías |
| `/guia-del-franquiciado/`, `/preguntas-frecuentes/` | Guías |
| `/buscar/` | Resultados del buscador general (`noindex`) |
| `/anunciate/`, `/registra-tu-franquicia/`, `/contacto/` | Franquiciadores y contacto |
| `/quienes-somos/`, `/aviso-legal/`, `/politica-de-privacidad/`, `/politica-de-cookies/` | Institucional y legal |

## Estado en la URL

El directorio guarda en la URL la búsqueda (`q`), el sector, el subsector, la inversión, el perfil, el orden y las casillas (`sin-local=1`, `sin-canon=1`…), sin recargar la página. Un enlace copiado abre el mismo listado. Los valores que no existen se ignoran.

## Listados

- Un listado de más de 30 marcas lleva en la página las 24 primeras (`EN_PAGINA` en `motor/paginas.py`). `app.js` pide las demás a `/datos/franquicias.json` al bajar, al filtrar u ordenar, o con el botón «Ver más franquicias». Si la descarga falla, lo dice y deja volver a intentarlo.
- Debajo hay un índice alfabético plegado con enlaces a todas las marcas de la lista. Sirve sin JavaScript y a los buscadores.
- La tarjeta se dibuja en dos sitios: `tarjeta` en `motor/ui.py` y `htmlTarjeta` en `estaticos/js/app.js`. Un cambio en una hay que hacerlo también en la otra.
- Cada ficha termina con tres franquicias relacionadas: dos de su misma actividad y otra de su sector con inversión conocida, si la hay. Salen de una rueda con orden fijo (`_emparejar_fichas` en `motor/sitio.py`), de modo que todas las fichas reciben enlaces desde otras fichas.

## Búsqueda

- Cada marca tiene un texto de búsqueda con su nombre, actividad, sector, lema y dos listas de sinónimos (`motor/sitio.py`):
  - `SINONIMOS` por sector: solo palabras que valen para todo el sector («restaurante» encuentra toda la hostelería).
  - `SINONIMOS_SUB` por actividad: «pizza» encuentra pizzerías e italianos, no todos los restaurantes.
- Sin tildes ni mayúsculas, y con plurales («hamburguesas» encuentra «hamburguesa»).
- Las palabras vacías («de», «en», «franquicia»…) no cuentan.

## Datos

- `datos/franquicias.json`: 1.291 marcas. Cada dato sale de la web oficial de la marca, con `fuentes` y la fecha de `consultado`. Lo que la marca no publica queda en `null` y se muestra como «Sin datos». La web presenta los datos como investigación propia y no muestra `fuentes`: solo la fecha de revisión.
- `alta`: fecha en que la marca entró en el directorio. Ordena «Más recientes» y no cambia cuando se vuelve a consultar la web.
- `datos/sectores.json`: 35 sectores, todos con marcas, y sus subsectores. Si un sector se queda sin marcas, aparece como «sin marcas todavía» y su página no se indexa.
