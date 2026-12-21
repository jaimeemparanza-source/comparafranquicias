# Compara Franquicias

Portal de franquicias con la misma estructura que un gran directorio del sector: directorio por sectores, fichas de cada marca, listas (rentables, de éxito, top 20, más buscadas, baratas, internacionales), franquicias por inversión y por provincia, noticias diarias, rankings, guía del franquiciado, preguntas frecuentes, asistente, comparador, calculadora de rentabilidad y páginas para franquiciadores.

Es una web estática: se genera con Python (sin instalar nada más) y se puede alojar gratis en GitHub Pages, Netlify o Cloudflare Pages.

> **Modo demostración.** Las 46 marcas, sus cifras y las visitas son ficticias. Antes de publicar, sustitúyelas por marcas reales y cambia `"modo_demo": true` a `false` en `config.json`.

## Ver la web en tu ordenador

Necesitas Python 3.10 o superior.

```
python build.py
python servidor.py
```

Abre http://localhost:8765. Cada vez que cambies algo, vuelve a ejecutar `python build.py`.

## Noticias que se actualizan cada día

Cada noticia es un archivo de texto en `contenido/actualidad/`. La fecha del archivo es el día en que se publica:

- Las noticias con fecha de hoy o anterior aparecen en la web.
- Las de fechas futuras quedan **programadas** y aparecen solas ese día.
- La tarea automática (`.github/workflows/publicar-cada-dia.yml`) regenera la web todas las mañanas a las 7:05, así que la noticia del día sale publicada sin que tengas que hacer nada.
- La noticia de hoy lleva la etiqueta «Hoy» y la sección muestra la fecha de la última actualización.

Para escribir la siguiente noticia:

```
python nueva_publicacion.py "Título de la noticia" --categoria noticias
```

El script busca el primer día libre y crea el archivo con la plantilla. Categorías: `noticias`, `guias`, `reportajes`, `rankings`, `entrevistas` e `historias`. Con `--sector hosteleria` (o cualquier identificador de `datos/sectores.json`) la noticia se relaciona con las marcas de ese sector.

Formato de cada archivo:

```
---
titulo: Título de la noticia
fecha: 2026-12-08
categoria: noticias
sector: hosteleria
resumen: Una o dos frases. Se usan en Google y en las tarjetas.
destacado: Texto corto que aparece grande en la portada de la noticia
---

Texto en Markdown: ## para titulares, - para listas, **negrita**, [enlaces](/franquicias/), tablas con |.
```

Dentro del texto puedes insertar rankings que se calculan con los datos del directorio:

```
{{franquicias orden=aperturas limite=10}}
{{franquicias max=30000 orden=inversion}}
{{franquicias sector=lavanderias orden=establecimientos}}
{{franquicias filtro=sin-canon}}
```

Al generar la web, `build.py` te avisa si quedan menos de 7 días de noticias programadas.

## Publicar la web en Internet con GitHub Pages

1. Crea un repositorio en GitHub y sube el contenido de esta carpeta.
2. En el repositorio: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. En `config.json`, pon en `url` la dirección final de la web. Si la web queda en `https://usuario.github.io/repositorio/`, pon además `"ruta_base": "/repositorio/"`. Con dominio propio, deja `"ruta_base": "/"`.
4. Sube los cambios. La web se publica en unos minutos y, desde entonces, cada mañana.

GitHub pausa las tareas programadas de los repositorios sin actividad durante 60 días: subir noticias nuevas lo evita.

**Netlify o Cloudflare Pages:** comando de construcción `python build.py`, carpeta de publicación `public`. Para la publicación diaria, crea un *build hook* y llámalo cada mañana (por ejemplo, con la propia tarea de GitHub Actions).

## Configuración (`config.json`)

| Campo | Para qué sirve |
| --- | --- |
| `url`, `ruta_base` | Dirección pública de la web (enlaces, sitemap, RSS y datos para Google). |
| `modo_demo` | Muestra los avisos de datos ficticios. |
| `contacto` | Emails, teléfono, dirección y horario que aparecen en la web. |
| `redes` | Enlaces a tus perfiles (aparecen en el pie si los rellenas). |
| `formularios.endpoint` | Dirección a la que se envían las solicitudes (JSON por POST). Sin ella, los formularios funcionan en modo demostración y no envían nada. Sirve Formspree, Make, n8n o tu propio servidor. |
| `formularios.endpoint_newsletter` | Dirección para las altas en la newsletter (si está vacía, se usa la anterior). |
| `analitica.ga4_id` | Google Analytics 4. Solo se carga si la persona acepta las cookies analíticas (ver «Medición y asesoramiento»). |
| `asesoria` | Destino de los botones de asesoramiento de fichas y tarjetas y del bloque del final de cada ficha, con sus UTM. Si `url` queda vacía, los botones vuelven a la web oficial de cada marca y el bloque desaparece. |
| `analitica.google_site_verification`, `bing_site_verification` | Códigos de verificación de Google Search Console y Bing Webmaster Tools. |
| `publicacion.hora` | Hora de publicación que se indica a Google y en el RSS. |
| `publicacion.indexnow_clave` | Clave de IndexNow para avisar a Bing de cada noticia nueva. |

