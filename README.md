# Compara Franquicias

Directorio y comparador de franquicias en España: https://www.comparafranquicias.es

- **Directorio** de 1.291 marcas (inversión, canon, royalty, local, contrato, red), con la fecha de la última revisión. Lo que no sabemos aparece como «Sin datos».
- **Búsqueda, filtros y orden** con el estado guardado en la URL.
- **Comparador** de hasta tres marcas.
- **Sectores, provincias, rangos de inversión y listas** con el criterio de cada una a la vista.
- **Actualidad:** un diario con noticias de marcas, aperturas, inversión y oportunidades, con edición nueva cada día a las 07:59.
- **Herramientas:** asistente, calculadora de rentabilidad con valores de ejemplo marcados, guía del franquiciado y preguntas frecuentes.
- **Formulario en cada ficha:** quien quiere saber más de una marca deja su nombre, su teléfono y su email, y le contacta el portal ([cómo se envía](docs/formularios.md)).
- **Asesoramiento:** los botones de asesoramiento y el bloque «¿Quieres saber más sobre esta franquicia?» de cada ficha llevan al servicio para inversores de IA Franquicias, con la marca que se estaba mirando en la URL ([parámetros](docs/integracion-ia-franquicias.md)).
- **Medición:** Google Analytics 4, solo si la persona acepta las cookies analíticas.

Es una web estática: se genera con Python, sin dependencias, y se publica en GitHub Pages.

## Ver la web en tu ordenador

Necesitas Python 3.10 o superior.

```
python build.py
python servidor.py
```

Abre http://localhost:8765. Cada vez que cambies algo, vuelve a ejecutar `python build.py`. Con `python build.py --fecha 2026-12-31` ves la web tal como saldrá ese día.

Pillow (`pip install pillow`) es opcional en local: sin él no se generan las imágenes para redes sociales. La tarea automática ya lo instala.

## Actualidad: el diario

«Actualidad Franquicias» sale cada día a las 07:59, hora de Madrid. La edición la escribe una tarea programada de Claude sin que nadie la apruebe: la entrega en una rama, y GitHub la comprueba, la guarda en `contenido/actualidad/` y regenera la web. Cómo elige las noticias, qué controles pasa cada texto, cómo se corrige o se para y qué ocurre si falla está en [docs/redaccion-automatica.md](docs/redaccion-automatica.md).

La tarea `.github/workflows/publicar-cada-dia.yml` publica la web con cada cambio en `main`, y `.github/workflows/recibir-edicion.yml` recibe la edición del día. Las dos comprueban cada mañana si ha salido y, si no, publican un artículo de `contenido/reserva/`.

### Escribir una publicación a mano

```
python nueva_publicacion.py "Título de la publicación" --categoria guias --sector hosteleria
```

Crea un borrador para el primer día libre. Ese día no se escribe otro artículo: el tuyo sale a su hora. Las publicaciones con fecha futura quedan programadas.

- **Secciones del diario:** `aperturas`, `marcas`, `inversion`, `oportunidades` y `noticias` (en la web se llama «Mercado»).
- **Contenido que no depende del día:** `guias`, `reportajes`, `rankings`, `entrevistas` e `historias`.
- Con `--sector hosteleria` (o cualquier identificador de `datos/sectores.json`) se relaciona con las marcas de ese sector.

Formato:

```
---
titulo: Título de la publicación
fecha: 2026-12-08
categoria: guias
sector: hosteleria
resumen: Una o dos frases. Se usan en Google y en las tarjetas.
destacado: Texto corto que aparece grande en la cubierta
marcas: ["granier"]
---

Texto en Markdown: ## para titulares, - para listas, **negrita**, [enlaces](/franquicias/), tablas con |.
```

