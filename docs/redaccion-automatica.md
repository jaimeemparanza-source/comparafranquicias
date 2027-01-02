# Redacción automática de Actualidad Franquicias

«Actualidad Franquicias» es el diario de la web (`/actualidad/`). Sale cada día a las 07:59, hora de Madrid, sin que nadie lo apruebe antes.

- **Una tarea programada en la nube de Claude** investiga, elige, escribe y entrega el artículo en una rama. Va incluida en el plan de Claude: no tiene coste por uso.
- **GitHub** vuelve a comprobarlo, lo guarda en `main` a su hora, genera la web y la publica.
- **n8n** mira si ha salido, lo cuenta por correo y publica el resumen en LinkedIn.

## Un día normal

| Hora de Madrid | Qué pasa |
| --- | --- |
| 06:20 | La tarea pide el contexto del día, busca noticias de los últimos días, elige una, escribe el artículo, encarga a otro Claude que lo verifique con las páginas delante y lo entrega en la rama `claude/edicion-AAAA-MM-DD` |
| Al llegar | GitHub comprueba la entrega y espera |
| 07:20 | Segundo intento, por si el primero no pudo. Si la edición ya está entregada, termina al momento |
| 07:58 | GitHub guarda el artículo en `main` y borra la rama |
| 07:59 | Regenera la web en uno o dos minutos y avisa a los buscadores |
| 08:05 | n8n publica en la página de LinkedIn el resumen de la edición, con el enlace. Si aún no ha salido, lo intenta otra vez a las 08:35 y a las 10:05, y entonces también vale el artículo de reserva |
| 08:12 | n8n mira la web y manda un correo con lo publicado. Si aún no está, mira otra vez a las 08:47 y dice qué hacer |
| 08:20 | Repaso de GitHub: si no hay edición, publica la que esté entregada o un artículo de reserva |

## Qué se publica

Un artículo al día con su propia página y, si las hay, hasta cuatro noticias breves dentro de él. No más: Google penaliza las webs que publican páginas automáticas en masa, y una pieza trabajada vale más que cinco parecidas.

Se elige en este orden:

1. Una noticia confirmada en España.
2. Una información sin confirmar, si es pública y relevante.
3. Una noticia de fuera que afecte a quien tiene o busca una franquicia en España.
4. Un análisis propio con los datos del directorio, si ninguna de las anteriores da para un artículo.

«Publicar todos los días» nunca significa inventar: los días flojos sale un análisis.

### Confirmado o sin confirmar

Una noticia es `confirmada` si lo dice un organismo oficial o la propia empresa, o si la dan al menos dos medios que no se copian entre sí. En los demás casos es `sin-confirmar`. Para contar algo hay que haber abierto al menos una página que lo diga: un resultado de búsqueda no basta.

Lo que está sin confirmar sigue estas reglas:

- Etiqueta ámbar «Sin confirmar» en todas partes, titular en condicional y un aviso al principio del texto.
- Dos apartados fijos: «Qué se ha publicado» y «Qué falta por saber».
- Nunca trata de insolvencias, impagos, despidos ni delitos, ni de la vida o el trabajo de personas concretas.
- Se sigue hasta el final. El artículo que lo aclara lleva `resuelve` y `desenlace`, y la página antigua pasa a decir «Confirmado» o «Desmentido» con un enlace.
- Si pasan 60 días sin novedades, la página dice «No se confirmó», sale de la sección y deja de aparecer en los buscadores.

### Controles antes de publicar

1. Claude anota hechos sueltos en `edicion/notas.json`, cada uno con la página donde lo ha leído. El artículo solo puede usar esos hechos y los datos del directorio.
2. `python edicion.py comprobar` pasa unas reglas fijas (`motor/control.py`): longitudes, apartados, enlaces solo a páginas de esta web, ninguna cifra que no esté en las notas, ningún tema repetido y ninguna palabra vetada (de dónde sale la información, rentabilidad o beneficios, frases de publicidad). En lo que está sin confirmar, además, el condicional y los asuntos que no se tocan.
3. Otro Claude, que no ha visto cómo se escribió, abre las páginas de origen y busca errores, exageraciones y datos que se hayan quedado viejos. Sin su visto bueno no se puede entregar.
4. GitHub repite las reglas fijas con el programa que hay en `main`. De la rama solo coge el artículo de hoy: cualquier otro cambio que traiga se ignora.
5. Si algo falla, se corrige o se prueba con otra noticia o con un análisis. Si no sirve ninguna, sale un artículo de reserva.
6. Al generar la web, `motor/diario.py` vuelve a mirar el archivo. Si es demasiado corto, no tiene resumen, lleva HTML o cita direcciones de otras webs, no se publica y lo demás sale igual.

## Las piezas

