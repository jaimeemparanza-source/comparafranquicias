# Analítica

## Estado

- **Google Analytics 4**, propiedad «Compara Franquicias» (G-37FF7LCH87), en `analitica.ga4_id` de `config.json`.
- **Consent Mode v2, modo básico.** Al cargar, todo está denegado y `gtag.js` no se descarga. Aparece el aviso de cookies con «Aceptar» y «Rechazar». Sale con el primer pintado: un script de la cabecera pone la clase `pide-cookies` si no hay decisión guardada, y `app.js` toma el relevo al cargar.
  - Si la persona acepta, se carga GA4 y salen los eventos que esperaban en memoria (como mucho 30; los de uso de la web, 20).
  - Si rechaza, esos eventos se descartan y no se mide nada.
  - Si después retira el consentimiento desde «Configurar cookies», se desactiva la medición, se borran las cookies `_ga` y `_ga_*` y se recarga la página.
- La web solo guarda en el navegador la selección de marcas, el tema de color y la elección de cookies (`localStorage`). Nada de eso sale del navegador.

## Reglas

- Todos los eventos salen por `enviarGA()` de `estaticos/js/app.js`. Los de uso de la web pasan antes por `medir()`, que añade el prefijo `cf_` y `tipo_pagina`. Ningún otro código llama a `gtag`.
- Los parámetros vacíos no se envían.
- **Sin datos personales.** Lo que se escribe en un buscador pasa por `limpiarTermino()`: minúsculas, máximo 50 caracteres y `(omitido)` si parece un email, un teléfono o un DNI (una arroba o 7 cifras seguidas, aunque lleven espacios o puntos). Ese texto tampoco se escribe en la URL (`terminoEnUrl()`), porque la URL de cada página llega a GA4. Los formularios solo registran el tipo, el modo de envío y, en el de las fichas, la marca: nunca el contenido.
- **Sin duplicados.** Las búsquedas se miden cuando la persona deja de escribir 1,5 segundos. Los filtros y la ordenación solo se miden cuando los cambia una persona (`event.isTrusted`), no cuando la página los aplica al cargar desde la URL. Un doble clic en un botón de asesoramiento cuenta una vez.

## Eventos de fichas y asesoramiento

| Evento | Cuándo | Parámetros |
| --- | --- | --- |
| `view_franchise` | Visita a una ficha | `franchise_slug`, `franchise_name`, `franchise_sector` |
| `click_advisory` | Clic en cualquier enlace al asesoramiento de IA Franquicias, también con la rueda del ratón | Los de la marca (si el enlace es de una o varias) y `button_location` (valores en [integracion-ia-franquicias.md](integracion-ia-franquicias.md#atributos-de-los-botones)) |
| `franchise_interest` | Primera vez en la visita a una ficha que se usa cada acción de interés | Los de la ficha e `interest_action`: `asesoramiento`, `informacion` (al enviar el formulario de la ficha), `comparar` (solo al añadirla), `calculadora`, `email`, `telefono`; sin asesoramiento configurado, también `web_oficial` y `como_contactar` |

En GA4 están creadas las dimensiones personalizadas de evento «Franquicia slug», «Franquicia nombre», «Franquicia sector», «Accion de interes» y «Ubicacion del boton». `click_advisory` debe marcarse como evento clave cuando aparezca en Administrar > Eventos.

## Eventos de uso de la web

Todos llevan además `tipo_pagina` (ficha, listado, comparador…), si la página lo declara en `<body data-pagina>`.

| Evento | Cuándo | Parámetros |
| --- | --- | --- |
| `cf_buscar` | Búsqueda en la portada, el directorio o el buscador general | `origen` (portada, listado, buscador), `termino`, `resultados`; en portada `sector`, `inversion` |
| `cf_filtrar` | Cambio de un filtro del directorio | `filtro`, `valor` (o `(quitado)`), `resultados` |
| `cf_ordenar` | Cambio de orden del directorio | `filtro` (`orden`), `valor` (el orden elegido), `resultados` |
| `cf_seleccion_anadir` | Botón «Comparar» de una tarjeta o ficha | `franquicia`, `origen`, `total` |
| `cf_seleccion_quitar` | Quitar una marca de la selección | `franquicia`, `origen` |
| `cf_seleccion_vaciar` | Botón «Vaciar» de la bandeja | — |
| `cf_comparar` | El comparador muestra una comparativa | `franquicias` (slugs), `n` |
| `cf_comparador_anadir` | Añadir una marca desde el comparador | `franquicia`, `origen` |
| `cf_comparador_quitar` | Quitar una marca del comparador | `franquicia` |
| `cf_comparador_diferencias` | Interruptor «Solo diferencias» | `activo` (1 o 0) |
| `cf_copiar_enlace` | Botón «Copiar enlace» | `origen` |
| `cf_formulario` | Envío de un formulario (`informacion`, el de las fichas; `anunciante`, `registro`, `contacto`) | `tipo`, `modo` (`enviado` si el servicio ha confirmado que lo manda por correo; `correo` si se abrió el programa de correo del visitante) y, en `informacion`, `franquicia` |
| `cf_asistente_resultado` | El asistente muestra resultados (1,5 s después del último cambio) | `inversion`, `provincia`, `sector`, `perfil`, `prioridad` (opciones de las preguntas, nunca texto libre), `resultados` |
| `cf_calculadora_marca` | Se cargan en la calculadora los datos de una marca | `franquicia`, `sector` |

Para ver sus parámetros en los informes de GA4 hay que registrarlos como dimensiones personalizadas (por ejemplo `termino`, `filtro`, `valor` y `tipo_pagina`). Sin eso, los eventos se cuentan igual.

## Vistas de página y URL

El directorio, el buscador, el comparador, el asistente y la calculadora guardan su estado en la URL para poder compartirlo. Con la opción de GA4 «Cambios de página basados en eventos del historial del navegador» activada (Flujo de datos > Medición mejorada > Vistas de página), GA4 cuenta cada uno de esos cambios como una vista de página más. Para que cuenten menos:

- lo que se escribe en un buscador se apunta en la URL cuando la persona deja de escribir un segundo;
- la URL no se reescribe si no cambia.

En esta web todas las páginas son páginas completas, así que esa opción no aporta nada. Si las vistas de página salen infladas, se puede desactivar en GA4 sin tocar el código.

## Cómo comprobarlo

- En GA4, el informe «Tiempo real» o DebugView.
- En el navegador, con las cookies aceptadas, los eventos enviados quedan en `dataLayer`:

```js
Array.from(dataLayer).filter(a => a[0] === "event").map(a => [a[1], a[2]])
```

Antes de decidir sobre las cookies, en `dataLayer` solo está el consentimiento por defecto: los eventos esperan en memoria y no salen del navegador.
