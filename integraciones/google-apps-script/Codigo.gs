/**
 * Compara Franquicias: formularios de la web.
 *
 * Recibe lo que se envía en los formularios de www.comparafranquicias.es y lo manda por correo a DESTINO.
 * Se ejecuta en la cuenta de Google del titular de la web. Cómo se instala: docs/formularios.md
 * No guarda nada: lo único que queda es el correo en el buzón.
 */
var DESTINO = "comparafranquicias@gmail.com";   // el mismo que contacto.email en config.json
var WEB = "https://www.comparafranquicias.es/";
var TOPE_POR_HORA = 40;   // Gmail deja mandar 100 correos al día: así un robot no puede gastarlos todos de golpe

var TIPOS = ["informacion", "contacto", "registro", "anunciante"];

// Campos que se aceptan, con su nombre en el correo y en el orden en que se muestran. El resto se ignora.
var CAMPOS = [
  ["franquicia", "Franquicia"], ["marca", "Marca"], ["nombre", "Nombre"], ["cargo", "Cargo"], ["telefono", "Teléfono"],
  ["email", "Email"], ["web", "Web"], ["sector", "Sector"], ["inversion", "Inversión total (€)"],
  ["establecimientos", "Establecimientos"], ["plan", "Plan"], ["asunto", "Asunto"], ["mensaje", "Mensaje"],
  ["ficha", "Ficha"], ["pagina", "Enviado desde"]
];

function doPost(e) {
  // Lo normal es que app.js envíe JSON. Si el navegador no ejecuta JavaScript, el formulario llega tal cual.
  var directo = /urlencoded/.test((e && e.postData && e.postData.type) || "");
  var ok = false;
  try {
    ok = recibir(directo ? e.parameter : JSON.parse(e.postData.contents));
  } catch (error) {
    console.error("No se ha podido enviar un formulario: " + error.name);   // sin datos personales
  }
  return directo ? pagina(ok) : ContentService.createTextOutput(JSON.stringify({ ok: ok })).setMimeType(ContentService.MimeType.JSON);
}

// Al abrir la dirección en el navegador, para comprobar que está en marcha
function doGet() {
  return ContentService.createTextOutput("Formularios de Compara Franquicias: en marcha.");
}

// Para autorizar el programa y ver un correo de ejemplo: elegir «probar» en el editor y pulsar «Ejecutar»
function probar() {
  recibir({ tipo: "informacion", franquicia: "Marca de prueba", sector: "Prueba", nombre: "Persona de prueba", telefono: "600 000 000",
    email: "prueba@example.com", privacidad: "Sí", ficha: WEB, pagina: WEB });
}

