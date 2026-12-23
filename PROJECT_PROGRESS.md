# Estado del proyecto: rediseño de Compara Franquicias

Última actualización: 23 de diciembre de 2026.

## Objetivo

Convertir Compara Franquicias en una plataforma propia para elegir franquicia. Tiene cuatro funciones:

- directorio con los datos oficiales de cada marca;
- comparador;
- medio con una publicación diaria;
- puerta al asesoramiento para inversores de IA Franquicias.

Todo con datos verificables y sin inventar nada, con un diseño propio (azul noche, azul técnico, grises) y sin copiar a otros directorios.

## Estado

- **Rama:** `rediseno-plataforma`. Nada de esto está publicado: la web en producción sigue siendo la de `main`.
- **Punto de recuperación:** la etiqueta `antes-del-rediseno` apunta al último commit de `main` antes del rediseño (`1be88f2`). Para volver atrás: `git checkout main`, o `git reset --hard antes-del-rediseno` en una rama.
- **Construcción:** 244 páginas en unos 2 segundos, sin dependencias. Pillow solo hace falta para las imágenes sociales, y la tarea automática ya lo instala.

## Auditorías hechas

| Auditoría | Resultado |
| --- | --- |
| Competencia (Tormo, Mundo Franquicia) | [docs/investigacion-competencia.md](docs/investigacion-competencia.md). Ninguna ofrece comparador, búsqueda por texto ni la inversión en las tarjetas |
| Datos | 91 marcas: 47 publican inversión; 23 sectores con marcas y 12 sin marcas (`noindex`) |
| Enlaces internos | 244 páginas, 0 enlaces rotos, 0 restos de plantilla |
| SEO técnico | Títulos y descripciones únicos, canónicas, JSON-LD válido, preguntas de FAQPage iguales a las visibles, encabezados sin saltos. Quedan 14 títulos de más de 70 caracteres: 13 títulos de artículos y la ficha de Viajes Eroski, que se dejan así |
| Accesibilidad automática | Sin campos sin etiqueta, sin imágenes sin `alt` y sin ids duplicados. Contraste AA calculado para los pares principales |
| Analítica | No había medición. Se diseñó una capa de eventos sin datos personales ([docs/analitica.md](docs/analitica.md)) |
| Honestidad del contenido | Se quitaron promesas que la web no cumple: captación de candidatos, newsletter, llamadas y reuniones agendadas |

## Decisiones

1. **No se publica nada sin autorización.** Todo el trabajo está en una rama.
2. **Las URL no cambian.** GitHub Pages no admite redirecciones 301.
3. **Un solo camino de captación:** el asesoramiento de IA Franquicias, en su web. Compara Franquicias no tiene formulario de inversores. El enlace lleva el contexto de la visita sin datos personales ([contrato v1](docs/integracion-ia-franquicias.md)).
4. **La web no dice que Compara Franquicias e IA Franquicias tengan el mismo dueño.** Dice quién presta cada servicio.
5. **No se llama independiente al asesoramiento.**
6. **El comparador describe y no recomienda.** «Más baja», «Mayor red» o «Más datos» en vez de «Mejor».
7. **La búsqueda distingue sector y actividad.** «Restaurante» encuentra toda la hostelería; «pizza», solo pizzerías e italianos.
8. **Sin analítica hasta tener ID y consentimiento.** GA4 solo se carga si se configura y la persona acepta.
9. **Cifra y unidad nunca se separan** («54.000 €»).

## Cambios por archivo

| Archivo | Cambio |
| --- | --- |
| `estaticos/css/estilos.css` | Reescrito: tokens, tema claro y oscuro, 21 secciones, móvil primero |
| `estaticos/js/app.js` | Reescrito: navegación, filtros con URL, búsqueda con sinónimos, selección, comparador, asistente, calculadora y analítica `cf_*` |
| `motor/paginas.py` | Nueva portada, sectores, asesoramiento, comparador y listados. Encabezados, títulos y textos para anunciantes |
| `motor/ui.py` | Enlace al asesoramiento con contrato v1, tarjetas, cabecera, pie, `recortar()` y títulos SEO |
| `motor/sitio.py` | Sinónimos por sector y por actividad, fecha de alta, textos cortos con espacio de no separación |
| `motor/seo.py`, `motor/imagenes.py` | Datos estructurados de colección y servicio, colores del manifiesto y de las imágenes |
| `motor/base.py` | `euros()` y `porcentaje()` con espacio de no separación; `unir_unidades()` |
| `datos/franquicias.json` | Campo `alta` |
| `datos/servicios.json` | Planes para franquiciadores sin promesas que la web no cumple |
| `datos/faqs.json` | «Te escribiremos» en lugar de «te llamaremos» |
| `contenido/paginas/politica-de-privacidad.md` | Sin newsletter ni formularios que ya no existen; explica la derivación a IA Franquicias y lo que se guarda en el navegador |
| `contenido/paginas/quienes-somos.md` | Resumen sin la palabra «independiente» |
| `estaticos/img/*` | Favicon e iconos con la nueva paleta. `og-por-defecto.png` sale del repositorio y la genera la tarea automática |
| `README.md`, `docs/*`, `PROJECT_PROGRESS.md` | Documentación nueva o actualizada |

