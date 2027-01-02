# Formularios

La web tiene cuatro formularios. Todos llegan al correo de contacto de la web. Esa dirección está escrita en dos sitios: `contacto` en `config.json`, que es la que se ve, y `DESTINO` en [Codigo.gs](../integraciones/google-apps-script/Codigo.gs), que es adonde se mandan. Si cambia, hay que cambiarla en los dos y publicar una versión nueva del programa en Google.

| Formulario | Dónde está | `tipo` |
| --- | --- | --- |
| Recibe más información sobre una marca | Arriba en cada ficha | `informacion` |
| Escríbenos | `/contacto/` | `contacto` |
| Registra tu franquicia | `/registra-tu-franquicia/` | `registro` |
| Cuéntanos tu proyecto | `/anunciate/` | `anunciante` |

El de las fichas pide nombre, teléfono y email (los tres obligatorios) y añade solo la marca, su sector y la dirección de su ficha. El correo llega con la marca por delante en el asunto, por ejemplo «Kumon: Ana García quiere más información», y con dos botones: escribir a la persona y llamarla. No pasa por la marca ni por IA Franquicias: el asesoramiento es otro camino ([integracion-ia-franquicias.md](integracion-ia-franquicias.md)).

Para contestar sirven el botón del correo y «Responder». El mensaje sale de la cuenta de Google donde está instalado el programa, que no es la que lo recibe. Si fueran la misma, o si se leyera con un reenvío a la cuenta que envía, Gmail no respetaría la dirección de respuesta y solo valdría el botón.

## Cómo se envía

La web es estática y no puede mandar correos por sí misma. Lo hace un programa pequeño de Google Apps Script que se ejecuta en la cuenta de Google del titular: recibe los datos y los manda al correo de la web.

- **Es gratis.** Una cuenta de Gmail puede mandar 100 correos al día con Apps Script ([límites de Google](https://developers.google.com/apps-script/guides/services/quotas)). El programa admite como mucho 40 formularios por hora, para que un robot no los gaste todos.
- **No guarda nada.** Lo único que queda es el correo en el buzón. No interviene ninguna otra empresa.
- **Un permiso.** Solo pide «Enviar correo electrónico en tu nombre». No puede leer el buzón.

Está instalado desde el 26 de diciembre de 2026, con el nombre «Formularios de Compara Franquicias». Desde el 2 de enero de 2027 funciona la versión 2, que cambia el correo de destino. En <https://script.google.com>, dentro del proyecto, «Ejecuciones» muestra cada uso. Si un correo no se pudo mandar, el aviso está en el registro de esa ejecución, sin los datos de la persona.

El código está en [integraciones/google-apps-script](../integraciones/google-apps-script). Si se cambia ahí, hay que copiarlo también en el editor de Google: no se actualiza solo.

### Instalación

1. Con la cuenta de Google que mandará los correos, abrir <https://script.google.com> y crear un proyecto.
2. Pegar `Codigo.gs`. En «Configuración del proyecto», activar «Mostrar el archivo de manifiesto "appsscript.json" en el editor» y pegar `appsscript.json`.
3. Elegir la función `probar`, pulsar «Ejecutar» y, en el aviso que sale, «Revisar permisos». Se abre otra ventana, que puede quedar tapada, y ahí el titular da el permiso. Google avisa de que no ha verificado la aplicación: es normal, porque el programa es del propio titular y no está publicado en ningún catálogo. Se sigue desde las opciones avanzadas de ese aviso. Debe llegar un correo de «Marca de prueba».
4. «Implementar» > «Nueva implementación». Con el manifiesto pegado, ya aparece como «Aplicación web», se ejecuta como la propia cuenta y da acceso a cualquier usuario. Pulsar «Implementar» y copiar la dirección que termina en `/exec`.
5. Ponerla en `formularios.endpoint` de `config.json` y generar la web.

Al abrir esa dirección en el navegador debe leerse «Formularios de Compara Franquicias: en marcha.».

Para cambiar el código más adelante: «Implementar» > «Gestionar implementaciones», editar la que está activa y elegir una versión nueva. Así [se conserva la dirección](https://developers.google.com/apps-script/concepts/deployments).

### Qué ve la persona

- Mientras se envía, el botón dice «Enviando…».
- La web solo dice «Hemos recibido tus datos» si el programa confirma que ha mandado el correo (`{"ok": true}`). Si falla, tarda más de 25 segundos o se ha llegado al tope, pide que lo intente de nuevo o escriba al correo, sin borrar lo escrito.
- Sin `endpoint`, el formulario abre el programa de correo de la persona con el mensaje escrito, y es ella quien lo manda.
- Si el navegador no ejecuta JavaScript, el formulario se envía igualmente al programa, que responde con una página sencilla. Los datos nunca van en la URL.

## Contra el correo basura

- Un campo oculto que las personas no ven. Si llega relleno, no se manda el correo y la web muestra el mensaje de error, por si lo hubiera rellenado el navegador de una persona.
- El programa solo acepta los cuatro tipos de formulario y los campos de la tabla, con un largo máximo, y comprueba el email, el teléfono y la aceptación de la política.
- El destinatario está fijado en el programa: nadie puede usarlo para escribir a otra persona.

## Datos personales

- La política de privacidad cambia sola según haya o no `endpoint` (`_rellenar_legales` en `motor/paginas.py`).
- A Google Analytics solo llega que se ha enviado un formulario y de qué marca ([analitica.md](analitica.md)).
- El RGPD exige decir quién es el responsable al recoger datos. El nombre, el NIF y el domicilio se ponen en `titular` de `config.json`; mientras estén vacíos, la web no los muestra.
