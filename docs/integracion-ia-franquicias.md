# Integración con IA Franquicias

Cuando alguien quiere que le ayuden a analizar una marca, la web le lleva al servicio de asesoramiento para inversores de IA Franquicias, en su propia web. Allí, IA Franquicias recoge y trata los datos con su formulario y su política de privacidad.

Es un camino distinto del formulario «Recibe más información sobre…» de cada ficha, que llega al correo de Compara Franquicias y no pasa por IA Franquicias ([formularios.md](formularios.md)).

Este documento fija qué información viaja en ese enlace. Son los parámetros que la landing de IA Franquicias lee y adjunta a cada solicitud desde el 21 de diciembre de 2026.

**Este proyecto no modifica el sitio ni el repositorio de IA Franquicias.** Lo que aparece en «Sugerencias para IA Franquicias» es una propuesta para su equipo.

## Destino

Se configura en `config.json`:

```json
"asesoria": {
  "nombre": "IA Franquicias",
  "url": "https://www.iafranquicias.com/invertir-en-una-franquicia/",
  "utm_source": "compara_franquicias",
  "utm_medium": "referral",
  "utm_campaign": "asesoramiento_inversores"
}
```

- Si `url` queda vacía, desaparecen los botones de asesoramiento y el bloque «¿Quieres saber más sobre esta franquicia?», y las tarjetas vuelven a enlazar la web oficial de cada marca.
- Si la URL lleva un ancla (`…/#formulario`), el ancla se conserva al final del enlace.

## Parámetros

Todos los enlaces salen de `url_asesoria()` en `motor/ui.py`. Los que dependen de las marcas elegidas en el navegador (comparador y página de asesoramiento) los completa `enlaceConMarcas()` en `estaticos/js/app.js` con las mismas reglas. Los parámetros vacíos no se envían.

| Parámetro | Valor | Ejemplo |
| --- | --- | --- |
| `utm_source` | De `config.json` | `compara_franquicias` |
| `utm_medium` | De `config.json` | `referral` |
| `utm_campaign` | De `config.json` | `asesoramiento_inversores` |
| `utm_content` | Slug de la marca. Si son varias (comparador), sus slugs separados por comas. Sin marca, el tipo de página y, en sectores, provincias y artículos de un sector, cuál | `tea-shop` · `tea-shop,5asec` · `sector-hosteleria` |
| `franquicia` | Nombre de la marca, o nombres separados por «, » | `Tea Shop` |
| `ficha` | Dirección absoluta de la ficha de la marca, solo si el enlace es de una sola marca | `https://www.comparafranquicias.es/franquicias/tiendas-especializadas/tea-shop/` |

Ejemplo real, desde la ficha de Tea Shop (igual al que se publicó el 21 de diciembre):

```
https://www.iafranquicias.com/invertir-en-una-franquicia/?utm_source=compara_franquicias&utm_medium=referral&utm_campaign=asesoramiento_inversores&utm_content=tea-shop&franquicia=Tea%20Shop&ficha=https%3A%2F%2Fwww.comparafranquicias.es%2Ffranquicias%2Ftiendas-especializadas%2Ftea-shop%2F
```

Valores de `utm_content` sin marca (comprobado en las 244 páginas generadas el 23 de diciembre de 2026, 6.045 enlaces, 5.923 de ellos con marca): `inicio`, `guia`, `asesoramiento`, `comparador` (sin marcas elegidas), `sector-<sector>`, `provincia-<provincia>`, `articulo` y `articulo-<sector>`.

## Lo que el enlace no lleva nunca

- Datos personales: nombre, email, teléfono, provincia de la persona ni nada que escriba.
- Capital disponible. La inversión de una marca no es el capital de quien la mira.
- Identificadores de sesión o de analítica.
- El botón pulsado. Lo mide el evento `click_advisory` de GA4 con `button_location` ([analitica.md](analitica.md)).

## Atributos de los botones

Cada enlace al asesoramiento lleva:

- `data-asesoria`: dónde está el botón (`button_location`). En la ficha: `cabecera`, `lateral`, `barra_movil` y `final`. En las tarjetas de marca de cualquier página: `tarjeta`. En el resto, el tipo de página: `inicio`, `sector`, `provincia`, `articulo`, `guia`, `comparador`, `asesoramiento_cabecera` y `asesoramiento_final`.
- `data-franquicia`, `data-franquicia-nombre` y `data-franquicia-sector`: la marca o marcas del enlace y su sector, si todas son del mismo.
- En la ficha, además, `data-interes="asesoramiento"` (evento `franchise_interest`).

Los añade `enlace_asesoria()` en Python, y `marcarEnlace()` en JavaScript cuando cambian las marcas elegidas.

Todos los enlaces se abren en otra pestaña con `rel="sponsored noopener"`: `sponsored` es la marca que pide Google para los enlaces comerciales y no cambia nada para quien los pulsa. No llevan `noreferrer`, pero por la política de referrer de los navegadores (`strict-origin-when-cross-origin`) solo llega el dominio, no la ruta: por eso la ficha viaja en `ficha`.

## Sugerencias para IA Franquicias

La landing ya lee las UTM, `franquicia` y `ficha`. Quedan como propuesta:

1. **Validar siempre.** Cualquiera puede escribir esos parámetros a mano. Aceptar `ficha` solo si empieza por `https://www.comparafranquicias.es/`, `utm_content` solo con minúsculas, números, guiones y comas, y `franquicia` de menos de 200 caracteres.
2. **Varias marcas.** Desde el comparador, `franquicia` puede traer hasta tres nombres separados por «, » y no trae `ficha`.
3. **Medir la conversión.** Al enviar el formulario, registrar un evento `generate_lead` con `utm_content` y `franquicia`, sin datos personales.
4. **Llevar el ancla.** Si prefieren que la persona aterrice en el formulario, basta con poner `#formulario` al final de `url` en `config.json`.

### Medición entre los dos dominios

Cada web tiene su propia propiedad de GA4. Compara Franquicias mide en «Compara Franquicias» (G-37FF7LCH87). El paso de una web a otra se sigue con las UTM: en la propiedad de IA Franquicias, la visita aparece como `compara_franquicias / referral`, campaña `asesoramiento_inversores`. No hace falta la medición entre dominios.

## Historial

- 21 de diciembre de 2026: enlaces de fichas y tarjetas con `utm_content` (slug), `franquicia` y `ficha`, y el bloque del final de la ficha.
- 26 de diciembre de 2026: cada ficha tiene su propio formulario de información y los botones de asesoramiento pasan a ser secundarios. No cambian su destino, sus parámetros ni sus `button_location`.
- 23 de diciembre de 2026: el rediseño lleva los mismos parámetros al comparador, a la página de asesoramiento y a las páginas sin una marca concreta. Su primer borrador usaba otros parámetros (`cf_*`). No se llegó a publicar y se descartó para no tener dos contratos.
