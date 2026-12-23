# Analítica

## Estado actual

- **No se envía nada a ninguna plataforma.** `analitica.ga4_id` está vacío en `config.json`: no se carga Google Analytics y no aparece el aviso de cookies.
- Los eventos se escriben en `window.dataLayer`, que vive en el navegador de cada visitante y desaparece al cerrar la página. Sirven para probar la medición y quedan listos para GA4 o Google Tag Manager.
- La web solo guarda en el navegador la selección de marcas, el tema de color y la elección de cookies (`localStorage`). Nada de eso sale del navegador.

## Cómo se activa

1. Crear una propiedad de GA4 (requiere una cuenta de Google del titular, no hecho: pendiente de autorización).
2. Poner su ID en `config.json`: `"analitica": { "ga4_id": "G-XXXXXXX" }`.
3. Desde ese momento:
   - aparece el aviso de cookies con «Aceptar» y «Rechazar»;
   - GA4 solo se carga si la persona acepta;
   - se carga con `allow_google_signals: false` y `allow_ad_personalization_signals: false`;
   - si después rechaza desde «Configurar cookies», se desactiva y se borran las cookies `_ga*`.
4. En GA4, registrar como dimensiones personalizadas los parámetros de la tabla (`origen`, `cta`, `franquicia`, `sector`, `termino`…) y marcar `cf_cta_asesoria` como evento clave.

## Reglas

- Todos los eventos se envían con la función `medir()` de `estaticos/js/app.js`. Ningún otro código escribe en `dataLayer` ni llama a `gtag`.
- El nombre lleva el prefijo `cf_` para no confundirse con los eventos automáticos de GA4.
- Cada evento añade `tipo_pagina` (ficha, listado, comparador…) cuando la página lo declara en `<body data-pagina>`.
- Los parámetros vacíos no se envían.
- **Sin datos personales.** Los términos de búsqueda pasan por `limpiarTermino()`: se pasan a minúsculas, se cortan a 50 caracteres y, si contienen una arroba o 7 cifras seguidas (un email o un teléfono escritos en el buscador), se envían como `(omitido)`. Los formularios solo registran el tipo y el modo de envío, nunca el contenido.
- **Sin duplicados.** Las búsquedas se miden cuando la persona deja de escribir 1,5 segundos. Los filtros y la ordenación solo se miden cuando los cambia una persona (`event.isTrusted`), no cuando la página los aplica al cargar desde la URL.

## Eventos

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
| `cf_cta_asesoria` | Clic en un botón hacia IA Franquicias (también con la rueda del ratón) | `cta`, `origen`, `franquicia`, `sector`, `destino` |
| `cf_clic_fuente` | Clic en la fuente oficial de un dato | `franquicia`, `dominio` |
| `cf_ver_ficha` | Se abre la ficha de una marca | `franquicia`, `sector` |
| `cf_copiar_enlace` | Botón «Copiar enlace» | `origen` |
| `cf_formulario` | Envío de un formulario (anunciante, registro, contacto) | `tipo`, `modo` |
| `cf_asistente_resultado` | El asistente muestra resultados (1,5 s después del último cambio) | `inversion`, `provincia`, `sector`, `perfil`, `prioridad` (opciones de las preguntas, nunca texto libre), `resultados` |
| `cf_calculadora_marca` | Se cargan en la calculadora los datos de una marca | `franquicia`, `sector` |

## Cómo comprobarlo

En cualquier página, en la consola del navegador:

```js
dataLayer.filter(e => e.event && e.event.startsWith("cf_"))
```

## Pendiente

- Elegir entre GA4 directo (ya preparado) o Google Tag Manager. Con GTM, el contenedor leería estos mismos eventos de `dataLayer` y habría que quitar la carga directa de `gtag.js` para no medir dos veces.
- Si se quiere medir antes del consentimiento con el modo de consentimiento avanzado de Google, hace falta una herramienta de consentimiento (CMP) y revisar el aviso. Ahora no se mide nada sin consentimiento.