| Pieza | Dónde está | Qué hace |
| --- | --- | --- |
| Tarea «Actualidad Franquicias · edición diaria» | [claude.ai/code/routines](https://claude.ai/code/routines) | Escribe la edición. Sus instrucciones se guardan allí y no aquí, porque este repositorio es público |
| `edicion.py` y `motor/control.py` | Aquí | Contexto del día, reglas fijas, entrega, recepción y repaso |
| `.github/workflows/recibir-edicion.yml` | Aquí | Recibe la entrega y hace el repaso de las 08:20 |
| `.github/workflows/publicar-cada-dia.yml` | Aquí | Genera y publica la web con cada cambio en `main` |
| Flujo «Actualidad · Aviso de la mañana» | n8n | El correo diario |
| Flujo «Actualidad · LinkedIn» | n8n | Una publicación al día, como mucho, en la página de LinkedIn. La envía con el plan gratis de [Buffer](https://buffer.com/), porque LinkedIn exige a los programas propios una autorización que solo da a empresas registradas |
| Flujos «Actualidad · 0», «1», «2» y «3» | n8n, apagados | La primera versión: hace lo mismo, pero paga a Claude por cada uso. Se conserva como alternativa |

### Qué necesita la tarea de Claude

| Qué | Para qué |
| --- | --- |
| GitHub conectado a Claude y [la aplicación de Claude](https://github.com/apps/claude/installations/new) instalada solo en este repositorio | Leerlo y subir la rama del día |
| El entorno «Actualidad», que solo usa esta tarea, con acceso completo a internet. Se cambia en [claude.ai/code](https://claude.ai/code): botón del entorno, debajo del cuadro de mensaje, «Entornos» y la rueda de «Actualidad» | Abrir las webs donde se leen las noticias. El acceso limitado solo deja entrar en GitHub y en repositorios de programas |
| Ninguna otra cuenta conectada | Si una página trajera órdenes escondidas, no podrían llegar al correo ni a otros servicios |

Cada edición gasta parte del uso incluido en el plan. Si a esa hora está agotado, la tarea no arranca, no se cobra nada y sale un artículo de reserva.

## La pauta: `/datos/actualidad.json`

`build.py` lo genera cada vez con `motor/pauta.py` y `motor/diario.py`. Contiene lo publicado, los sectores y tipos de negocio, las páginas que se pueden enlazar, los próximos análisis y cuántos artículos de reserva quedan. Los artículos de los últimos tres días llevan además `linkedin`, el texto listo para publicar, e `imagen`, la de la tarjeta. Lo lee n8n; la tarea de Claude recibe lo mismo con `edicion.py contexto`.

Un análisis responde a una pregunta sobre un sector: cuánto cuesta abrir, qué marcas no cobran canon, cuáles caben en un local pequeño, cuánto se paga cada mes o cuánto dura el contrato. Solo se propone si hay al menos seis marcas con el dato, trae la tabla ya hecha y no se repite hasta pasados 180 días.

## La cabecera de un artículo

Una línea por campo. Las listas van en JSON.

| Campo | Valor |
| --- | --- |
| `titulo`, `resumen`, `fecha` | Obligatorios. El resumen sale en Google y en las tarjetas |
| `titulo_seo` | Título para Google, si el principal es largo |
| `hora` | 07:59 si no se indica |
| `categoria` | `aperturas`, `marcas`, `inversion`, `oportunidades` o `noticias` (se llama «Mercado» en la web). Fuera del diario: `guias`, `reportajes`, `rankings`, `entrevistas`, `historias` |
| `estado` | `confirmada` (si no se indica), `sin-confirmar` o `analisis` |
| `ia` | `si` en todo texto escrito con inteligencia artificial y publicado sin revisión. Muestra el aviso |
| `sector` | Identificador de `datos/sectores.json` |
| `marcas` | `["mcdonalds"]`: su logotipo sale en la cubierta, y su nombre enlaza a la ficha |
| `destacado` | El dato grande de la cubierta, de hasta 24 caracteres |
| `claves` | Dos a cuatro frases cortas |
| `linkedin` | `["Un párrafo.", "Otro párrafo."]`: el resumen para LinkedIn, de hasta tres párrafos y de 180 a 750 caracteres en total. Delante va el titular y detrás el enlace y el aviso de inteligencia artificial: los pone la web. Si falta o no vale, salen el resumen y las claves |
| `breves` | `[{"titulo": "…", "texto": "…", "marca": "granier", "estado": "confirmada"}]` |
| `portada` | `si` para que abra la portada aunque ese día haya otros artículos |
| `resuelve`, `desenlace` | Dirección del artículo sin confirmar que este aclara, y `confirmado` o `desmentido` |
| `correccion` | Qué se ha corregido y cuándo. Sale al principio del texto |
| `tema` | Clave para no repetir el mismo asunto |
| `fuentes` | `[{"nombre": "…", "url": "https://…"}]`. No se ven en la web salvo que `publicacion.mostrar_fuentes` lo permita en `config.json` (`nunca`, `rumores` o `siempre`) |
| `patrocinado` | `si` añade «Contenido patrocinado» |

## Tareas habituales

- **Escribir el artículo de un día a mano:** `python nueva_publicacion.py "Título" --categoria guias --fecha 2027-01-15`. Ese día no se escribe otro: el tuyo sale a su hora.
- **Corregir:** edita el archivo en `contenido/actualidad/` y añade `correccion`. El correo diario trae el enlace directo.
- **Retirar un artículo:** borra su archivo. La página deja de existir en unos minutos.
- **Lo que ya ha salido en LinkedIn no cambia solo:** si corriges o retiras un artículo, corrige o borra también allí la publicación.
- **Dejar de publicar en LinkedIn:** apaga en n8n el flujo «Actualidad · LinkedIn». La web sigue igual.
- **Aclarar a mano algo que estaba sin confirmar:** escribe el artículo nuevo con `resuelve` y `desenlace`.
- **Añadir artículos de reserva:** en `contenido/reserva/`, con un número delante para el orden y sin `fecha`. Si quedan menos de tres, lo dice el correo de la mañana.
- **Ver la web de otro día:** `python build.py --fecha 2027-01-01` y `python servidor.py`.
- **Ensayar una edición:** `python edicion.py contexto --fecha 2027-01-15` da lo que recibe la tarea y `python edicion.py comprobar ARCHIVO --fecha 2027-01-15` pasa las reglas. `python edicion.py` explica todas las órdenes. Lo que se suba a una rama que no empiece por `claude/edicion-` no se publica.
- **Parar el diario:** pausa la tarea en [claude.ai/code/routines](https://claude.ai/code/routines). GitHub seguirá sacando un artículo de reserva al día hasta que se acaben: para pararlo también, quita el bloque `schedule` de los dos archivos de `.github/workflows/`.

## Si algo falla

| Qué ocurre | Qué pasa |
| --- | --- |
| El plan de Claude se ha quedado sin uso a esa hora, o Claude no responde | Hay un segundo intento a las 07:20. Si tampoco puede, sale un artículo de reserva |
| Ningún texto pasa los controles | Sale un artículo de reserva. La tarea deja escrito qué descartó y por qué |
| GitHub rechaza la entrega al comprobarla | Borra la rama, para que se pueda entregar otra. El motivo queda en la pestaña *Actions*, en «Recibir la edición del día» |
| GitHub no arranca al recibir la rama | La recoge el repaso de las 08:20 |
| La edición llega tarde | Se publica igual, con su hora real, aunque ya haya salido la de reserva |
| Caduca la conexión de Claude con GitHub | La tarea no puede arrancar y, a los tres días, se apaga sola. Mientras tanto sale la reserva y el correo lo dice |
| El repaso de GitHub se retrasa | Sus horas programadas no son puntuales, así que se piden varias a lo largo de la noche. Si ninguna cae antes de las 08:20, la reserva sale más tarde |
| LinkedIn o Buffer no aceptan la publicación | Se intenta otra vez, sin la imagen, a las 08:35 y a las 10:05. Si tampoco sale, llega un correo con el motivo y el texto listo para pegarlo a mano |
| Caduca la clave de Buffer | Duran un año como mucho. La publicación deja de salir y el correo lo dice: hay que crear otra en Buffer y cambiarla en n8n |
| No se sabe si ha salido en LinkedIn | No se repite, para que no salga dos veces. Llega un correo para que alguien lo mire en la página |
| n8n está caído | El diario sale igual. Solo faltan el correo y la publicación en LinkedIn |
| GitHub tiene una avería | El artículo sale solo cuando la resuelven, así que ese día no sale a las 07:59. Llega un correo diciendo que todavía no se ve. Las averías se anuncian en [githubstatus.com](https://www.githubstatus.com/) |

## El aviso de inteligencia artificial

Todo artículo con `ia: si` lo dice bajo la fecha, en las tarjetas, en el RSS y en LinkedIn. No es una elección de diseño: desde el 2 de agosto de 2026, el artículo 50.4 del Reglamento europeo de inteligencia artificial obliga a avisar cuando un texto sobre asuntos de interés público se genera con IA y se publica sin que una persona lo revise. El aviso solo se puede quitar de un texto que alguien haya revisado y del que se haga responsable.

La [política editorial](../contenido/paginas/politica-editorial.md) explica al lector estas mismas reglas. Si cambian, hay que cambiarlas en los dos sitios.