function recibir(datos) {
  if (!datos || TIPOS.indexOf(datos.tipo) < 0) return false;
  // Campo oculto para robots. La web muestra el error, no un «recibido» falso, por si lo hubiera rellenado una persona
  if (datos.no_rellenar) return false;
  var d = {};
  CAMPOS.forEach(function (c) { d[c[0]] = c[0] === "mensaje" ? limpio(datos.mensaje, 5000) : limpio(datos[c[0]], 250).replace(/\s+/g, " "); });
  if (!datos.privacidad || !d.nombre || !/^[^\s@<>",;]+@[^\s@<>",;]+\.[^\s@<>",;]+$/.test(d.email)) return false;
  if (datos.tipo === "informacion" && (!d.franquicia || d.telefono.replace(/\D/g, "").length < 9)) return false;
  if (d.ficha.indexOf(WEB) !== 0) d.ficha = "";
  if (d.pagina.indexOf(WEB) !== 0 || d.pagina === d.ficha) d.pagina = "";
  if (!quedaHueco()) return false;

  var filas = CAMPOS.filter(function (c) { return d[c[0]]; }).map(function (c) { return [c[1], d[c[0]]]; });
  MailApp.sendEmail({
    to: DESTINO,
    replyTo: d.email,
    name: "Compara Franquicias",
    subject: asunto(datos.tipo, d),
    body: filas.map(function (f) { return f[0] + ": " + f[1]; }).join("\n") + "\n\nHa aceptado la política de privacidad.",
    htmlBody: correo(d, filas)
  });
  return true;
}

function asunto(tipo, d) {
  var t = {
    informacion: d.franquicia + ": " + d.nombre + " quiere más información",
    registro: "Ficha de una franquicia: " + (d.marca || d.nombre),
    anunciante: "Quiere anunciar su franquicia: " + (d.marca || d.nombre),
    contacto: "Consulta desde la web: " + d.nombre + (d.asunto ? " (" + d.asunto + ")" : "")
  }[tipo];
  return t.slice(0, 180);
}

// El correo sale de la cuenta donde está instalado el programa, que no es la que lo recibe: así «Responder» escribe a la persona.
// Si algún día fueran la misma, Gmail no respetaría la dirección de respuesta. Los botones funcionan en los dos casos.
function correo(d, filas) {
  var escribir = "mailto:" + encodeURIComponent(d.email).replace("%40", "@") +
    "?subject=" + encodeURIComponent(d.franquicia ? "Información sobre la franquicia " + d.franquicia : "Tu mensaje a Compara Franquicias");
  var telefono = d.telefono.replace(/[^\d+]/g, "");
  return '<div style="font:16px/1.5 Arial,sans-serif;color:#0f172a"><table style="border-collapse:collapse;font:16px/1.5 Arial,sans-serif">' +
    filas.map(function (f) {
      var v = html(f[1]).replace(/\n/g, "<br>");
      if (f[0] === "Franquicia") v = "<strong>" + v + "</strong>";
      if (f[0] === "Ficha") v = '<a href="' + v + '">Ver la ficha en la web</a>';
      if (f[0] === "Enviado desde") v = '<a href="' + v + '" style="word-break:break-all">' + v + "</a>";
      return '<tr><td style="padding:5px 18px 5px 0;color:#5b6b82;vertical-align:top">' + f[0] + '</td><td style="padding:5px 0">' + v + "</td></tr>";
    }).join("") + '</table><p style="margin:20px 0">' + boton(escribir, "Escribir a " + d.nombre) + (telefono ? boton("tel:" + telefono, "Llamar") : "") +
    '</p><p style="font-size:14px;color:#5b6b82">Para contestar, usa el botón o pulsa «Responder»: los dos escriben a esta persona. Ha aceptado la política de privacidad.</p></div>';
}

function boton(destino, texto) {
  return '<a href="' + html(destino) + '" style="display:inline-block;margin:0 10px 10px 0;padding:11px 20px;border-radius:8px;background:#1d4ed8;color:#ffffff;font-weight:bold;text-decoration:none">' + html(texto) + "</a>";
}

function quedaHueco() {
  var memoria = CacheService.getScriptCache(), clave = "enviados-" + Utilities.formatDate(new Date(), "Europe/Madrid", "yyyyMMddHH");
  var n = Number(memoria.get(clave) || 0);
  if (n >= TOPE_POR_HORA || MailApp.getRemainingDailyQuota() < 1) return false;
  memoria.put(clave, String(n + 1), 3600);
  return true;
}

function limpio(v, largo) {
  var t = String(v === undefined || v === null ? "" : v).replace(/\r\n?/g, "\n").replace(/[\u0000-\u0009\u000b-\u001f\u007f]/g, " ").trim();
  return t.length > largo ? t.slice(0, largo) + " […]" : t;
}

function html(t) {
  return String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function pagina(ok) {
  var texto = ok ? "Hemos recibido tus datos. Te contactaremos pronto." : "No hemos podido enviar el formulario. Escríbenos a " + DESTINO + ".";
  return HtmlService.createHtmlOutput('<div style="font:18px/1.6 Arial,sans-serif;max-width:34em;margin:15vh auto;padding:0 1em"><p>' + texto +
    '</p><p><a href="' + WEB + '" target="_top">Volver a Compara Franquicias</a></p></div>').setTitle("Compara Franquicias");
}
