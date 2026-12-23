# Compara Franquicias

Directorio y comparador de franquicias en España: https://www.comparafranquicias.es

- **Directorio** de 91 marcas con los datos que publica cada una en su web oficial (inversión, canon, royalty, local, contrato, red), la fuente enlazada y la fecha de consulta. Lo que una marca no publica aparece como «No publicado».
- **Búsqueda, filtros y orden** con el estado guardado en la URL.
- **Comparador** de hasta tres marcas.
- **Sectores, provincias, rangos de inversión y listas** con el criterio de cada una a la vista.
- **Actualidad:** una publicación nueva cada día.
- **Herramientas:** asistente, calculadora de rentabilidad con valores de ejemplo marcados, guía del franquiciado y preguntas frecuentes.
- **Asesoramiento:** los botones de asesoramiento llevan al servicio para inversores de IA Franquicias, con el contexto de la visita en la URL ([contrato](docs/integracion-ia-franquicias.md)).

Es una web estática: se genera con Python, sin dependencias, y se publica en GitHub Pages.

## Ver la web en tu ordenador

Necesitas Python 3.10 o superior.

```
python build.py
python servidor.py
```

Abre http://localhost:8765. Cada vez que cambies algo, vuelve a ejecutar `python build.py`. Con `python build.py --fecha 2026-12-31` ves la web tal como saldrá ese día.

Pillow (`pip install pillow`) es opcional en local: sin él no se generan las imágenes para redes sociales. La tarea automática ya lo instala.

## Publicación diaria

Cada publicación es un archivo en `contenido/actualidad/` con su fecha:

- Las de hoy o antes aparecen en la web. Las de fechas futuras quedan programadas y salen solas ese día.
- La tarea `.github/workflows/publicar-cada-dia.yml` regenera la web cada mañana (06:05 UTC: 07:05 en Madrid en invierno) y con cada cambio en `main`.
- `build.py` avisa si quedan menos de 7 días de publicaciones programadas.

Para crear la siguiente:

```
python nueva_publicacion.py "Título de la publicación" --categoria noticias
```

Categorías: `noticias`, `guias`, `reportajes`, `rankings`, `entrevistas` e `historias`. Con `--sector hosteleria` (o cualquier identificador de `datos/sectores.json`) se relaciona con las marcas de ese sector.

Formato:

```
---
titulo: Título de la publicación
fecha: 2026-12-08
categoria: noticias
sector: hosteleria
resumen: Una o dos frases. Se usan en Google y en las tarjetas.
destacado: Texto corto que aparece grande en la cabecera
---

Texto en Markdown: ## para titulares, - para listas, **negrita**, [enlaces](/franquicias/), tablas con |.
```

Dentro del texto se pueden insertar listas calculadas con los datos del directorio:

```
{{franquicias max=60000 orden=inversion}}
{{franquicias sector=lavanderias orden=establecimientos}}
{{franquicias filtro=sin-canon}}
```

## Datos de las marcas

`datos/franquicias.json` tiene una entrada por marca. Reglas:

- Cada dato sale de la web oficial de la marca, con la URL en `fuentes` y la fecha en `consultado`. Se escribe con palabras propias.
- Si la marca no publica un dato, se deja en `null`. Nunca se estima ni se completa con otras fuentes.
- `alta` es la fecha en que la marca entró en el directorio.

Otros archivos: `datos/sectores.json` (sectores y subsectores), `datos/provincias.json`, `datos/servicios.json` (planes para franquiciadores, con precio «A consultar») y `datos/faqs.json`.

## Configuración (`config.json`)

| Campo | Para qué sirve |
| --- | --- |
| `url`, `ruta_base` | Dirección pública de la web. |
| `titular` | Datos del titular para el aviso legal y la privacidad. Vacíos ahora: `build.py` avisa porque la LSSI y el RGPD los exigen. |
| `contacto` | Email y horario que aparecen en la web. |
| `asesoria` | Nombre y URL del servicio de asesoramiento. Vacía la URL y los botones vuelven a la web oficial de cada marca. |
| `formularios.endpoint` | Dirección a la que enviar los formularios (JSON por POST). Vacía: el formulario abre el programa de correo con el mensaje preparado. |
| `analitica.ga4_id` | Google Analytics 4. Vacío: no se mide nada ni aparece el aviso de cookies ([analítica](docs/analitica.md)). |
| `analitica.*_site_verification` | Verificación de Google Search Console y Bing Webmaster Tools. |
| `publicacion` | Hora de publicación, aviso de cola e IndexNow. |

## Documentación

- [PROJECT_PROGRESS.md](PROJECT_PROGRESS.md): estado del proyecto, decisiones y siguientes pasos.
- [docs/integracion-ia-franquicias.md](docs/integracion-ia-franquicias.md): parámetros del enlace al asesoramiento.
- [docs/analitica.md](docs/analitica.md): eventos y privacidad.
- [docs/sistema-de-diseno.md](docs/sistema-de-diseno.md): tokens, componentes y accesibilidad.
- [docs/arquitectura-de-informacion.md](docs/arquitectura-de-informacion.md): menús, rutas, búsqueda y datos.
- [docs/investigacion-competencia.md](docs/investigacion-competencia.md): análisis de la competencia.

## Estructura de carpetas

```
build.py                 genera la web en public/
servidor.py              servidor local para verla
nueva_publicacion.py     crea la siguiente publicación
avisar_buscadores.py     aviso a buscadores (IndexNow)
config.json              configuración general
datos/                   franquicias, sectores, provincias, planes y preguntas
contenido/actualidad/    publicaciones (una por archivo y día)
contenido/paginas/       guía, quiénes somos y textos legales
estaticos/               estilos, JavaScript e imágenes
motor/                   plantillas y lógica del generador
docs/                    documentación
```
