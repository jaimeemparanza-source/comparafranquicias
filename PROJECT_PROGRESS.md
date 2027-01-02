# Estado del proyecto: rediseño de Compara Franquicias

Última actualización: 2 de enero de 2027.

## Objetivo

Convertir Compara Franquicias en una plataforma propia para elegir franquicia. Tiene cuatro funciones:

- directorio con fichas homogéneas de cada marca;
- comparador;
- diario de la franquicia, con una edición cada mañana;
- puerta al asesoramiento para inversores de IA Franquicias.

Todo con datos verificables y sin inventar nada, con un diseño propio (azul noche, azul técnico, grises) y sin copiar a otros directorios.

## Estado

- **Publicado el 23 de diciembre de 2026**, con autorización del titular: la rama `rediseno-plataforma` se fusionó en `main` y se subió.
- **Fusión con `main`:** antes de publicar, `main` tenía dos commits del 21 de diciembre: GA4 con Consent Mode v2 y el bloque «¿Quieres saber más sobre esta franquicia?» al final de cada ficha. Se conservaron enteros. El rediseño adoptó sus parámetros de enlace, que la landing de IA Franquicias ya lee, y sus eventos de GA4. Los suyos propios (`cf_*` en la URL) se descartaron para no tener dos contratos.
- **Punto de recuperación:** la web anterior a la publicación es el commit `1710779` de `main`, que ya tenía GA4 y el bloque final. Para volver a ella sin perder historial, hay que ejecutar `git revert -m 2 0601542` en `main` y subirlo. La etiqueta local `antes-del-rediseno` (`1be88f2`) es anterior incluso a esos dos commits.
- **100 marcas nuevas, publicadas el 24 de diciembre de 2026** con autorización del titular (commit `d62125a`), investigadas con el mismo método que las 91 anteriores y repartidas por todos los sectores.
- **Otras 100 marcas nuevas, publicadas el 24 de diciembre de 2026** con autorización del titular (commit `757d9e6`): el directorio pasa de 191 a 291 marcas, con el mismo método de investigación.
- **Tercer lote de 100 marcas, publicado el 25 de diciembre de 2026** con autorización del titular (commit `a6f9340`): el directorio pasa de 291 a 391 marcas y las 100 entran con su logotipo oficial. 58 tienen algún dato económico (37, la inversión) y 42 no tienen ninguno: salen con «Sin datos» y un aviso que recomienda pedirlo a la marca. Con ellas se publicaron otros cambios: el comparador y los rankings ya no ordenan por porcentaje a una marca que además cobra una cuota fija (Cuidabi), la calculadora carga las dos cuotas, los títulos dicen «inversión de unos 190.000 €» y el buscador entiende «guardería», «proteínas», «asistenta» o «bicicleta eléctrica». La versión anterior es el commit `b7c3519`.
- **Cuarto lote, de 300 marcas, publicado el 25 de diciembre de 2026** con autorización del titular (commit `f72e78a`): el directorio pasa de 391 a 691 marcas y las 300 entran con su logotipo oficial. 93 tienen algún dato económico (60, la inversión) y 207 no tienen ninguno: salen con «Sin datos» y un aviso que recomienda pedirlo a la marca. Diez redes no muestran actividad reciente y su aviso pide confirmar que siguen abriendo. Con ellas se publicaron otros cambios: el navegador solo maqueta las tarjetas que están a la vista, 19 subsectores nuevos con sus sinónimos en el buscador, 19 fichas antiguas dejan de decir de dónde salía un dato, Asasur indica que también se llama Asacook y el botón de ejemplo del comparador ya no se sale de la pantalla en móvil. La versión anterior es el commit `c0eb158`.
- **Quinto lote, de 600 marcas, publicado el 26 de diciembre de 2026** con autorización del titular (commit `f5f892e`): el directorio pasa de 691 a 1.291 marcas y las 600 entran con su logotipo oficial. 143 tienen algún dato económico (102, la inversión) y 457 no tienen ninguno: salen con «Sin datos» y un aviso que recomienda pedirlo a la marca. Con ellas se publicaron otros cambios:
  - los listados largos llevan 24 marcas en la página y piden el resto a demanda, con un índice alfabético que enlaza todas ([cómo funciona](docs/arquitectura-de-informacion.md#listados));
  - 13 subsectores nuevos con sus sinónimos en el buscador (carnicerías, ortopedias, escalada, centros de negocios, aparcamientos…);
  - los totales se escriben siempre con punto de millar («1.291»);
  - los rankings y las medias por sector ya no cuentan las redes de las que solo conocemos el total con otros países, y la página de rankings ya no se sale de la pantalla en móvil;
  - las tablas de los artículos que listaban sectores enteros se quedan en 20 marcas con un enlace al resto, y el artículo de franquicias sin local deja de decir que solo hay una;
  - el asistente vuelve a funcionar con la prioridad «Empezar sin local», que fallaba si una marca no tenía superficie anotada;
  - el comparador no destaca ningún valor si el de otra marca no se puede comparar (una cuota fija, un total mundial);
  - la portada, el directorio y las descripciones de sectores y provincias ya no prometen la inversión, el canon y el royalty de todas las marcas, sino los que conocemos;
  - la ficha de Ecofincas deja de mencionar un dossier.

  La versión anterior es el commit `de5a095`. Cinco marcas ya escritas se quedaron fuera por falta de logotipo oficial, de web accesible o de información reciente.
- **Enlaces entre fichas, publicados el 26 de diciembre de 2026** con autorización del titular (commit `4f37409`), para que los buscadores lleguen a todas las fichas. La versión anterior es el commit `c94e3c5`.
  - Hasta ahora, las tres «Franquicias relacionadas» de cada ficha eran siempre las primeras de su sector: 1.152 de las 1.291 fichas no recibían ningún enlace desde otra ficha.
  - Ahora son dos de su misma actividad y otra de su sector con inversión conocida, si la hay, repartidas en rueda. Todas las fichas reciben enlaces desde otras fichas, y al menos 3 páginas de la web enlazan cada una.
  - Comprobado: 1.447 páginas sin enlaces rotos y las 1.291 fichas en pantalla, con tres marcas distintas, sus logotipos y sin desbordes. Respecto a lo publicado solo cambian ese bloque y una frase del asistente.
  - El asistente ya no repite la idea en «Puede empezar sin local (no necesita local)».
- **Google Search Console, 26 de diciembre de 2026:** sitemap reenviado y rastreo pedido de las 11 páginas que enlazan más fichas nuevas, hasta agotar el límite diario de Google. Queda pedir Panaderías y Automóvil.
- **Formulario en cada ficha, publicado el 26 de diciembre de 2026** con autorización del titular (commit `5ef94ee`), a petición suya. La versión anterior es el commit `e50f967`. Quien quiere saber más de una marca deja su nombre, su teléfono y su email, y le contacta el portal. Está junto al nombre de la marca en ordenador y después de las cifras en móvil, por encima del asesoramiento, que no cambia de destino y pasa a botón secundario. Los datos llegan al correo del portal con un programa propio que se ejecuta en la cuenta de Google del titular ([docs/formularios.md](docs/formularios.md)), instalado y autorizado por el titular ese mismo día.
- **La web deja de decir de dónde salen los datos, publicado el 26 de diciembre de 2026** con autorización del titular (commit `c69a23c`), a petición suya. Se quitan «Investigación propia» y las frases parecidas de la portada, las fichas, los listados, los artículos, «Quiénes somos», el aviso legal, las descripciones para buscadores y `llms.txt`. También se quitan «según la marca» o «hemos encontrado» de los textos de 86 fichas, sin cambiar ninguna cifra. Se mantienen la fecha de la última revisión y el aviso de que las cifras son orientativas y la marca no las ha validado. Desaparece además la nota de debajo del formulario («Te responde Compara Franquicias…»): lo mismo se explica en la política de privacidad, que hay que aceptar para enviarlo. La versión anterior es el commit `4b9465b`.
- **Mejoras para Google, publicadas el 27 de diciembre de 2026** con autorización del titular (commit `aad087b`), que las pidió después de la auditoría del 26 de diciembre. La versión anterior es el commit `9c52e2e`.
  - **53 páginas por tipo de negocio** (`/franquicias-de/cafeterias/`, `/franquicias-de/heladerias/`…), con texto, consejos y preguntas propias, enlazadas desde el menú, la portada, los sectores y las fichas. Además, la lista «Franquicias sin local».
  - **Provincias:** cada página empieza por las marcas nacidas en ella y las que ya tienen locales, y añade un párrafo propio y sus municipios. El parecido medio entre dos páginas de provincia baja del 92 % al 19 %.
  - **Franquicias baratas:** las más económicas de cada sector, en lugar de repetir la lista de «hasta 60.000 €».
  - **Enlaces a IA Franquicias marcados como comerciales** (`rel="sponsored noopener"`). No cambian el destino, los parámetros, el texto ni los eventos de GA4.
  - **Salto de la cabecera al cargar:** letra de respaldo con las mismas medidas. De 60 mediciones en móvil (30 páginas a dos anchos), las que saltaban pasan de 27 a 6.
  - **Ocho fichas ampliadas:** Dia, Rodilla, Charter, Suma, Ginos, Telepizza, Starbucks y TIPSA. En Dia se quitan dos cifras (el aval de 12.000 a 25.000 € y los 1.000 €/m²) que ya no se pueden confirmar, y la inversión de Ginos pasa de 432.000 a 485.000 €.
  - Comprobado frente a la versión publicada: no desaparece ninguna página, los formularios de las fichas y los enlaces al asesoramiento son los mismos y no hay enlaces rotos ni títulos repetidos. Después de publicar, las 1.501 páginas y los 1.289 logotipos de la web pública son iguales que los revisados.
- **Aviso de cookies más rápido, publicado el 27 de diciembre de 2026** con autorización del titular (commits `c9b50f2` y `3e73b35`). La versión anterior es el commit `4baf6db`. El aviso salía al final de la carga y, como suele ser el texto más grande de la pantalla, Google lo tomaba como contenido principal: la ficha de Dia tardaba 2,7 s y la portada pasó de 1,8 a 3,1 s cuando el texto creció una línea con las mejoras. Ahora sale con el primer pintado, dice lo mismo en menos espacio y en móvil los tres botones caben en una fila. Además, el título de la portada cabe en dos líneas en los móviles de menos de 375 px y ya no salta al cargar.
- **Actualidad se convierte en un periódico diario, publicado el 31 de diciembre de 2026 a las 00:47** con autorización del titular, a petición suya (commit `0af0869`). La versión anterior es el commit `63514ef`. Se subió el 30 a las 23:38 y una avería de GitHub retrasó la publicación más de una hora. La escritura automática desde n8n no llegó a activarse: la sustituye la del punto siguiente.
  - **En la web:** portada de diario con artículo principal, breves y columnas por sección; cinco secciones (Aperturas, Marcas, Inversión, Oportunidades y Mercado); «Sin confirmar», con el seguimiento de cada información hasta que se aclara; archivo por meses; cubiertas con el logotipo de la marca; política editorial; y seis artículos nuevos con noticias comprobadas.
  - **Aviso de inteligencia artificial** en cada artículo automático (decisión 15).
  - **En n8n:** tres flujos que investigan, escriben, comprueban y publican a las 07:59, y otro que comprueba los accesos ([cómo funcionan](docs/redaccion-automatica.md)). Están apagados y en modo de simulación.
  - **Si un día falla:** siete artículos de reserva, que publica GitHub.
  - Comprobado: 1.518 páginas sin enlaces rotos, títulos repetidos ni palabras vetadas; no desaparece ninguna página de las publicadas. Los flujos se han probado por todos sus caminos con datos simulados, y tres artículos escritos con el formato que sale de n8n se han montado en una copia de la web. Después de publicar, todas las páginas de la web pública son iguales que las revisadas, salvo la imagen para compartir de los 44 artículos, que se crea en GitHub; el flujo 1 lee bien los datos publicados, y la tarea del artículo de reserva funciona en GitHub.
- **Edición diaria sin coste por uso, publicada el 31 de diciembre de 2026** con autorización del titular, a petición suya. La versión anterior es el commit `0af0869`. Escribir con los flujos de n8n costaba alrededor de un dólar al día.
  - **Quién escribe:** una tarea programada en la nube de Claude, incluida en el plan y creada el 31 de diciembre. Entrega el artículo y sus notas en una rama, y GitHub los comprueba, los guarda en `main` a las 07:58 y publica ([cómo funciona](docs/redaccion-automatica.md)).
  - **Ensayo en la nube, el 31 de diciembre:** la tarea abrió las webs, eligió una noticia, escribió el artículo, lo hizo verificar y lo subió a una rama de prueba en menos de cuatro minutos, sin publicar nada. Sus datos se contrastaron después con las páginas originales y coincidían. De ahí salieron cuatro retoques en sus instrucciones.
  - **Si falla:** segundo intento a las 07:20 y repaso de GitHub a las 08:20, que publica un artículo de reserva.
  - **n8n** se queda solo con el correo diario (flujo «Actualidad · Aviso de la mañana», encendido el 31 de diciembre). Los cuatro flujos anteriores siguen allí, apagados.
  - **Edición del 1 de enero de 2027**, escrita siguiendo las mismas instrucciones que tendrá la tarea. La verificación encontró un titular que exageraba y un dato que se había quedado viejo, y se corrigieron.
  - Además, una cifra ya no se separa de su unidad al cambiar de línea («250.000 €»), ni en el texto y las tablas de los artículos ni en la imagen para compartir.
- **Logotipos oficiales, a petición del titular:** 1.289 de las 1.291 marcas muestran su logotipo o icono oficial en las tarjetas, en la cabecera de la ficha, en la portada y en el comparador. El mismo 24 de diciembre de 2026 se publicaron 284 (commit `757d9e6`). Después se añadieron 5 (Charter, Tim Hortons, Carlos Conde, Oh My Cut! y Perito Urgente), se corrigieron los fondos puestos a ojo, se recortó el margen vacío de los que salían diminutos y se ajustaron la tabla de la portada y el comparador, donde los logotipos cortaban la tercera marca o quedaban tapados por la cruz. Estas correcciones se publicaron la noche del 24 de diciembre de 2026 con autorización del titular (commit `42fe023`); la versión anterior es el commit `757d9e6`. Folder y Viajes Eroski siguen con su pictograma: la web de Folder pide una verificación anti-robots y la de Viajes Eroski rechaza la conexión.
- **Construcción:** 1.519 páginas en unos 20 segundos, sin dependencias. Pillow solo hace falta para las imágenes sociales, y la tarea automática ya lo instala.
- **Correo propio en la web, publicado el 2 de enero de 2027** a petición del titular: las páginas muestran el correo de Compara Franquicias (`contacto` en `config.json`). Ese mismo día los formularios pasaron a llegar también ahí, con una versión nueva del programa de envío ([formularios](docs/formularios.md)). La política de privacidad ya no dice a qué dirección llegan. La versión anterior es el commit `73b31fe`.
- **Resumen diario en LinkedIn, en marcha desde el 2 de enero de 2027** a petición del titular. La versión anterior es el commit `6d5c0e5`. Cada artículo puede llevar su propio resumen (`linkedin`) y la web deja en `/datos/actualidad.json` el texto listo para enviar: titular, resumen, enlace a la noticia y aviso de inteligencia artificial. Las páginas no cambian. Un flujo de n8n lo publica una vez al día, a las 08:05, en la página de LinkedIn del portal ([cómo funciona](docs/redaccion-automatica.md)).
  - Comprobado: respecto a la web publicada solo cambia ese archivo de datos; las reglas detectan los 15 textos mal escritos a propósito, avisan si falta el resumen y aceptan los 3 buenos; y el flujo se ha probado con respuestas simuladas (publicada, repetida, rechazada, sin respuesta, sin noticia), con un borrador y con la primera publicación real, la del 2 de enero. El primer envío a su hora es el del 3 de enero. El correo que avisa de un fallo se probó ese mismo día con un envío real y llegó a la bandeja de entrada.
  - El pie de todas las páginas lleva el icono de LinkedIn, que abre la página del portal. También figura en los datos de la organización para los buscadores. La dirección está en `redes.linkedin` de `config.json`: si se deja vacía, el icono desaparece.
- **Dos avisos menos y una pregunta nueva, publicados el 2 de enero de 2027** con autorización del titular, a petición suya. La versión anterior es el commit `ef87e1d`.
  - Las fichas ya no llevan el bloque «Sobre estos datos». La frase «la marca no las ha validado» desaparece también de la nota de los costes, de las preguntas frecuentes, de los rankings, de «Quiénes somos» y de `llms.txt`. Quedan «Cifras orientativas» y la fecha de revisión junto a los números, y el aviso legal.
  - «El asesoramiento lo presta IA Franquicias, no la marca» desaparece de las fichas y de los demás bloques de asesoramiento, que siguen nombrando a IA Franquicias en su texto.
  - En las 1.282 fichas de las que no conocemos las zonas, «Zonas de expansión» invita a preguntar por la exclusividad de la zona y lleva al formulario de la ficha.
  - Comprobado: respecto a la web publicada solo cambian esas frases y un margen del bloque de asesoramiento.
- **Datos que faltaban en las fichas, preparado el 2 de enero de 2027 y pendiente de autorización para publicar**, a petición del titular. La versión anterior es el commit `5872edb`.
  - **1.309 datos nuevos en 987 fichas:** si la marca necesita local (785), exclusividad de zona (254) y 270 cifras o condiciones de 174 marcas: red, canon de entrada, royalty, duración, publicidad, inversión, superficie y población. Salen de la web o del dossier de cada marca, o de lo que su ficha ya contaba en el texto. En 345 fichas, «¿Necesita local?» se responde por el tipo de negocio (una cafetería, un gimnasio o una tienda lo necesitan).
  - Las marcas con inversión conocida pasan de 325 a 344 y las que no tienen ningún dato económico, de 802 a 762. La lista «Franquicias sin local» pasa de 91 a 100.
  - Quedan 1.272 fichas con dos o más datos vacíos (antes, 1.282): la mayoría de las marcas no enseña sus condiciones.
  - Se corrigen 20 avisos que decían que faltaba un dato que sí está, y el texto de La Vitoriana, que solo contaba una de sus formas de abrir.
  - Las preguntas frecuentes dicen qué local hace falta aunque no se conozcan los metros. La calculadora coge a la vez la cuota fija y el porcentaje, y no suma la publicidad si va dentro del royalty.
  - Comprobado: no aparece ni desaparece ninguna página; sin enlaces rotos, títulos repetidos ni palabras vetadas; los formularios son los mismos, y ningún dato que ya estaba se ha perdido.

## Auditorías hechas

| Auditoría | Resultado |
| --- | --- |
| Competencia (Tormo, Mundo Franquicia) | [docs/investigacion-competencia.md](docs/investigacion-competencia.md). Ninguna ofrece comparador, búsqueda por texto ni la inversión en las tarjetas |
| Datos | 1.291 marcas: 344 con inversión conocida y 762 sin ningún dato económico (2 de enero de 2027); los 35 sectores tienen marcas, así que ya no queda ninguno con `noindex` |
| Enlaces internos | 1.518 páginas, 0 enlaces rotos, 0 restos de plantilla (30 de diciembre, con el diario) |
| SEO técnico | Títulos y descripciones únicos, canónicas, JSON-LD válido, preguntas de FAQPage iguales a las visibles, encabezados sin saltos. Quedan 20 títulos de más de 70 caracteres: 13 de artículos y las fichas de Viajes Eroski, Alquicoche, Escuela Infantil Trastes, La Ventana Natural, La Boutique Trattoria Viajera, Ramen San y Perfect Visions, que se dejan así |
| Accesibilidad automática | Sin campos sin etiqueta, sin imágenes sin `alt` y sin ids duplicados. Contraste AA calculado para los pares principales |
| Analítica | GA4 con consentimiento (desde el 21 de diciembre) más los eventos de uso del rediseño, sin datos personales ([docs/analitica.md](docs/analitica.md)) |
| Honestidad del contenido | Se quitaron promesas que la web no cumple: captación de candidatos, newsletter, llamadas y reuniones agendadas |

## Decisiones

1. **No se publica nada sin autorización.** El rediseño se hizo en una rama y se publicó cuando el titular lo autorizó.
2. **Las URL no cambian.** GitHub Pages no admite redirecciones 301.
3. **Dos caminos para quien se interesa por una marca** (pedido del titular, 26 de diciembre de 2026; hasta entonces solo existía el segundo):
   - el formulario de la ficha, que llega al correo del portal y no pasa ni por la marca ni por IA Franquicias ([formularios](docs/formularios.md));
   - el asesoramiento de IA Franquicias, en su web. El enlace lleva la marca que se estaba mirando, sin datos personales ([parámetros](docs/integracion-ia-franquicias.md)).
4. **La web no dice que Compara Franquicias e IA Franquicias tengan el mismo dueño.** Dice quién presta cada servicio.
5. **No se llama independiente al asesoramiento.**
6. **El comparador describe y no recomienda.** «Más baja», «Mayor red» o «Más datos» en vez de «Mejor».
7. **La búsqueda distingue sector y actividad.** «Restaurante» encuentra toda la hostelería; «pizza», solo pizzerías e italianos.
8. **Analítica solo con consentimiento.** GA4 solo se carga si la persona acepta. Lo que se escribe en los buscadores no pasa a la URL si parece un dato personal, porque la URL llega a GA4.
9. **Cifra y unidad nunca se separan** («54.000 €»).
10. **La web no dice de dónde salen los datos** (decisión del titular, 23 y 26 de diciembre de 2026). No enlaza fuentes ni escribe «investigación propia» o «según la marca», tampoco en las descripciones para buscadores, en los datos estructurados ni en los JSON públicos. Cada ficha indica la fecha de la última revisión y que las cifras son orientativas. Desde el 2 de enero de 2027 no dice que la marca no las ha validado: queda en el aviso legal. Lo que falta aparece como «Sin datos». Las promesas de cada marca sobre ventas, márgenes o plazos están solo en «Lo que destaca la marca», como cifras orientativas o estimadas.
11. **Logotipo oficial de cada marca** (pedido del titular el 24 de diciembre de 2026). Cada marca muestra el logotipo o icono que publica en su propia web (o en la de su grupo), sin retocar el dibujo, sobre una placa blanca o sobre su color si el logotipo es blanco. Si no lo tenemos, lleva el pictograma de su actividad. Los sectores y las publicaciones siguen con sus pictogramas propios ([sistema de diseño](docs/sistema-de-diseno.md#logotipos-de-las-marcas)). El aviso legal y el pie indican que las marcas y los logotipos pertenecen a sus titulares. Si una marca pide que se retire el suyo, se borra su entrada de `datos/logos.json` y su archivo de `estaticos/logos/`.
12. **Los enlaces a IA Franquicias se marcan como comerciales** (`rel="sponsored noopener"`), como pide Google. Lo aprobó el titular el 26 de diciembre de 2026. La web sigue sin decir que compartan dueño (decisión 4).
13. **Cada página aporta algo que las demás no tienen.** Las que solo cambiaban el nombre (provincias, «Franquicias baratas») se rehicieron. Un tipo de negocio nuevo necesita su texto, sus consejos y sus preguntas en `datos/tipos.json` ([criterio](docs/arquitectura-de-informacion.md#páginas-que-no-se-repiten)).
14. **El diario se publica sin aprobación manual** (pedido del titular, 30 de diciembre de 2026). A cambio, cada texto pasa controles automáticos y una segunda lectura que abre las páginas de origen, y los días sin noticia sale un análisis con los datos del directorio: nunca se inventa una noticia ([criterios](docs/redaccion-automatica.md)). Un artículo al día con su página, más breves, para no caer en lo que Google considera contenido masivo.
15. **Los textos automáticos avisan de que los ha escrito una inteligencia artificial.** Lo exige el artículo 50.4 del Reglamento europeo de inteligencia artificial, en vigor para esto desde el 2 de agosto de 2026, cuando nadie revisa el texto antes de publicarlo.
16. **Lo que no está confirmado se publica separado y etiquetado** (pedido del titular), sin tratar de insolvencias, impagos, despidos, delitos ni personas. Los artículos guardan de dónde sale la noticia, pero la web no lo muestra (decisión 10). El titular tiene pendiente decidir si se nombra al medio en lo que está sin confirmar: `publicacion.mostrar_fuentes` en `config.json`.
17. **La edición diaria no puede generar gastos** (pedido del titular, 31 de diciembre de 2026). La escribe una tarea de la nube de Claude incluida en su plan, sin compra de uso adicional: si el límite se agota, sale un artículo de reserva. Quien escribe entrega en una rama; lo que llega a `main` lo decide el programa de `main`, que vuelve a pasar las reglas y no acepta nada más que el artículo del día.
18. **El diario sale también en LinkedIn** (pedido del titular, 2 de enero de 2027): una publicación al día con el resumen y el enlace a la noticia completa, sin hashtags y solo en la página de Compara Franquicias.

## Cambios por archivo

| Archivo | Cambio |
| --- | --- |
| `estaticos/css/estilos.css` | Reescrito: tokens, tema claro y oscuro, 21 secciones, móvil primero |
| `estaticos/js/app.js` | Reescrito: navegación, filtros con URL, búsqueda con sinónimos, selección, comparador, asistente y calculadora. Analítica: el GA4 de `main` más los eventos `cf_*` |
| `motor/paginas.py` | Nueva portada, sectores, asesoramiento, comparador y listados. Encabezados, títulos y textos para anunciantes |
| `motor/ui.py` | Enlace al asesoramiento con los parámetros de `main` (UTM, `franquicia`, `ficha`) también para varias marcas o ninguna, tarjetas, cabecera, pie, `recortar()` y títulos SEO |
| `motor/sitio.py` | Sinónimos por sector y por actividad, fecha de alta, textos cortos con espacio de no separación |
| `motor/seo.py`, `motor/imagenes.py` | Datos estructurados de colección y servicio, colores del manifiesto y de las imágenes |
| `motor/pictos.py` | Nuevo: 65 pictogramas propios, color por sector, tono por marca y el sprite del comparador. Pictograma para las actividades de las marcas nuevas. `logo()` y `marca()` pintan el logotipo oficial y, si falta, el emblema |
| `datos/logos.json`, `estaticos/logos/` | Nuevos: el logotipo de cada marca, con la URL de la que se tomó y la fecha |
| `motor/diario.py`, `motor/pauta.py` | Nuevos: secciones del diario, lectura y control de cada artículo, seguimiento de lo que está sin confirmar y datos que necesita la redacción automática |
| `motor/base.py` | `euros()` y `porcentaje()` con espacio de no separación; `unir_unidades()` |
| `datos/franquicias.json` | Campo `alta`. 200 marcas nuevas el 24 de diciembre, 400 más el 25 y 600 más el 26 |
| `datos/sectores.json` | Subsectores nuevos para las marcas nuevas (barberías, autoescuelas, pilates, kebabs…); el 25 de diciembre, 12 más (empanadas, movilidad eléctrica, ferreterías, servicio doméstico…) y otros 19 con el cuarto lote (pádel, escape rooms, gasolineras, psicología, floristerías…); 13 más con el quinto (carnicerías, ortopedias, escalada, centros de negocios…) |
| `datos/tipos.json` | Nuevo: 53 tipos de negocio con página propia |
| `datos/provincias.json` | Un párrafo propio por provincia y 390 municipios con su población |
| `datos/servicios.json` | Planes para franquiciadores sin promesas que la web no cumple |
| `datos/faqs.json` | «Te escribiremos» en lugar de «te llamaremos» |
| `contenido/paginas/politica-de-privacidad.md` | Sin newsletter ni formularios que ya no existen; explica la derivación a IA Franquicias y lo que se guarda en el navegador. Con el formulario de las fichas, también qué datos recoge y quién hace el envío |
| `integraciones/google-apps-script/`, `docs/formularios.md` | Nuevos: el programa que manda por correo lo que llega de los formularios y cómo se instala |
| `contenido/paginas/quienes-somos.md` | Resumen sin la palabra «independiente». Explica que el diario se elabora con inteligencia artificial |
| `contenido/paginas/politica-editorial.md`, `contenido/reserva/` | Nuevos: qué se publica y con qué reglas, y los artículos para los días en que falle la edición |
| `reserva.py`, `.github/workflows/publicar-cada-dia.yml` | Nuevo programa que publica un artículo de reserva y la tarea que lo llama |
| `edicion.py`, `motor/control.py`, `.github/workflows/recibir-edicion.yml` | Nuevos: contexto del día y reglas fijas para quien escribe la edición, entrega en una rama, recepción a su hora y repaso de las 08:20 |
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
- **Ficha:** cifras clave, índice fijo, barra inferior en móvil, botón Comparar con estado, botones de asesoramiento y bloque «¿Quieres saber más sobre esta franquicia?» al final.
- **Formulario de la ficha:** probado con un servidor local que imita a Google y, el 26 de diciembre de 2026, con un envío real desde la ficha de Kumon, que el programa confirmó en unos 2 segundos y el titular recibió. Repetido después en la web publicada, en pantalla de móvil, con la ficha de Alquicoche y con el formulario de contacto.
  - Las 1.291 fichas llevan uno, con su marca y su dirección; los enlaces de asesoramiento son los mismos que antes.
  - Avisa del campo que falta o está mal, y tres clics seguidos hacen un solo envío.
  - Si el servidor falla, rechaza los datos o no contesta, lo dice y no borra lo escrito. Solo confirma cuando el programa confirma.
  - Funciona sin JavaScript y los datos nunca pasan a la URL.
  - En GA4 cuenta solo los envíos confirmados, con la marca y sin datos personales.
- **Comparador:**
  - `?f=` y `dif=1`, añadir y quitar marcas;
  - etiquetas neutras y nota de datos;
  - vista apilada en móvil;
  - enlace de asesoramiento con las marcas comparadas.
- **Asesoramiento:** explica quién presta el servicio. El enlace incluye la selección de marcas y lo dice debajo del botón.
- **Menú móvil:** a pantalla completa, con cierre por Escape y foco devuelto. Corregido: antes salía recortado.
- **Analítica y consentimiento:** comprobado sin enviar nada a Google (descarga de `gtag.js` bloqueada en la prueba).
  - Antes de decidir no sale nada.
  - Al aceptar salen en orden los eventos guardados: `view_franchise`, `cf_seleccion_anadir`, `franchise_interest` y `click_advisory`, uno por doble clic.
  - Al rechazar se descartan.
  - Al retirar el consentimiento se borran las cookies `_ga*` y se recarga la página.
- **Enlaces a IA Franquicias:** unos 11.400 enlaces, todos en otra pestaña. El de cada ficha es idéntico al que estaba publicado. En el comparador y en la página de asesoramiento, el enlace lleva las marcas elegidas.
- **Buscadores:** lo escrito pasa a la URL al dejar de escribir y nunca si parece un email o un teléfono.
- **Actualidad:** portada, secciones, «Sin confirmar», archivo, artículo y menú, en ordenador y en móvil. Lo que está sin confirmar cambia a «Confirmado» cuando sale el artículo que lo aclara y a «No se confirmó», con `noindex`, a los 60 días.

### Implementado, sin prueba completa

- Asistente y calculadora: cargan y calculan sin errores. No se probaron todas las combinaciones.
- Llegada real de los eventos a GA4: se comprueba en el informe «Tiempo real» con la web publicada.
- Envío real de los formularios de registro y anunciantes: usan el mismo programa que los de las fichas y contacto, pero solo se han probado con el servidor que imita a Google.
- Estilos de impresión y movimiento reducido.
- Edición diaria en la nube de Claude: la entrega, la recepción y el repaso están probados en local, con un repositorio de prueba y el reloj simulado (once situaciones), y las reglas fijas detectan los 23 errores puestos a propósito. Falta ver una entrega real en GitHub, con la espera hasta las 07:58: el 1 de enero, con un artículo ya escrito, y el 2 de enero, con el primero que escriba la tarea.
- Tarea de GitHub con el artículo de reserva: el 31 de diciembre se ejecutó en GitHub con la edición ya publicada y, como debe, no cambió nada. Falta verla publicar uno: será el primer día que no llegue la edición.

### Parcialmente implementado

- **Rendimiento:**
  - sin librerías, pero CSS (104 KB) y JS (88 KB) sin minificar;
  - con 1.291 marcas, el directorio pesa 259 KB de HTML (44 KB comprimido, que es como lo sirve GitHub Pages) y cada página de provincia, unos 150 KB (25 KB). Antes de cargar las marcas a demanda eran 2,3 MB por página con 691 marcas. Los datos de todas las marcas (206 KB comprimidos) solo se descargan al bajar, filtrar u ordenar;
  - `content-visibility` en las tarjetas de los listados, para que el navegador solo maquete las que están a la vista. No se ha medido en un móvil real;
  - medido con PageSpeed Insights en móvil. El 26 de diciembre de 2026: portada 98, Kumon 96, Rodilla 95 y Dia 78, por el salto de la cabecera. El 27, con las mejoras para Google publicadas: Dia 96 (el salto baja de 0,353 a 0), Cafeterías 99 y portada 93, por el aviso de cookies; ese mismo día, con el aviso ya corregido, portada 98 y Dia 99, las dos sin saltos. La nota de SEO pasa de 92 a 100. El 31, con el diario publicado: portada 98 y Actualidad 99.
- **Accesibilidad:** revisión automática y de teclado. Falta una prueba con lector de pantalla.

## Pendiente

1. **Calculadora:** con una marca cargada, las ventas de ejemplo pueden mostrar «No se recupera» en rojo junto al nombre de la marca. Propuesta: no mostrar resultados hasta que la persona escriba sus ventas, o rotular el bloque como «Escenario de ejemplo».
2. **408 fichas sin ningún dato clave:** ampliarlas o pedir a Google que no las tenga en cuenta. Decisión del titular.
3. **Coincidencias con franquiciashoy.es:** tramos de inversión, nombres de sector y listas, heredados de la estructura que se tomó como referencia al crear el portal (ver [docs/investigacion-competencia.md](docs/investigacion-competencia.md)). Decisión del titular. Los tramos se pueden cambiar sin perder posicionamiento; las URL no.
4. **Títulos largos:** acortar los títulos de los 13 artículos de más de 70 caracteres si se quiere que Google no los corte.
5. **Minificar CSS y JS** en `build.py`.
6. **Prueba con lector de pantalla** (NVDA o VoiceOver).

## Bloqueado por autorización

| Tarea | Qué hace falta |
| --- | --- |
| Alojar Inter y Manrope en la propia web | Autorización para descargar las fuentes |
| En GA4: marcar `click_advisory` como evento clave y decidir si se desactivan las vistas de página por cambios del historial | Acceso del titular a GA4 ([docs/analitica.md](docs/analitica.md)) |
| Newsletter | Contratar un servicio |
| Validación de parámetros y evento `generate_lead` en la landing de IA Franquicias | Cambios en su web, que este proyecto no toca |
| Instalar Pillow en local | Autorización para descargar |
| Datos del titular (nombre, NIF, domicilio) en el aviso legal | Decisión del titular. La LSSI y el RGPD los exigen, y más desde que las fichas recogen datos personales |
| Explicar en la web que IA Franquicias también trabaja para franquiciadores | Decisión del titular |

## Siguiente paso exacto

1. Leer las primeras ediciones escritas por la tarea (la primera salió el 2 de enero de 2027) y, si algo no convence, ajustar sus instrucciones.
2. Comprobar en GA4 (informe «Tiempo real») que llegan `view_franchise`, `click_advisory` y los eventos `cf_*` de la web publicada.
3. Marcar `click_advisory` como evento clave en cuanto aparezca en Administrar > Eventos.
4. Decidir la calculadora (punto 1 de «Pendiente»).
