# Sistema de diseño

Todo el estilo está en `estaticos/css/estilos.css`, sin librerías. El archivo se divide en 21 secciones numeradas, de los tokens a la impresión.

## Principios

- **Datos antes que adornos.** La cifra es lo que más destaca de cada tarjeta, ficha y comparativa. No hay imágenes de archivo ni ilustraciones genéricas.
- **Azul noche para la estructura, azul técnico para la acción, grises para leer.** El azul vivo se reserva a lo que se puede pulsar.
- **Lo que falta se ve.** Un dato que no tenemos aparece como «Sin datos» (clase `.no-pub`), nunca como un hueco ni como cero.
- **Nada de dar a entender lo que no se sabe.** El comparador marca qué valor sobresale («Más baja», «Mayor red»), no cuál es «mejor». Si alguna de las marcas tiene un dato que no se puede comparar (una cuota fija, un total mundial), no marca ninguna.
- **Movimiento mínimo.** Transiciones cortas de color y sombra. Con `prefers-reduced-motion` se desactivan.

## Tokens

Todos los colores salen de variables de `:root`. El tema oscuro solo cambia esas variables.

| Grupo | Tokens |
| --- | --- |
| Azul noche (estructura, portada, pie) | `--noche-950` #060f22 · `--noche-900` #08142b · `--noche-800` #0b1b33 · `--noche-700` #10284d · `--noche-600` #183766 |
| Azul técnico (acción) | `--azul-700` #1a44c2 · `--azul-600` #1d4ed8 · `--azul-500` #2457f5 · `--azul-200/100/50` para fondos suaves |
| Acentos | `--celeste` #38bdf8 (detalles sobre fondo oscuro) · `--ambar` #b45309 (avisos) · `--verde` #047857 (confirmaciones) |
| Superficies | `--fondo` #f5f7fb · `--superficie` #fff · `--superficie-2` · `--superficie-3` · `--borde` #e2e8f0 · `--borde-fuerte` |
| Texto | `--texto` #0f172a · `--texto-2` #475569 · `--texto-3` #5b6b82 · `--titulos` · `--enlace` |
| Acción | `--senal` (botón principal) · `--senal-hover` · `--senal-suave` · `--btn-marca` (botón oscuro) · `--foco` (anillo de foco) |
| Forma | `--radio-sm` 8px · `--radio` 12px · `--radio-lg` 18px · `--radio-xl` 24px · `--sombra-1/2/3` |
| Medidas | `--ancho` 1200px · `--ancho-texto` 760px · `--cabecera-h` 68px (60px en móvil) · `--lado` (margen lateral fluido) |

Contraste (WCAG AA pide 4,5:1 para texto normal), calculado el 23 de diciembre de 2026: `--texto-3` sobre `--fondo` 5,06:1 en claro y 7,47:1 en oscuro; sobre `--superficie-2` 4,92:1; texto blanco sobre `--senal` 5,59:1; `--enlace` sobre `--fondo` 6,25:1 (8,13:1 en oscuro). `--texto-3` es el gris más claro que se usa para texto.

## Tipografía

- **Inter** para texto, cifras y formularios. Las cifras usan `font-variant-numeric: tabular-nums` para que se alineen en tablas.
- **Manrope** para titulares y nombres de marca.
- Ahora se cargan de Google Fonts. Alojarlas en la propia web (más rápido y sin enviar la IP a Google) requiere descargar los archivos: pendiente de autorización.
- **Letra de respaldo:** mientras llegan, se ve la letra del sistema (Arial o Roboto) estirada con `size-adjust`, `ascent-override` y `descent-override` para que ocupe lo mismo, y la página no salta al cambiar. Son las fuentes «Inter Respaldo» y «Manrope Respaldo», al principio de `estilos.css`. Los valores se midieron con un texto en español: si se cambia de tipografía hay que volver a medirlos.
- Entre una cifra y su unidad va un espacio de no separación («54.000 €», «6 %»), con `unir_unidades()` en Python y `euros()`/`pct()` en JavaScript, para que no se partan al final de una línea.

## Temas

- `data-theme` en `<html>`: vacío (sigue al sistema), `light` o `dark`. El botón del pie lo cambia y lo guarda en `localStorage` (`fex-tema`).
- Selectores: `@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) }` y `:root[data-theme="dark"]`.

## Componentes