## Funcionalidades

### Implementado y probado

Probado en el navegador a 1280×860 (tema claro y oscuro) y a 375×812, sin errores de JavaScript.

- **Portada:** buscador en dos filas, comparativa con datos reales, cifras del directorio, carruseles y rangos de inversión. Sin scroll horizontal.
- **Directorio:**
  - búsqueda, filtros, 6 órdenes, chips de filtros activos, «Quitar filtros» y estado vacío;
  - el estado se guarda en la URL y se recupera al abrirla;
  - comprobado: `?q=pizza&sector=hosteleria&orden=inversion-asc` da 9 marcas ordenadas, y sector más rango sin resultados muestra el estado vacío.
- **Ficha:** cifras clave, índice fijo, barra inferior en móvil, botón Comparar con estado, fuente oficial y botones de asesoramiento con el contrato completo.
- **Comparador:**
  - `?f=` y `dif=1`, añadir y quitar marcas;
  - etiquetas neutras y nota de datos;
  - vista apilada en móvil;
  - enlace de asesoramiento con las marcas comparadas.
- **Asesoramiento:** explica quién presta el servicio. El enlace incluye la selección de marcas y lo dice debajo del botón.
- **Menú móvil:** a pantalla completa, con cierre por Escape y foco devuelto. Corregido: antes salía recortado.
- **Analítica:** eventos comprobados en `dataLayer` (`cf_buscar`, `cf_comparar`, `cf_comparador_diferencias`, `cf_comparador_quitar`).
- **Contrato con IA Franquicias:** 5.954 enlaces con los parámetros obligatorios, todos en otra pestaña.

### Implementado, sin prueba completa

- Asistente y calculadora: cargan y calculan sin errores. No se probaron todas las combinaciones.
- Aviso de cookies y carga de GA4: no se puede probar sin un ID de GA4.
- Formularios de anunciante, registro y contacto: abren el correo con el mensaje preparado. No se probó el envío.
- Estilos de impresión y movimiento reducido.

### Parcialmente implementado

- **Rendimiento:**
  - sin librerías, pero CSS (98 KB) y JS (75 KB) sin minificar;
  - el directorio pesa 324 KB de HTML sin comprimir (GitHub Pages lo sirve comprimido);
  - no se ha medido con Lighthouse.
- **Accesibilidad:** revisión automática y de teclado. Falta una prueba con lector de pantalla.

## Pendiente

1. **Calculadora:** con una marca cargada, las ventas de ejemplo pueden mostrar «No se recupera» en rojo junto al nombre de la marca. Propuesta: no mostrar resultados hasta que la persona escriba sus ventas, o rotular el bloque como «Escenario de ejemplo».
2. **Enlaces a IA Franquicias:** si hay acuerdo comercial, Google pide marcarlos con `rel="sponsored"`. Decisión del titular.
3. **Coincidencias con franquiciashoy.es:** tramos de inversión, nombres de sector y listas, heredados de la estructura que se tomó como referencia al crear el portal (ver [docs/investigacion-competencia.md](docs/investigacion-competencia.md)). Decisión del titular. Los tramos se pueden cambiar sin perder posicionamiento; las URL no.
4. **Títulos largos:** acortar los títulos de los 13 artículos de más de 70 caracteres si se quiere que Google no los corte.
5. **Minificar CSS y JS** en `build.py`.
6. **Prueba con lector de pantalla** (NVDA o VoiceOver).

## Bloqueado por autorización

| Tarea | Qué hace falta |
| --- | --- |
| Publicar el rediseño (fusionar `rediseno-plataforma` en `main` y subirlo) | Tu autorización. La subida a `main` publica la web |
| Alojar Inter y Manrope en la propia web | Autorización para descargar las fuentes |
| Logotipos de las marcas | Descarga y permiso de uso de cada marca |
| GA4 o Google Tag Manager, y herramienta de consentimiento | Crear cuentas a nombre del titular |
| Newsletter | Contratar un servicio |
| Formulario de IA Franquicias con los parámetros `cf_*` | Cambios en su web, que este proyecto no toca |
| Instalar Pillow en local | Autorización para descargar |
| Datos del titular (nombre, NIF, domicilio) en el aviso legal | Decisión del titular. La LSSI y el RGPD los exigen |
| Explicar en la web que IA Franquicias también trabaja para franquiciadores | Decisión del titular |

## Siguiente paso exacto

Revisar la rama en local:

```
git checkout rediseno-plataforma
python build.py
python servidor.py
```

Abrir http://localhost:8765. Si el resultado es correcto, autorizar la fusión con `main` y la subida, que publica la web en https://www.comparafranquicias.es.