## Medición y asesoramiento

**Propiedad de Google Analytics 4:** «Compara Franquicias» (G-37FF7LCH87), en la cuenta «IA Franquicias». IA Franquicias tiene su propia propiedad: cada web se mide por separado y el paso de una a otra se sigue con las UTM.

**Consentimiento (Consent Mode v2, modo básico):** `app.js` declara todo denegado al cargar y no descarga `gtag.js` hasta que la persona acepta las cookies analíticas. Los eventos que ocurren antes de decidir esperan en memoria y solo se envían si acepta. Si rechaza, se descartan. Si retira el consentimiento después, se desactiva la medición, se borran las cookies `_ga` y `_ga_*` y se recarga la página para que `gtag.js` no siga cargado.

**Bloque del final de la ficha:** «¿Quieres saber más sobre esta franquicia?», con el botón «Quiero saber más». Lo genera `ficha_pagina` en `motor/paginas.py` para todas las fichas, también las nuevas, mientras `asesoria.url` tenga valor. Lleva a la página de asesoramiento para inversores de IA Franquicias.

**Enlaces de asesoramiento:** los construye `url_asesoria` en `motor/ui.py`. Todos llevan `utm_source=compara_franquicias`, `utm_medium=referral`, `utm_campaign=asesoramiento_inversores`, `utm_content=<slug de la ficha>`, `franquicia=<nombre>` y `ficha=<URL de la ficha>`. La landing de IA Franquicias lee esos datos y los adjunta a la solicitud. Nunca llevan datos personales.

**Eventos de GA4:**

| Evento | Cuándo | Parámetros |
| --- | --- | --- |
| `view_franchise` | Visita a una ficha | `franchise_slug`, `franchise_name`, `franchise_sector` |
| `click_advisory` | Clic en cualquier enlace de asesoramiento (una vez por clic, aunque sea doble) | Los anteriores y `button_location`: `cabecera`, `lateral`, `barra_movil`, `final` o `tarjeta` |
| `franchise_interest` | Primera vez en la visita a la ficha que se usa cada acción de interés | Los de la ficha e `interest_action`: `asesoramiento`, `como_contactar`, `comparar` (solo al añadirla), `calculadora`, `fuente_oficial`, `web_oficial`, `email` o `telefono` |

Las acciones de interés se marcan con `data-interes` en la plantilla, y los enlaces de asesoramiento con `data-asesoria` (lo añade `datos_asesoria`). Para medir un botón nuevo, basta con añadirle uno de esos atributos.

**En GA4** están creadas las dimensiones personalizadas de evento «Franquicia slug», «Franquicia nombre», «Franquicia sector», «Accion de interes» y «Ubicacion del boton». `click_advisory` debe ser evento clave: GA4 solo deja marcarlo (estrella en Administrar > Eventos > Eventos recientes) cuando ya lo muestra en esa lista, hasta 24 horas después del primer evento recibido. Los datos de eventos se conservan 14 meses. Las «Interacciones con formularios» de la medición mejorada están desactivadas para no duplicar eventos.

## Sustituir los datos de ejemplo

- `datos/franquicias.json`: una entrada por marca. Los campos `zonas` (`["*"]` = toda España, o identificadores de `datos/provincias.json`), `perfiles` (`autoempleo`, `inversor`, `multifranquicia`), `aperturas_12m` y `retorno_meses` alimentan los rankings, las listas y el asistente. `visitas` ordena «Más buscadas»: sustitúyelo por las visitas reales de tu analítica.
- `datos/sectores.json`: sectores, subsectores, textos y claves de cada sector.
- `datos/servicios.json`: planes y precios para franquiciadores (los actuales son de ejemplo).
- `datos/faqs.json`: preguntas frecuentes.
- `contenido/paginas/`: guía del franquiciado, quiénes somos y textos legales.

**Textos legales:** el aviso legal y las políticas de privacidad y cookies son plantillas con datos entre corchetes. Complétalas y revísalas con un asesor antes de publicar.

## Lo que ya incluye para posicionar en buscadores

- Una página propia para cada franquicia, sector, provincia, rango de inversión, lista y noticia, con título y descripción únicos.
- Datos estructurados para Google: organización, web con buscador, migas de pan, listas, artículos y preguntas frecuentes.
- `sitemap.xml`, `robots.txt`, `rss.xml` (con el texto completo de cada noticia) y `llms.txt`.
- Etiquetas Open Graph para que los enlaces se vean bien al compartirlos. Con Pillow instalado (`pip install pillow`, ya incluido en la tarea diaria) cada noticia tiene su propia imagen con el título.
- Web rápida, sin librerías externas, adaptada a móvil, con modo oscuro y accesible con teclado.

## Estructura de carpetas

```
build.py                 genera la web en public/
servidor.py              servidor local para verla
nueva_publicacion.py     crea la siguiente noticia
avisar_buscadores.py     aviso opcional a buscadores (IndexNow)
config.json              configuración general
datos/                   franquicias, sectores, provincias, planes y preguntas
contenido/actualidad/    noticias (una por archivo y día)
contenido/paginas/       guía, quiénes somos y textos legales
estaticos/               estilos, JavaScript e imágenes
motor/                   plantillas y lógica del generador
```
