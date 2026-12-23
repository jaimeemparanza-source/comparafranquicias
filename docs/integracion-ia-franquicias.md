# Integración con IA Franquicias (contrato de enlace v1)

Compara Franquicias no recoge solicitudes de inversores. Cuando alguien quiere que le ayuden a analizar una marca, la web le lleva al servicio de asesoramiento para inversores de IA Franquicias, en su propia web. Allí, IA Franquicias recoge y trata los datos con su formulario y su política de privacidad.

Este documento fija qué información viaja en ese enlace, para que IA Franquicias pueda saber de qué marca, página y botón llega cada persona sin que haya un segundo formulario ni un sistema de captación duplicado.

**Este proyecto no modifica el sitio ni el repositorio de IA Franquicias.** Lo que se propone en «Qué puede hacer IA Franquicias con estos datos» es una sugerencia para su equipo.

## Destino

Se configura en `config.json`:

```json
"asesoria": {
  "nombre": "IA Franquicias",
  "url": "https://www.iafranquicias.com/invertir-en-una-franquicia/"
}
```

- Si `url` queda vacía, los botones de asesoramiento desaparecen y las tarjetas vuelven a enlazar la web oficial de cada marca.
- Si la URL lleva un ancla (`…/#formulario`), el ancla se conserva al final del enlace.
- Campos opcionales: `utm_source`, `utm_medium`, `utm_campaign` y `utm_id`. Si faltan, se usan los valores por defecto de la tabla.

## Parámetros

Todos los enlaces se generan con la misma función: `url_asesoria()` en `motor/ui.py`. Los que cambian en el navegador (comparador, selección de marcas) los genera `enlaceConMarcas()` en `estaticos/js/app.js`, con las mismas reglas. Los parámetros vacíos no se envían.

| Parámetro | Valor | Ejemplo |
| --- | --- | --- |
| `utm_source` | Siempre `comparafranquicias` | `comparafranquicias` |
| `utm_medium` | Siempre `referral` | `referral` |
| `utm_campaign` | Siempre `asesoramiento_inversores` | `asesoramiento_inversores` |
| `utm_id` | Identificador de campaña de `config.json` (vacío por ahora) | — |
| `utm_content` | `{cf_origen}-{cf_cta}` | `ficha-analizar` |
| `utm_term` | Slugs de las marcas, separados por comas | `tea-shop` |
| `cf_v` | Versión del contrato | `1` |
| `cf_origen` | Tipo de página del botón | `ficha` |
| `cf_cta` | Botón pulsado | `analizar` |
| `cf_franquicia` | Hasta 3 slugs, separados por comas | `tea-shop,5asec` |
| `cf_marca` | Nombres de esas marcas, separados por «, » | `Tea Shop, 5àsec` |
| `cf_sector` | Sector, solo si todas las marcas son del mismo | `tiendas-especializadas` |
| `cf_provincia` | Provincia, en las páginas de provincia | `madrid` |
| `cf_url` | Dirección absoluta de la página de origen | `https://www.comparafranquicias.es/franquicias/tiendas-especializadas/tea-shop/` |

Valores en uso (comprobado en las 244 páginas generadas el 23 de diciembre de 2026, 5.954 enlaces):

- `cf_origen`: `tarjeta` (tarjetas de marca en listados), `ficha`, `provincia`, `sector`, `articulo`, `asesoramiento`, `comparador`, `inicio`, `guia`.
- `cf_cta`: `asesoramiento` (botón de las tarjetas), `analizar` (cabecera de la ficha), `recibir_asesoramiento` (barra inferior de la ficha en móvil), `solicitar_asesoramiento` (bloques de asesoramiento), `comparar` (comparador).

Si se añade un botón nuevo, debe usar `enlace_asesoria()` en Python o `enlaceConMarcas()` en JavaScript, con un `cta` nuevo y descriptivo.

Ejemplo real, desde la ficha de Tea Shop:

```
https://www.iafranquicias.com/invertir-en-una-franquicia/?utm_source=comparafranquicias&utm_medium=referral&utm_campaign=asesoramiento_inversores&utm_content=ficha-analizar&utm_term=tea-shop&cf_v=1&cf_origen=ficha&cf_cta=analizar&cf_franquicia=tea-shop&cf_marca=Tea%20Shop&cf_sector=tiendas-especializadas&cf_url=https%3A%2F%2Fwww.comparafranquicias.es%2Ffranquicias%2Ftiendas-especializadas%2Ftea-shop%2F
```

## Lo que el enlace no lleva nunca

- Datos personales: nombre, email, teléfono, provincia de la persona ni nada que escriba.
- Capital disponible. La inversión de una marca no es el capital de quien la mira, así que no se usa para rellenar el campo «Capital» del formulario de IA Franquicias.
- Identificadores de sesión o de analítica.

`cf_provincia` es la provincia de la página que se estaba viendo (por ejemplo, «Franquicias en Madrid»), no la de la persona.

## Atributos de los botones

Cada botón lleva `data-cta`, `data-origen`, `data-franquicia` y `data-sector`. La analítica de Compara Franquicias los usa para medir el clic (evento `cf_cta_asesoria`; ver [analitica.md](analitica.md)).

Todos los enlaces se abren en otra pestaña con `rel="noopener"`. No llevan `noreferrer`, así que IA Franquicias recibe el origen de la visita. Por la política de referrer de los navegadores (`strict-origin-when-cross-origin`) solo llega el dominio, no la ruta: por eso la página de origen viaja en `cf_url`.

## Qué puede hacer IA Franquicias con estos datos

Son sugerencias para su equipo, sin cambios hechos desde aquí:

1. **Guardar el contexto al llegar.** Leer los `cf_*` y `utm_*` de la URL y guardarlos en `sessionStorage`, para que sigan disponibles si la persona navega antes de rellenar el formulario.
2. **Campos ocultos en el formulario.** Enviar con la solicitud `cf_origen`, `cf_cta`, `cf_franquicia`, `cf_marca`, `cf_sector`, `cf_url` y `cf_v`. Así cada solicitud llega con las marcas que la persona estaba comparando.
3. **Texto visible y editable.** Si hay marcas, proponer en «Comentario» algo como «Me interesa analizar: Tea Shop, 5àsec». La persona puede borrarlo. No rellenar a escondidas campos visibles.
4. **Validar siempre.** Aceptar solo slugs con letras minúsculas, números y guiones, un máximo de 3 marcas, textos de menos de 200 caracteres y `cf_url` del dominio `www.comparafranquicias.es`. Ignorar lo demás. Cualquiera puede escribir esos parámetros a mano.
5. **Medir la conversión.** Al enviar el formulario, registrar un evento `generate_lead` con `cf_origen`, `cf_cta`, `cf_franquicia` y `cf_sector`, sin datos personales.
6. **Llevar el ancla.** Si prefieren que la persona aterrice en el formulario, basta con poner `#formulario` al final de `url` en `config.json`.

### Medición entre los dos dominios

Con los parámetros UTM, cualquier analítica de IA Franquicias atribuye la visita a «comparafranquicias / referral» sin más configuración. Para seguir a la misma persona entre los dos dominios en una sola propiedad de GA4, ambas webs tendrían que usar esa propiedad y activar la medición entre dominios. Eso no está hecho, porque Compara Franquicias todavía no tiene analítica (ver [analitica.md](analitica.md)).

## Versiones

- `cf_v=1` (diciembre de 2026): primera versión.
- Si cambia el significado de un parámetro, sube `CONTRATO_VERSION` en `motor/ui.py` y `cf_v` en `app.js`, y actualiza este documento.
