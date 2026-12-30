# Arquitectura de la información

Compara Franquicias tiene cuatro funciones: **directorio** de marcas con sus datos oficiales, **comparador**, **diario** de la franquicia con una edición cada mañana y **puerta al asesoramiento** de IA Franquicias para quien quiere ayuda antes de invertir. Quien quiere saber más de una marca concreta deja sus datos en la ficha y le contacta el portal ([formularios.md](formularios.md)).

## Navegación principal

| Menú | Contenido |
| --- | --- |
| Franquicias | Directorio completo, búsqueda por inversión, por provincia, listas con criterio explicado (condiciones publicadas, sin canon, sin local, baratas, consolidadas, internacionales) |
| Sectores | Los sectores con marcas y los tipos de negocio con página propia |
| Comparador | Hasta tres marcas lado a lado |
| Actualidad | La portada del diario, sus secciones (Aperturas, Marcas, Inversión, Oportunidades y Mercado), «Sin confirmar», los reportajes, rankings y guías, y el archivo |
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
| `/sectores/` | Todos los sectores y los tipos de negocio (`#tipos-de-negocio`) |
| `/franquicias-de/{tipo}/` | Tipo de negocio: cafeterías, heladerías, peluquerías… Son 53 y salen de `datos/tipos.json` |
| `/franquicias-por-inversion/` | Rangos de inversión |
| `/franquicias-por-provincias/`, `/franquicias-en/{provincia}/` | Provincias |
| `/franquicias-con-condiciones-publicadas/`, `/franquicias-sin-canon/`, `/franquicias-sin-local/`, `/franquicias-baratas/`, `/franquicias-de-exito/`, `/franquicias-internacionales/` | Listas, cada una con su criterio a la vista |
| `/comparador/?f=a,b,c` | Comparador (estado en la URL; `dif=1` activa «Solo diferencias») |
| `/asistente/` | Asistente que ordena las marcas según tus respuestas |
| `/calculadora-de-rentabilidad/?franquicia={marca}` | Calculadora con los datos de una marca y valores de ejemplo marcados |
| `/asesoramiento/` | Explicación del servicio de IA Franquicias |
| `/actualidad/` | Portada del diario: artículo principal, breves, lo último, lo que está sin confirmar y una columna por sección |
| `/actualidad/{seccion}/` | Una sección. «Mercado» conserva la dirección `/actualidad/noticias/` |
| `/actualidad/sin-confirmar/`, `/actualidad/archivo/` | Lo que está sin confirmar y en qué quedó lo anterior; todas las publicaciones por mes |
| `/actualidad/{articulo}/` | Un artículo. Lo que no llega a confirmarse en 60 días pasa a `noindex` |
| `/rankings/` | Rankings calculados con los datos del directorio |
| `/guia-del-franquiciado/`, `/preguntas-frecuentes/` | Guías |
| `/buscar/` | Resultados del buscador general (`noindex`) |
| `/anunciate/`, `/registra-tu-franquicia/`, `/contacto/` | Franquiciadores y contacto |
| `/quienes-somos/`, `/politica-editorial/`, `/aviso-legal/`, `/politica-de-privacidad/`, `/politica-de-cookies/` | Institucional y legal |

## Estado en la URL

El directorio guarda en la URL la búsqueda (`q`), el sector, el subsector, la inversión, el perfil, el orden y las casillas (`sin-local=1`, `sin-canon=1`…), sin recargar la página. Un enlace copiado abre el mismo listado. Los valores que no existen se ignoran.

## Listados

- Un listado de más de 30 marcas lleva en la página las 24 primeras (`EN_PAGINA` en `motor/paginas.py`). `app.js` pide las demás a `/datos/franquicias.json` al bajar, al filtrar u ordenar, o con el botón «Ver más franquicias». Si la descarga falla, lo dice y deja volver a intentarlo.
- Debajo hay un índice alfabético plegado con enlaces a todas las marcas de la lista. Sirve sin JavaScript y a los buscadores.
- La tarjeta se dibuja en dos sitios: `tarjeta` en `motor/ui.py` y `htmlTarjeta` en `estaticos/js/app.js`. Un cambio en una hay que hacerlo también en la otra.
- Cada ficha termina con tres franquicias relacionadas: dos de su misma actividad y otra de su sector con inversión conocida, si la hay. Salen de una rueda con orden fijo (`_emparejar_fichas` en `motor/sitio.py`), de modo que todas las fichas reciben enlaces desde otras fichas.

## Páginas que no se repiten

Google descarta las páginas casi iguales, así que cada una tiene que aportar algo que las demás no tengan:

- **Tipo de negocio** (`tipo_pagina`): texto propio, qué mirar antes de decidir, los costes de sus marcas y dos preguntas propias. La mediana solo se da con cinco marcas o más. Los subsectores «Otros…» y los que tienen pocas marcas no tienen página.
- **Provincia** (`provincia_pagina`): primero las marcas nacidas en ella y las que ya tienen locales; después un párrafo propio, los municipios con las marcas que caben por población y, al final, todas las marcas. Las 24 primeras tarjetas se reparten por turnos entre las provincias (`para_provincia`). La página no promete que una marca busque franquiciados allí si no lo sabemos.
- **Franquicias baratas** (`baratas_pagina`): las seis más económicas de cada sector y qué hay detrás de un precio bajo. La lista completa con filtros está en `/franquicias-por-inversion/hasta-60000-euros/`.

## Búsqueda

- Cada marca tiene un texto de búsqueda con su nombre, actividad, sector, lema y dos listas de sinónimos (`motor/sitio.py`):
  - `SINONIMOS` por sector: solo palabras que valen para todo el sector («restaurante» encuentra toda la hostelería).
  - `SINONIMOS_SUB` por actividad: «pizza» encuentra pizzerías e italianos, no todos los restaurantes.
- Sin tildes ni mayúsculas, y con plurales («hamburguesas» encuentra «hamburguesa»).
- Las palabras vacías («de», «en», «franquicia»…) no cuentan.

## Datos

- `datos/franquicias.json`: 1.291 marcas. Cada una guarda sus enlaces de comprobación en `fuentes` y la fecha en `consultado`. Lo que falta queda en `null` y se muestra como «Sin datos». La web no dice de dónde salen los datos: solo muestra la fecha de revisión.
- `/datos/actualidad.json`: lo que necesita la redacción automática (lo publicado, las páginas que se pueden enlazar y los próximos análisis). Lo genera `build.py` ([para qué sirve](redaccion-automatica.md#la-pauta-datosactualidadjson)).
- `datos/tipos.json`: 53 tipos de negocio, que cubren 845 marcas. Un subsector solo puede estar en uno: si se repite, la construcción se para.
- `datos/provincias.json`: 52 provincias, con su párrafo y 390 municipios con la población redondeada.
- `alta`: fecha en que la marca entró en el directorio. Ordena «Más recientes» y no cambia cuando se vuelve a consultar la web.
- `datos/sectores.json`: 35 sectores, todos con marcas, y sus subsectores. Si un sector se queda sin marcas, aparece como «sin marcas todavía» y su página no se indexa.
