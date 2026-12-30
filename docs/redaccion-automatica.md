# Redacción automática de Actualidad Franquicias

«Actualidad Franquicias» es el diario de la web (`/actualidad/`). Sale cada día a las 07:59, hora de Madrid, sin que nadie lo apruebe antes.

- **n8n** investiga, elige, escribe, comprueba y sube un solo archivo a `main`.
- **GitHub** genera la web con ese archivo y la publica.
- **La web** le da hecho a n8n lo que no conviene que improvise: qué se ha publicado ya, a qué páginas puede enlazar y qué análisis tocan, con las cifras contadas.

## Un día normal

| Hora de Madrid | Qué pasa |
| --- | --- |
| 06:30 | n8n lee lo publicado y el directorio, busca noticias de los últimos días, elige una, escribe el artículo y lo comprueba |
| 07:58 | Sube `contenido/actualidad/AAAA-MM-DD-direccion.md` a `main` |
| 07:59 | GitHub regenera la web en menos de un minuto y avisa a los buscadores. n8n mira hasta diez veces que el artículo se abra y manda un correo con el resultado |
| 08:20 | Repaso: si no hay edición de hoy, n8n pide a GitHub un artículo de reserva |
| A lo largo de la mañana | La tarea programada de GitHub hace la misma comprobación, por si n8n estuviera caído. No es puntual: puede retrasarse horas |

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

1. Claude busca y anota hechos sueltos, cada uno con la página de la que sale. Unas reglas fijas descartan lo repetido, lo antiguo y lo que no tiene página detrás.
2. Otra llamada escribe el artículo solo con esos hechos.
3. Unas reglas fijas revisan el texto: longitudes, apartados, enlaces solo a páginas de esta web, ninguna cifra que no estuviera en los hechos y ninguna palabra vetada (de dónde sale la información, rentabilidad o beneficios, frases de publicidad, otros directorios).
4. Una tercera llamada, que no ha visto cómo se escribió, abre las páginas de origen y busca errores.
5. Si algo falla, el texto se corrige, hasta tres rondas. Si no lo pasa, se prueba con la siguiente opción del día, hasta tres. Si ninguna sirve, sale un artículo de reserva.
6. Al generar la web, `motor/diario.py` vuelve a mirar el archivo. Si es demasiado corto, no tiene resumen, lleva HTML o cita direcciones de otras webs, no se publica y lo demás sale igual.

## Los flujos de n8n

Están en la carpeta «Compara Franquicias · Actualidad». Las instrucciones que recibe Claude y el código de los nodos se guardan allí y no aquí, porque este repositorio es público.

| Flujo | Qué hace |
| --- | --- |
| Actualidad · 1 Edición diaria | El que manda: horarios, elección, publicación, reserva, registro y correo |
| Actualidad · 2 Redacción y control | Escribe un artículo y lo comprueba |
| Actualidad · 3 Llamada a Claude | Única puerta a Claude: reintentos, errores explicados y cuenta del gasto |
| Actualidad · 0 Comprobar los accesos | A mano. Dice si valen la clave de Claude y el acceso a GitHub, sin gastar ni cambiar nada |

Cada día queda apuntado en la tabla «Actualidad · Registro»: fecha, resultado, titular, fuentes y gasto.

### Accesos

Los crea el titular en n8n. Nunca se escriben en este repositorio ni en un chat.

| Acceso | Qué necesita |
| --- | --- |
| Claude | Una clave de la consola de Claude, con saldo. La búsqueda web viene activada, salvo que alguien la haya quitado en la consola |
| GitHub | Un acceso limitado a este repositorio, con permiso de lectura y escritura en *Contents* y en *Actions*. Caduca: el flujo avisa desde 15 días antes |
| Gmail | La cuenta que manda los avisos |

### Ajustes

En el nodo «Ajustes» del flujo 1:

| Ajuste | Para qué sirve |
| --- | --- |
| `modo` | `simulacion` escribe el artículo y lo manda por correo sin publicarlo; `publicar` lo publica |
| `fecha` | Vacío: hoy. Con una fecha, sirve para probar otro día en simulación |
| `hora_salida`, `hora_publicacion` | Cuándo se sube (07:58) y qué hora lleva el artículo (07:59) |
| `modelo`, `esfuerzo_*` | Modelo de Claude y cuánto se detiene a investigar, escribir y verificar |
| `max_busquedas`, `max_paginas` | Tope de búsquedas y de páginas abiertas al investigar |
| `tope_gasto` | Dólares al día. Al llegar, deja de intentarlo y sale un artículo de reserva |
| `avisar` | `siempre`, un correo al día; `problemas`, solo cuando algo no ha ido bien |
| `dominios_excluidos` | Webs que no se consultan: otros directorios de franquicias y las propias |

## La pauta: `/datos/actualidad.json`

`build.py` lo genera cada vez con `motor/pauta.py` y `motor/diario.py`. Contiene lo publicado (para no repetir temas y seguir lo que está sin confirmar), los sectores y tipos de negocio, las páginas que se pueden enlazar y los próximos análisis.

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
| `breves` | `[{"titulo": "…", "texto": "…", "marca": "granier", "estado": "confirmada"}]` |
| `portada` | `si` para que abra la portada aunque ese día haya otros artículos |
| `resuelve`, `desenlace` | Dirección del artículo sin confirmar que este aclara, y `confirmado` o `desmentido` |
| `correccion` | Qué se ha corregido y cuándo. Sale al principio del texto |
| `tema` | Clave para no repetir el mismo asunto |
| `fuentes` | `[{"nombre": "…", "url": "https://…"}]`. No se ven en la web salvo que `publicacion.mostrar_fuentes` lo permita en `config.json` (`nunca`, `rumores` o `siempre`) |
| `patrocinado` | `si` añade «Contenido patrocinado» |

## Tareas habituales

- **Escribir el artículo de un día a mano:** `python nueva_publicacion.py "Título" --categoria guias --fecha 2027-01-15`. Ese día n8n no escribe otro: solo pide a GitHub que lo publique a su hora.
- **Corregir:** edita el archivo en `contenido/actualidad/` y añade `correccion`. El correo diario trae el enlace directo.
- **Retirar un artículo:** borra su archivo. La página deja de existir en unos minutos.
- **Aclarar a mano algo que estaba sin confirmar:** escribe el artículo nuevo con `resuelve` y `desenlace`.
- **Añadir artículos de reserva:** en `contenido/reserva/`, con un número delante para el orden y sin `fecha`. Si quedan menos de tres, llega un aviso.
- **Ver la web de otro día:** `python build.py --fecha 2027-01-01` y `python servidor.py`.
- **Parar el diario:** desactiva el flujo 1 en n8n. La tarea programada de GitHub seguirá sacando un artículo de reserva al día hasta que se acaben: para pararla también, quita el bloque `schedule` de `.github/workflows/publicar-cada-dia.yml`.

## Si algo falla

| Qué ocurre | Qué pasa |
| --- | --- |
| Claude no responde, la clave no vale o no hay saldo | Sale un artículo de reserva y llega un correo con el motivo |
| Ningún texto pasa los controles | Lo mismo, con la lista de lo que se descartó y por qué |
| GitHub rechaza el archivo | Llega un correo con el artículo entero para poder subirlo a mano. Lo más probable es que haya caducado el acceso |
| El artículo se sube pero no se ve | n8n mira durante unos cinco minutos y avisa |
| n8n está caído | La tarea programada de GitHub publica un artículo de reserva, con retraso |

## El aviso de inteligencia artificial

Todo artículo con `ia: si` lo dice bajo la fecha, en las tarjetas y en el RSS. No es una elección de diseño: desde el 2 de agosto de 2026, el artículo 50.4 del Reglamento europeo de inteligencia artificial obliga a avisar cuando un texto sobre asuntos de interés público se genera con IA y se publica sin que una persona lo revise. El aviso solo se puede quitar de un texto que alguien haya revisado y del que se haga responsable.

La [política editorial](../contenido/paginas/politica-editorial.md) explica al lector estas mismas reglas. Si cambian, hay que cambiarlas en los dos sitios.