Los demás campos (`estado`, `claves`, `breves`, `ia`, `correccion`…) están en [la cabecera de un artículo](docs/redaccion-automatica.md#la-cabecera-de-un-artículo).

Dentro del texto se pueden insertar listas calculadas con los datos del directorio:

```
{{franquicias max=60000 orden=inversion}}
{{franquicias sector=lavanderias orden=establecimientos}}
{{franquicias filtro=sin-canon}}
```

Una lista sin `limite` ni `max` que pase de 30 marcas se queda en las 20 primeras con ese dato y enlaza al listado completo del directorio.

## Datos de las marcas

`datos/franquicias.json` tiene una entrada por marca. Reglas:

- Cada marca guarda sus enlaces de comprobación en `fuentes` y la fecha en `consultado`. Los textos se escriben con palabras propias y nunca se copian otros directorios.
- La web no dice de dónde salen los datos ni quién los da: ni fuentes, ni «investigación propia», ni «según la marca», tampoco en las descripciones para buscadores, en los datos estructurados ni en los JSON públicos. Solo muestra la fecha de la última revisión (`consultado`) y «Cifras orientativas» junto a los números. Así lo decidió el titular el 26 de diciembre de 2026.
- Desde el 2 de enero de 2027, también por decisión del titular, la web no escribe que la marca no ha validado las cifras (queda solo en el aviso legal) ni que el asesoramiento no lo presta la marca. Los bloques de asesoramiento siguen nombrando a IA Franquicias en su texto.
- Si no conocemos las zonas en las que busca una marca (`zonas` en `null`), la ficha invita a preguntar por la exclusividad de la zona y lleva a su formulario.
- En los textos de las fichas no se escribe «según la marca», «según su web», «su página», «no publica» ni «hemos encontrado»: se usa «no tenemos el dato» o «hay dos cifras». Las promesas de la marca sobre ventas, márgenes o plazos de recuperación van solo en `destaca` («Lo que destaca la marca») y siempre como cifra orientativa o estimada, para no presentarlas como datos propios.
- Si falta un dato, se deja en `null` y la web muestra «Sin datos». Nunca se estima. Los que faltan se buscan en la web o en el dossier de la propia marca.
- «¿Necesita local?» (`local_txt`) es el único campo que se puede responder por el tipo de negocio, y solo cuando no hay duda: una cafetería, un gimnasio o una tienda necesitan local. Si no está claro (limpieza, reformas, seguros, mensajería), se deja vacío.
- Si una marca cobra cuota y porcentaje, se guardan los dos números (`royalty_fijo`, al mes, y `royalty_pct`): la calculadora los suma y los rankings no comparan esa marca. Si la publicidad va dentro del royalty, el texto empieza por «Incluida» y la calculadora no la suma.
- `establecimientos` solo lleva cifras de España (alguna incluye Portugal o Andorra), porque con ellas se calculan los rankings, las medias por sector y el orden «Más locales». Si solo conocemos el total con otros países, se deja en `null` y la cifra va en `red_txt` y `red_corta` («Más de 5.000 (mundo)»).
- `alta` es la fecha en que la marca entró en el directorio.
- `sede` es la provincia donde nació la marca o tiene su sede, y `locales_en`, otras en las que sabemos que ya trabaja (los identificadores están en `datos/provincias.json`). Alimentan las páginas de provincia y la frase «Nació en…» de la ficha. En caso de duda se dejan sin poner.
- Una ficha se puede ampliar con campos opcionales, que solo se ven si están:
  - texto: `historia`, `modelo`, `publico`;
  - costes: `capital_propio`, `financiacion`, `garantias`, `otros_costes`;
  - negocio: `local_txt` (¿necesita local?), `tipo`, `ubicacion`, `personal`, `requisitos`, `formacion`, `apoyo`;
  - contrato: `exclusividad`, `renovacion`;
  - bloques propios: `formatos` (tipos de franquicia, con los datos de cada uno), `pasos` y `plazo` (cómo abrir, paso a paso) y `preguntas` (`p` y `r`, que se suman a las automáticas);
  - buscadores: `titulo_seo`, si el título automático no dice lo importante.
- `actualizado` se usa cuando cambia el texto de una ficha pero no se han podido revisar todas sus cifras: mueve la fecha del mapa del sitio y deja intacta la de la última revisión.
- El logotipo de cada marca está en `estaticos/logos/` y su origen (URL y fecha) en `datos/logos.json`. Sale de la web oficial de la marca o de su grupo y el dibujo no se retoca: como mucho se recorta el margen vacío que lo rodea. Sin entrada en `datos/logos.json`, la marca muestra el pictograma de su actividad ([sistema de diseño](docs/sistema-de-diseno.md#logotipos-de-las-marcas)).

Otros archivos: `datos/sectores.json` (sectores y subsectores), `datos/tipos.json` (tipos de negocio con página propia: qué actividades agrupa cada uno, su texto y sus preguntas), `datos/provincias.json` (un párrafo propio por provincia y sus municipios con la población), `datos/servicios.json` (planes para franquiciadores, con precio «A consultar») y `datos/faqs.json`.

## Configuración (`config.json`)

| Campo | Para qué sirve |
| --- | --- |
| `url`, `ruta_base` | Dirección pública de la web (enlaces, sitemap, RSS y datos para Google). |
| `titular` | Datos del titular para el aviso legal y la privacidad. Vacíos ahora: `build.py` avisa porque la LSSI y el RGPD los exigen. |
| `contacto` | Email y horario que aparecen en la web. |
| `asesoria` | Nombre, URL y UTM del servicio de asesoramiento: destino de los botones de asesoramiento y del bloque «¿Quieres saber más sobre esta franquicia?» del final de cada ficha. Si `url` queda vacía, los botones vuelven a la web oficial de cada marca y el bloque desaparece. |
| `formularios.endpoint` | Dirección del programa que recibe los formularios y los manda por correo ([docs/formularios.md](docs/formularios.md)). Vacía: el formulario abre el programa de correo del visitante con el mensaje preparado. |
| `formularios.proveedor` | Quién hace ese envío. Sale en la política de privacidad cuando hay `endpoint`. |
| `analitica.ga4_id` | Google Analytics 4. Solo se carga si la persona acepta las cookies analíticas (ver «Medición y asesoramiento»). Vacío: no se mide nada ni aparece el aviso de cookies. |
| `analitica.*_site_verification` | Verificación de Google Search Console y Bing Webmaster Tools. |
| `publicacion` | `hora` que lleva cada artículo si no dice otra, `mostrar_fuentes` (`nunca`, `rumores` o `siempre`: si se enlaza a quien publicó antes la noticia) y la clave de IndexNow. |

## Medición y asesoramiento

**Propiedad de Google Analytics 4:** «Compara Franquicias» (G-37FF7LCH87), en la cuenta «IA Franquicias». IA Franquicias tiene su propia propiedad: cada web se mide por separado y el paso de una a otra se sigue con las UTM.

**Consentimiento (Consent Mode v2, modo básico):** `app.js` declara todo denegado al cargar y no descarga `gtag.js` hasta que la persona acepta las cookies analíticas. Los eventos que ocurren antes de decidir esperan en memoria y solo se envían si acepta. Si rechaza, se descartan. Si retira el consentimiento después, se desactiva la medición, se borran las cookies `_ga` y `_ga_*` y se recarga la página para que `gtag.js` no siga cargado.

**Bloque del final de la ficha:** «¿Quieres saber más sobre esta franquicia?», con el botón «Quiero saber más». Lo genera `ficha_pagina` en `motor/paginas.py` para todas las fichas, también las nuevas, mientras `asesoria.url` tenga valor. Lleva a la página de asesoramiento para inversores de IA Franquicias.

**Enlaces de asesoramiento:** los construye `url_asesoria` en `motor/ui.py` (y `enlaceConMarcas` en `app.js` cuando dependen de las marcas elegidas en el comparador). Los de una marca llevan `utm_source=compara_franquicias`, `utm_medium=referral`, `utm_campaign=asesoramiento_inversores`, `utm_content=<slug de la ficha>`, `franquicia=<nombre>` y `ficha=<URL de la ficha>`. La landing de IA Franquicias lee esos datos y los adjunta a la solicitud. Nunca llevan datos personales. Los casos de varias marcas o de páginas sin marca están en [docs/integracion-ia-franquicias.md](docs/integracion-ia-franquicias.md).

**Eventos de GA4:** `view_franchise`, `click_advisory` y `franchise_interest` para las fichas y el asesoramiento, y los de uso de la web con el prefijo `cf_` (búsquedas, filtros, comparador…). Parámetros y valores en [docs/analitica.md](docs/analitica.md). Los enlaces de asesoramiento se marcan con `data-asesoria` (lo añade `enlace_asesoria`) y las acciones de interés de la ficha con `data-interes`. Para medir un botón nuevo, basta con añadirle uno de esos atributos.

**En GA4** están creadas las dimensiones personalizadas de evento «Franquicia slug», «Franquicia nombre», «Franquicia sector», «Accion de interes» y «Ubicacion del boton». `click_advisory` debe ser evento clave: GA4 solo deja marcarlo (estrella en Administrar > Eventos > Eventos recientes) cuando ya lo muestra en esa lista, hasta 24 horas después del primer evento recibido. Los datos de eventos se conservan 14 meses. Las «Interacciones con formularios» de la medición mejorada están desactivadas para no duplicar eventos.

## Documentación

- [PROJECT_PROGRESS.md](PROJECT_PROGRESS.md): estado del proyecto, decisiones y siguientes pasos.
- [docs/redaccion-automatica.md](docs/redaccion-automatica.md): cómo se escribe y se publica solo el diario.
- [docs/formularios.md](docs/formularios.md): formularios de la web y el programa que los manda por correo.
- [docs/integracion-ia-franquicias.md](docs/integracion-ia-franquicias.md): parámetros del enlace al asesoramiento.
- [docs/analitica.md](docs/analitica.md): eventos y privacidad.
- [docs/sistema-de-diseno.md](docs/sistema-de-diseno.md): tokens, componentes y accesibilidad.
- [docs/arquitectura-de-informacion.md](docs/arquitectura-de-informacion.md): menús, rutas, búsqueda y datos.
- [docs/investigacion-competencia.md](docs/investigacion-competencia.md): análisis de la competencia.

## Estructura de carpetas

```
build.py                 genera la web en public/
servidor.py              servidor local para verla
nueva_publicacion.py     crea el borrador de una publicación escrita a mano
reserva.py               publica un artículo de reserva si un día no sale la edición
avisar_buscadores.py     aviso a buscadores (IndexNow)
config.json              configuración general
datos/                   franquicias, sectores, provincias, planes y preguntas
contenido/actualidad/    publicaciones (una por archivo)
contenido/reserva/       artículos sin fecha para los días en que falle la edición
contenido/paginas/       guía, quiénes somos, política editorial y textos legales
estaticos/               estilos, JavaScript e imágenes
motor/                   plantillas y lógica del generador
integraciones/           programa de Google que manda los formularios por correo (no forma parte de la web)
docs/                    documentación
```