| Componente | Clases | Notas |
| --- | --- | --- |
| Botones | `.btn` + `.btn-senal`, `.btn-marca`, `.btn-linea`, `.btn-claro`, `.btn-sm`, `.btn-bloque` | `.btn-add` (Comparar/Añadida) usa `aria-pressed` |
| Chips | `.chip`, `.chip--hero`, `.chip-check`, `.activo-chip` | Los filtros activos se pueden quitar uno a uno |
| Cabecera | `.cabecera`, `.nav`, `.nav-panel--mega`, `.busqueda` | Menús desplegables con hover en escritorio y clic en móvil. El desenfoque va en `::before` para no recortar el menú móvil |
| Tarjeta de marca | `.tarjeta`, `.picto--marca`, `.tarjeta-datos`, `.tarjeta-insignias` | Emblema con el pictograma de la actividad, cifras en filas dato/valor |
| Filtros | `.filtros`, `.filtros-mas`, `.filtros--abiertos`, `.vacio` | En móvil los filtros se pliegan tras un botón con el número de filtros activos |
| Ficha | `.ficha-cab`, `.ficha-cifras`, `.ficha-nav-barra`, `.bloque`, `.caja-lead`, `.barra-movil` | Índice fijo bajo la cabecera y barra inferior en móvil |
| Bloques de la ficha | `.tabla-datos`, `.formatos`, `.pasos`, `.faq`, `.ficha-presencia` | «Tipos de franquicia» y «paso a paso» solo salen si la marca tiene esos datos |
| Marcas en pequeño | `.marcas-mini`, `.marca-mini`, `.marcas-mas` | Logotipo, actividad e inversión en una línea. En las provincias; a partir de 12, el resto va plegado |
| Precios por sector | `.precios` | Las más baratas de cada sector, de menor a mayor |
| Municipios | `.ranking--municipios` | Tabla en ordenador; en móvil, dos líneas por municipio |
| Datos de cabecera | `.pcab-datos` | Cajas en ordenador; por debajo de 560px, una fila por dato |
| Comparador | `.comparativa`, `.comp-cab`, `.mejor`, `.mejor-tag`, `.interruptor` | En móvil cada fila pasa a columnas por marca con su nombre encima de cada valor |
| Diario | `.diario-portada`, `.diario-principal`, `.diario-breves`, `.diario-columnas`, `.titular`, `.diario-rumores`, `.archivo` | Portada con un artículo grande y las breves al lado; debajo, tarjetas y columnas solo de texto. En móvil todo pasa a una columna |
| Etiquetas de una publicación | `.etq--rumor`, `.etq--analisis`, `.etq--si`, `.etq--no`, `.etq--ia` | El ámbar se reserva a lo que está sin confirmar. Lo confirmado no lleva etiqueta |
| Artículo | `.claves`, `.aviso-estado`, `.aviso-ia`, `.correccion`, `.diario-breves--ancho` | El aviso de inteligencia artificial va bajo la fecha y no se oculta en móvil |
| Asesoramiento | `.asesoria`, `.asesoria--compacta`, `.pcab--asesoria`, `.caja-asesoria` (final de la ficha), `.reparto`, `.ley` | El texto siempre nombra a la consultora que presta el servicio |
| Bandeja | `.bandeja` | Selección de marcas para comparar, fija abajo. Ajusta `--bandeja-h` |
| Avisos | `.toast`, `.modal`, `.cookies` | El aviso de cookies solo existe si hay analítica configurada. Se ve desde el primer pintado (clase `pide-cookies` en `<html>`), para que no retrase la medida de velocidad |

## Emblemas y pictogramas

Los sectores y las publicaciones llevan pictogramas propios. Las marcas llevan su logotipo oficial ([abajo](#logotipos-de-las-marcas)) y, si no lo tenemos, el pictograma de su actividad.

- **Origen:** `motor/pictos.py`, con 64 dibujos propios en una rejilla de 24 × 24 y trazo redondeado. No usan ninguna librería de iconos.
- **Qué pictograma lleva cada cosa:**
  - cada sector tiene el suyo (`SECTOR`);
  - cada marca, el de su actividad (`ACTIVIDAD`, por subsector) o, si no hay, el de su sector;
  - cada publicación, el de su categoría como marca de agua y, en la esquina, los logotipos de las marcas de las que trata (hasta dos) o, si no trata de ninguna, el pictograma de su sector.
- **Color:** cada sector tiene uno (`COLOR`), con contraste AA frente al blanco. Cada marca varía el de su sector según su slug, hasta 10° de tono y un 4 % de luz, para que las marcas de un mismo sector no sean idénticas. La variación también respeta el contraste.
- **Clases:** `.picto` (48 px), `.picto--mini` (22 px, menú y chips), `.picto--xs` (28 px, tablas), `.picto.sector-cod` (46 px) y `.sector-cod--grande` (68 px) para los sectores, y `.picto--xl` (92 px, 64 px en móvil) en la cabecera de la ficha. El color llega en `--em`.
- **En el comparador:** el JavaScript pinta los emblemas con `<use>` sobre `assets/img/pictos.svg`. `build.py` genera ese archivo y le añade un `?v=` con su huella.
- **Accesibilidad:** son decorativos (`aria-hidden`) y el nombre va siempre al lado.

## Logotipos de las marcas

Desde el 24 de diciembre de 2026, a petición del titular, cada marca muestra su logotipo o icono oficial antes de abrir la ficha (tarjetas), en la cabecera de la ficha, en la tabla de la portada y en el comparador. Las cubiertas de Actualidad llevan el de las marcas de las que trata cada noticia.

- **Origen:** la web oficial de la marca o la de su grupo, nunca un directorio. `datos/logos.json` guarda, por slug, el archivo, su tamaño, la URL de la que se tomó (`fuente`) y la fecha (`consultado`). La web no muestra la fuente.
- **Archivos:** `estaticos/logos/<slug>.<ext>` (PNG, JPEG, WebP o SVG), que se publican en `/assets/logos/` con `?v=` y su huella. Los SVG no llevan scripts, eventos ni referencias externas. A los SVG solo se les ajusta el tamaño declarado para que llenen la placa, y los PNG muy grandes se reducen sin deformarlos. Si un PNG trae mucho margen vacío y sale diminuto en la tarjeta, se recorta solo ese margen.
- **Placa:** `.marca-logo`, blanca en los dos temas, o del color de `fondo` si el logotipo es blanco. Ese color se mide en el icono de la marca o en la cabecera de su web; no se elige a ojo. Forma `--ancho`, `--alto` o `--cuadrado` según la proporción. Tamaños: `--xs` (30 px, tablas y comparador), `--tarjeta` (64 px), `--xl` (92 px, 64 px en móvil, cabecera de la ficha).
- **Logotipo y nombre:** en la tabla de la portada, en el comparador (tableta y móvil) y en la ficha en móvil si el logotipo es ancho, el logotipo va encima del nombre. Al lado, los logotipos anchos cortaban la tercera marca o estrechaban el texto. En el comparador en móvil, la cruz de quitar va por encima del logotipo, sin taparlo.
- **Sin saltos al cargar:** `pictos.logo` y `app.js` ponen en la imagen su proporción (`--r`) y su altura natural (`--nh`). La CSS calcula el tamaño antes de que llegue la imagen y nunca amplía un icono pequeño por encima de su tamaño real.
- **Carga:** diferida (`loading="lazy"`) salvo en la cabecera de la ficha, que se ve nada más abrir la página.
- **Accesibilidad:** el logotipo es decorativo (`alt=""` y `aria-hidden`), porque el nombre de la marca va siempre al lado.
- **Retirar uno:** borrar su entrada de `datos/logos.json` y su archivo. La marca vuelve a su pictograma.

## Accesibilidad

- Enlace «Saltar al contenido», foco visible (`--foco`) y todos los controles con nombre accesible.
- Encabezados sin saltos: los listados y el asistente tienen un `h2` solo para lectores de pantalla (`.sr`).
- Los contenedores con scroll propio llevan `position: relative` para que sus textos `.sr` no ensanchen la página.
- Menú móvil: `aria-expanded`, cierre con Escape y vuelta del foco al botón.
- Estados vacíos con texto y una salida («Quitar filtros», «Probar el asistente»).

## Puntos de corte

- 1080px: navegación de escritorio o menú móvil.
- 1000px: la ficha pasa a una columna y aparece la barra inferior.
- 980px: la portada pasa a una columna.
- 760px: los filtros se pliegan.
- 640px: comparador apilado y cabecera de 60px.
- 560px: los datos de cabecera de sectores, tipos y provincias pasan a filas.
- 520px: el buscador de la portada pasa a una columna.
