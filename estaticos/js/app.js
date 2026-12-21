/* Compara Franquicias: interacción del sitio, sin dependencias. */
(function () {
  "use strict";

  var CFG = {};
  try { CFG = JSON.parse(document.getElementById("fex-config").textContent); } catch (e) { CFG = {}; }
  var BASE = CFG.base || "";
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };
  var almacen = {
    leer: function (k, d) { try { var v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
    guardar: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* sin almacenamiento */ } }
  };

  function norm(t) { return String(t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); }
  function esc(t) { return String(t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function miles(n) { var s = String(Math.round(Math.abs(n))).replace(/\B(?=(\d{3})+(?!\d))/g, "."); return (n < 0 ? "−" : "") + s; }
  function euros(n) { return miles(n) + " €"; }
  function pct(n) { return (n < 0 ? "−" : "") + Math.abs(n).toFixed(1).replace(".", ",") + " %"; }
  function cambio(el) { el.dispatchEvent(new Event("change", { bubbles: true })); }

  var toastT;
  function toast(msg) {
    var t = $("#toast"); if (!t) return;
    t.textContent = msg; t.hidden = false;
    clearTimeout(toastT); toastT = setTimeout(function () { t.hidden = true; }, 2600);
  }

  /* ── Tema de color ──────────────────────────────────────────────── */
  function initTema() {
    var btn = $("[data-tema]"); if (!btn) return;
    var txt = $("[data-tema-texto]", btn);
    var orden = ["", "light", "dark"], nombres = { "": "Tema automático", light: "Tema claro", dark: "Tema oscuro" };
    function pintar() { if (txt) txt.textContent = nombres[document.documentElement.getAttribute("data-theme") || ""]; }
    btn.addEventListener("click", function () {
      var actual = document.documentElement.getAttribute("data-theme") || "";
      var sig = orden[(orden.indexOf(actual) + 1) % orden.length];
      if (sig) document.documentElement.setAttribute("data-theme", sig); else document.documentElement.removeAttribute("data-theme");
      try { if (sig) localStorage.setItem("fex-tema", sig); else localStorage.removeItem("fex-tema"); } catch (e) { /* nada */ }
      pintar();
    });
    pintar();
  }

  /* ── Navegación y búsqueda ──────────────────────────────────────── */
  function initNav() {
    var nav = $("#nav"), toggle = $(".nav-toggle"), botones = $$(".nav-boton");
    var bBtn = $("[data-abrir-busqueda]"), caja = $("#busqueda");
    function cerrarTodos(excepto) { botones.forEach(function (b) { if (b !== excepto) b.setAttribute("aria-expanded", "false"); }); }
    function abrirMenu() {
      var cab = $("#cabecera");
      nav.style.setProperty("--nav-top", Math.max(0, cab.getBoundingClientRect().bottom) + "px");
      nav.classList.add("abierta"); toggle.setAttribute("aria-expanded", "true"); toggle.setAttribute("aria-label", "Cerrar menú");
      document.body.classList.add("menu-abierto");
    }
    function cerrarMenu() {
      if (!nav || !toggle) return;
      nav.classList.remove("abierta"); toggle.setAttribute("aria-expanded", "false"); toggle.setAttribute("aria-label", "Abrir menú");
      document.body.classList.remove("menu-abierto");
    }
    function cerrarBusqueda() { if (caja && !caja.hidden) { caja.hidden = true; bBtn.setAttribute("aria-expanded", "false"); } }
    botones.forEach(function (b) {
      b.addEventListener("click", function (e) {
        e.stopPropagation();
        var abierto = b.getAttribute("aria-expanded") === "true";
        cerrarTodos(b); b.setAttribute("aria-expanded", abierto ? "false" : "true");
      });
    });
    document.addEventListener("click", function (e) { if (!e.target.closest(".nav-item")) cerrarTodos(); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") { cerrarTodos(); cerrarMenu(); cerrarBusqueda(); } });
    if (toggle && nav) toggle.addEventListener("click", function () { if (nav.classList.contains("abierta")) cerrarMenu(); else abrirMenu(); });
    if (bBtn && caja) bBtn.addEventListener("click", function () {
      caja.hidden = !caja.hidden; bBtn.setAttribute("aria-expanded", String(!caja.hidden));
      if (!caja.hidden) { var q = $("#busqueda-q"); if (q) q.focus(); }
    });
  }

  /* ── Selects dependientes sector → subsector ────────────────────── */
  function initSelects() {
    var sectores = CFG.sectores || [];
    $$("select[data-sector-select]").forEach(function (sel) {
      var form = sel.form || document;
      var sub = $("select[data-subsector-select]", form);
      if (!sub) return;
      var texto = sub.options[0] ? sub.options[0].textContent : "Todos";
      function rellenar() {
        var previo = sub.value;
        var s = sectores.filter(function (x) { return x.id === sel.value; })[0];
        sub.innerHTML = "";
        var o = document.createElement("option"); o.value = ""; o.textContent = texto; sub.appendChild(o);
        if (s) s.subs.forEach(function (x) { var op = document.createElement("option"); op.value = x.s; op.textContent = x.n; sub.appendChild(op); });
        sub.disabled = !s;
        if (previo && s && s.subs.some(function (x) { return x.s === previo; })) sub.value = previo;
      }
      sel.addEventListener("change", rellenar);
      rellenar();
    });
  }

  function initBuscadorHero() {
    $$("form[data-buscador]").forEach(function (f) {
      f.addEventListener("submit", function (e) {
        e.preventDefault();
        var sector = f.elements.sector.value, sub = f.elements.subsector.value, inv = f.elements.inversion.value;
        var s = (CFG.sectores || []).filter(function (x) { return x.id === sector; })[0];
        var q = new URLSearchParams();
        if (sub) q.set("subsector", sub);
        if (inv) q.set("inversion", inv);
        var destino = s ? s.url : f.getAttribute("action");
        location.href = destino + (q.toString() ? "?" + q.toString() : "");
      });
    });
  }

  /* ── Listados filtrables ────────────────────────────────────────── */
  function initListados() {
    $$("[data-listado]").forEach(function (cont) {
      var form = $("[data-filtros]", cont), rejilla = $("[data-rejilla]", cont);
      var conteo = $("[data-conteo]", cont), vacio = $("[data-vacio]", cont);
      var tarjetas = $$(".tarjeta", rejilla);
      tarjetas.forEach(function (t, i) { t.setAttribute("data-orden", i); });
      var limpiar = $$("[data-limpiar]", cont);
      var chips = $$("[data-chip-sub]", cont.parentNode);
      var el = form.elements;
      var fijo = el.sector && el.sector.type === "hidden";
      var params = new URLSearchParams(location.search);
      ["sector", "subsector", "inversion", "perfil", "q", "orden"].forEach(function (k) {
        var v = params.get(k), campo = el[k];
        if (!campo || v === null || campo.type === "hidden") return;
        campo.value = v;
        if (k === "sector") cambio(campo);
      });
      if (!el.orden.value) el.orden.value = "relevancia";

      function rango(v) { if (!v) return null; var p = v.split("-"); return [parseFloat(p[0]) || 0, p[1] ? parseFloat(p[1]) : Infinity]; }
      /* Las marcas que no publican un dato llevan el atributo vacío y van al final al ordenar */
      function numero(v, defecto) { return v === "" || v === undefined ? defecto : +v; }
      function porOrden(a, b) { return a.dataset.orden - b.dataset.orden; }
      var comparadores = {
        "inversion-asc": function (a, b) { return numero(a.dataset.inversion, Infinity) - numero(b.dataset.inversion, Infinity) || porOrden(a, b); },
        "inversion-desc": function (a, b) { return numero(b.dataset.inversion, -Infinity) - numero(a.dataset.inversion, -Infinity) || porOrden(a, b); },
        "establecimientos": function (a, b) { return numero(b.dataset.establecimientos, -1) - numero(a.dataset.establecimientos, -1) || porOrden(a, b); },
        "nombre": function (a, b) { return a.dataset.nombre.localeCompare(b.dataset.nombre, "es"); }
      };
      function aplicar(actualizarUrl) {
        var sector = fijo || !el.sector ? "" : el.sector.value;
        var sub = el.subsector ? el.subsector.value : "";
        var r = rango(el.inversion.value), perfil = el.perfil.value;
        var qTexto = el.q.value.trim(), q = norm(qTexto), orden = el.orden.value;
        var n = 0;
        tarjetas.forEach(function (t) {
          var d = t.dataset, inv = numero(d.inversion, NaN);
          var ok = (!sector || d.sector === sector) && (!sub || d.subsector === sub) &&
            (!r || (!isNaN(inv) && (inv > r[0] || r[0] === 0) && inv <= r[1])) &&
            (!perfil || d.perfiles.split(" ").indexOf(perfil) > -1) && (!q || norm(d.nombre).indexOf(q) > -1);
          t.hidden = !ok; if (ok) n++;
        });
        var cmp = comparadores[orden] || function (a, b) { return a.dataset.orden - b.dataset.orden; };
        tarjetas.slice().sort(cmp).forEach(function (t) { rejilla.appendChild(t); });
        conteo.innerHTML = "<strong>" + n + "</strong> " + (n === 1 ? "franquicia" : "franquicias");
        vacio.hidden = n > 0; rejilla.hidden = n === 0;
        var activos = Boolean(sector || sub || r || perfil || q);
        limpiar.forEach(function (b) { if (!b.closest("[data-vacio]")) b.hidden = !activos; });
        chips.forEach(function (c) { c.setAttribute("aria-pressed", String(c.dataset.chipSub === sub && sub !== "")); });
        if (actualizarUrl && history.replaceState) {
          var p = new URLSearchParams();
          if (sector) p.set("sector", sector);
          if (sub) p.set("subsector", sub);
          if (el.inversion.value) p.set("inversion", el.inversion.value);
          if (perfil) p.set("perfil", perfil);
          if (qTexto) p.set("q", qTexto);
          if (orden && orden !== "relevancia") p.set("orden", orden);
          history.replaceState(null, "", location.pathname + (p.toString() ? "?" + p.toString() : ""));
        }
      }
      form.addEventListener("change", function () { aplicar(true); });
      form.addEventListener("input", function (e) { if (e.target.name === "q") aplicar(true); });
      form.addEventListener("submit", function (e) { e.preventDefault(); aplicar(true); });
      limpiar.forEach(function (b) {
        b.addEventListener("click", function () {
          ["subsector", "inversion", "perfil", "q"].forEach(function (k) { if (el[k]) el[k].value = ""; });
          if (el.sector && !fijo) { el.sector.value = ""; cambio(el.sector); }
          el.orden.value = "relevancia";
          aplicar(true);
        });
      });
      chips.forEach(function (c) {
        c.addEventListener("click", function () {
          el.subsector.value = el.subsector.value === c.dataset.chipSub ? "" : c.dataset.chipSub;
          aplicar(true);
        });
      });
      aplicar(false);
    });
  }

  /* ── Selección para comparar o pedir información ────────────────── */
  var CLAVE_SEL = "fex-seleccion";
  function seleccion() { var s = almacen.leer(CLAVE_SEL, []); return Array.isArray(s) ? s : []; }
  function guardarSeleccion(s) { almacen.guardar(CLAVE_SEL, s); pintarSeleccion(); }
  function pintarSeleccion() {
    var s = seleccion();
    $$("[data-add]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(s.some(function (x) { return x.slug === b.dataset.add; })));
    });
    var bandeja = $("#bandeja"); if (!bandeja) return;
    bandeja.hidden = s.length === 0;
    document.body.classList.toggle("con-bandeja", s.length > 0);
    $("[data-bandeja-n]").textContent = s.length;
    $("[data-bandeja-label]").textContent = s.length === 1 ? "seleccionada" : "seleccionadas";
    var lista = $("[data-bandeja-lista]"); lista.innerHTML = "";
    s.forEach(function (x) {
      var li = document.createElement("li"); li.textContent = x.nombre;
      var q = document.createElement("button"); q.type = "button"; q.setAttribute("aria-label", "Quitar " + x.nombre); q.textContent = "×";
      q.addEventListener("click", function () { guardarSeleccion(seleccion().filter(function (y) { return y.slug !== x.slug; })); });
      li.appendChild(q); lista.appendChild(li);
    });
    var comp = $("[data-bandeja-comparar]");
    if (comp) comp.href = BASE + "/comparador/?f=" + s.slice(0, 3).map(function (x) { return x.slug; }).join(",");
  }
  function initSeleccion() {
    document.addEventListener("click", function (e) {
      var b = e.target.closest("[data-add]"); if (!b) return;
      var s = seleccion(), slug = b.dataset.add, i = -1;
      s.forEach(function (x, j) { if (x.slug === slug) i = j; });
      if (i > -1) { s.splice(i, 1); toast(b.dataset.nombre + " ya no está en tu selección"); }
      else {
        if (s.length >= 12) { toast("Puedes seleccionar hasta 12 franquicias"); return; }
        s.push({ slug: slug, nombre: b.dataset.nombre }); toast(b.dataset.nombre + " añadida a tu selección");
      }
      guardarSeleccion(s);
    });
    var vaciar = $("[data-bandeja-vaciar]");
    if (vaciar) vaciar.addEventListener("click", function () { guardarSeleccion([]); toast("Selección vaciada"); });
    window.addEventListener("storage", function (e) { if (e.key === CLAVE_SEL) pintarSeleccion(); });
    pintarSeleccion();
  }

  /* ── Ventanas modales ───────────────────────────────────────────── */
  function abrirModal(id) {
    var d = document.getElementById(id); if (!d) return null;
    if (typeof d.showModal === "function") { if (!d.open) d.showModal(); } else d.setAttribute("open", "");
    return d;
  }
  function cerrarModal(d) { if (!d) return; if (typeof d.close === "function" && d.open) d.close(); else d.removeAttribute("open"); }
  function initModales() {
    document.addEventListener("click", function (e) {
      var x = e.target.closest("[data-cerrar-modal]");
      if (x) { cerrarModal(x.closest("dialog")); return; }
      var p = e.target.closest("[data-plan]");
      if (p) { var s = $("[data-plan-select]"); if (s) s.value = p.dataset.plan; }
    });
    $$("dialog.modal").forEach(function (d) { d.addEventListener("click", function (e) { if (e.target === d) cerrarModal(d); }); });
  }

  /* ── Formularios ────────────────────────────────────────────────── */
  var MENSAJES = {
    newsletter: ["Suscripción confirmada", "Recibirás la próxima newsletter en tu correo."],
    opinion: ["Opinión recibida", "La revisaremos antes de publicarla."],
    sector: ["Te mantendremos informado", "Recibirás las marcas del sector que encajen contigo."],
    provincia: ["Aviso activado", "Te escribiremos cuando haya nuevas franquicias en tu zona."],
    anunciante: ["Mensaje enviado", "Te responderemos en 24 horas laborables."],
    registro: ["Registro recibido", "Te llamaremos para completar la ficha de tu franquicia."],
    contacto: ["Mensaje enviado", "Te responderemos lo antes posible."]
  };
  function etiqueta(el) {
    var l = el.id && document.querySelector('label[for="' + el.id + '"]');
    return l ? l.textContent.replace(/\(.*?\)/g, "").trim() : el.name;
  }
  function mensajeError(el) {
    if (el.type === "checkbox") return "Necesitamos que aceptes la política de privacidad para enviar el formulario.";
    if (el.validity.valueMissing) return "Completa el campo «" + etiqueta(el) + "».";
    if (el.validity.typeMismatch && el.type === "email") return "Revisa el email: parece incompleto.";
    if (el.validity.typeMismatch && el.type === "url") return "Escribe la web completa, empezando por https://";
    if (el.validity.patternMismatch) return "Revisa el teléfono: escribe al menos 9 cifras.";
    return "Revisa el campo «" + etiqueta(el) + "».";
  }
  /* modo: "enviado" (servicio de formularios), "correo" (se abrió el correo del visitante) o "demo" */
  function exito(f, tipo, modo) {
    var m = MENSAJES[tipo] || MENSAJES.contacto, email = esc(CFG.email || "");
    var div = document.createElement("div");
    div.className = "form-exito"; div.setAttribute("role", "status"); div.setAttribute("tabindex", "-1");
    if (modo === "correo") {
      div.innerHTML = "<strong>Tu mensaje está listo en tu correo</strong><p>Hemos abierto tu programa de correo con el mensaje preparado para " +
        '<a href="mailto:' + email + '">' + email + "</a>. Revísalo y pulsa Enviar para que nos llegue.</p>" +
        '<p class="nota">Si no se ha abierto ningún programa de correo, escríbenos directamente a esa dirección.</p>';
    } else {
      div.innerHTML = "<strong>" + m[0] + "</strong><p>" + m[1] + "</p>" +
        (modo === "enviado" ? "" : '<p class="nota">Modo demostración: este formulario aún no está conectado, así que no se ha enviado nada.</p>');
      f.reset();
    }
    f.hidden = true; f.parentNode.insertBefore(div, f.nextSibling); div.focus();
  }

  /* Sin servicio de formularios: se abre el correo del visitante con el mensaje ya escrito */
  var ASUNTOS = {
    newsletter: "Alta en la newsletter", opinion: "Opinión sobre una franquicia", sector: "Quiero información de franquicias",
    provincia: "Avisadme de franquicias en mi zona", anunciante: "Quiero anunciar mi franquicia",
    registro: "Ficha de mi franquicia", contacto: "Consulta desde la web"
  };
  function abrirCorreo(f, tipo) {
    var lineas = [], intereses = [];
    $$("input, select, textarea", f).forEach(function (el) {
      if (!el.name || el.type === "hidden" || el.name === "privacidad") return;
      if (el.type === "checkbox" || el.type === "radio") {
        if (!el.checked) return;
        if (el.name === "subsectores") intereses.push(el.value); else lineas.push(etiqueta(el));
        return;
      }
      var v = el.tagName === "SELECT" ? (el.value ? el.options[el.selectedIndex].text : "") : el.value.trim();
      if (v) lineas.push(etiqueta(el) + ": " + v);
    });
    if (intereses.length) lineas.push("Me interesa: " + intereses.join(", "));
    var h1 = $("h1"), titulo = h1 ? h1.textContent.trim() : document.title;
    var asunto = ASUNTOS[tipo] || ASUNTOS.contacto;
    if (tipo === "contacto" && f.elements.asunto) asunto = f.elements.asunto.value;
    else if (tipo === "registro" && f.elements.marca && f.elements.marca.value) asunto += ": " + f.elements.marca.value;
    else if (tipo === "sector" || tipo === "provincia" || tipo === "opinion") asunto += ": " + titulo;
    lineas.push("", "Enviado desde: " + location.href.split("?")[0]);
    location.href = "mailto:" + CFG.email + "?subject=" + encodeURIComponent(asunto) + "&body=" + encodeURIComponent(lineas.join("\n"));
  }
  function initForms() {
    document.addEventListener("submit", function (e) {
      var f = e.target.closest("form[data-form]"); if (!f) return;
      e.preventDefault();
      var est = $(".form-estado", f), tipo = f.dataset.form;
      $$("[aria-invalid]", f).forEach(function (el) { el.removeAttribute("aria-invalid"); });
      var invalidos = $$("input, select, textarea", f).filter(function (el) { return !el.disabled && !el.checkValidity(); });
      if (invalidos.length) {
        invalidos.forEach(function (el) { el.setAttribute("aria-invalid", "true"); });
        invalidos[0].focus();
        est.textContent = mensajeError(invalidos[0]); est.className = "form-estado error";
        return;
      }
      var datos = {};
      new FormData(f).forEach(function (v, k) { datos[k] = k in datos ? [].concat(datos[k], v) : v; });
      datos.pagina = location.href; datos.enviado = new Date().toISOString();
      var url = tipo === "newsletter" ? CFG.endpointNewsletter : CFG.endpoint;
      var boton = $("button[type=submit]", f); boton.disabled = true;
      est.textContent = ""; est.className = "form-estado";
      function fin(ok) {
        boton.disabled = false;
        if (ok) exito(f, tipo, url ? "enviado" : "demo");
        else { est.textContent = "No hemos podido enviar el formulario. Revisa tu conexión y vuelve a intentarlo, o escríbenos a " + (CFG.email || "nuestro correo") + "."; est.className = "form-estado error"; }
      }
      if (!url) {
        if (!CFG.demo && CFG.email) { abrirCorreo(f, tipo); boton.disabled = false; exito(f, tipo, "correo"); return; }
        setTimeout(function () { fin(true); }, 350); return;
      }
      fetch(url, { method: "POST", headers: { "Content-Type": "application/json", "Accept": "application/json" }, body: JSON.stringify(datos) })
        .then(function (r) { fin(r.ok); }).catch(function () { fin(false); });
    });
  }

  /* ── Cookies y analítica (GA4 con Consent Mode v2, modo básico) ─── */
  // Por defecto todo está denegado y gtag.js no se carga: nada sale hacia Google Analytics hasta
  // que la persona acepta las cookies analíticas. Si después las retira, se desactiva y se borran.
  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
  window.gtag("consent", "default", { ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied", analytics_storage: "denied" });
  var gaCargado = false, gaActivo = false, colaGA = [];
  function cargarGA() {
    if (!CFG.ga4 || gaActivo) return;
    gaActivo = true;
    window["ga-disable-" + CFG.ga4] = false;
    window.gtag("consent", "update", { analytics_storage: "granted" });
    if (!gaCargado) {
      gaCargado = true;
      window.gtag("js", new Date()); window.gtag("config", CFG.ga4);
      var s = document.createElement("script"); s.async = true;
      s.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(CFG.ga4);
      document.head.appendChild(s);
    }
    colaGA.splice(0).forEach(function (ev) { window.gtag("event", ev[0], ev[1]); });
  }
  function retirarGA() {
    colaGA = [];
    if (!gaActivo) return;
    gaActivo = false;
    window["ga-disable-" + CFG.ga4] = true;
    window.gtag("consent", "update", { analytics_storage: "denied" });
    var dominio = location.hostname.replace(/^www\./, "");
    document.cookie.split(";").forEach(function (c) {
      var n = c.split("=")[0].trim();
      if (n !== "_ga" && n.indexOf("_ga_") !== 0) return;
      ["", "; domain=" + location.hostname, "; domain=." + dominio].forEach(function (d) {
        document.cookie = n + "=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/" + d;
      });
    });
    // Con gtag.js ya cargado se recarga la página, para que no quede ninguna etiqueta activa sin consentimiento
    if (gaCargado) location.reload();
  }
  // Evento de GA4. Mientras la persona no decide, espera en memoria (máx. 20) y solo sale si acepta
  function medir(evento, params) {
    if (!CFG.ga4) return;
    if (gaActivo) { window.gtag("event", evento, params || {}); return; }
    var est = almacen.leer("fex-cookies", null);
    if (est && !est.analitica) return;
    if (colaGA.length < 20) colaGA.push([evento, params || {}]);
  }
  function initCookies() {
    var CLAVE = "fex-cookies", banner = $("#cookies"), dlg = document.getElementById("modal-cookies"), chk = $("#ck-analitica");
    var estado = almacen.leer(CLAVE, null);
    function guardar(analitica) {
      estado = { analitica: analitica, fecha: new Date().toISOString() }; almacen.guardar(CLAVE, estado);
      if (banner) banner.hidden = true;
      if (analitica) cargarGA(); else retirarGA();
    }
    if (estado) { if (estado.analitica) cargarGA(); }
    else if (banner && CFG.ga4) banner.hidden = false;
    function abrirConfig() { if (chk) chk.checked = Boolean(estado && estado.analitica); abrirModal("modal-cookies"); }
    document.addEventListener("click", function (e) {
      var b = e.target.closest("[data-cookies]");
      if (b) {
        var accion = b.dataset.cookies;
        if (accion === "aceptar") guardar(true);
        else if (accion === "rechazar") guardar(false);
        else if (accion === "configurar") abrirConfig();
        else if (accion === "guardar") { guardar(Boolean(chk && chk.checked)); cerrarModal(dlg); toast("Preferencias guardadas"); }
        return;
      }
      if (e.target.closest("[data-config-cookies]")) abrirConfig();
    });
  }

  /* ── Medición de fichas y del asesoramiento (GA4) ───────────────── */
  // view_franchise: visita a una ficha (data-ficha).
  // franchise_interest: primera vez en la página que se usa cada acción de interés de la ficha (data-interes).
  // click_advisory: clic en un enlace al asesoramiento de IA Franquicias (data-asesoria), en fichas y tarjetas.
  // Sin datos personales: solo la franquicia, su sector y el botón pulsado.
  function initMedicion() {
    if (!CFG.ga4) return;
    var ficha = $("[data-ficha]"), usadas = {}, ultimoClic = 0;
    var datosFicha = ficha ? { franchise_slug: ficha.dataset.ficha, franchise_name: ficha.dataset.fichaNombre, franchise_sector: ficha.dataset.fichaSector } : null;
    if (datosFicha) medir("view_franchise", datosFicha);
    document.addEventListener("click", function (e) {
      var a = e.target.closest("[data-asesoria]");
      if (a && Date.now() - ultimoClic > 1500) {   // un doble clic cuenta una vez
        ultimoClic = Date.now();
        var p = { franchise_slug: a.dataset.franquicia, franchise_name: a.dataset.franquiciaNombre, franchise_sector: a.dataset.franquiciaSector,
          button_location: a.dataset.asesoria };
        var mismaPestana = a.target !== "_blank" && e.button === 0 && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey;
        if (mismaPestana && gaActivo) {
          // Si el enlace se abre en esta pestaña, se espera a que salga el evento (como mucho, 0,8 s)
          e.preventDefault();
          var ido = false, ir = function () { if (!ido) { ido = true; location.href = a.href; } };
          p.event_callback = ir; p.event_timeout = 800;
          setTimeout(ir, 900);
        }
        medir("click_advisory", p);
      }
      if (!datosFicha) return;
      var el = e.target.closest("[data-interes]"); if (!el) return;
      var accion = el.dataset.interes;
      if (accion === "comparar" && el.getAttribute("aria-pressed") !== "true") return;   // solo cuenta al añadirla
      if (usadas[accion]) return;
      usadas[accion] = true;
      medir("franchise_interest", { franchise_slug: datosFicha.franchise_slug, franchise_name: datosFicha.franchise_name,
        franchise_sector: datosFicha.franchise_sector, interest_action: accion });
    });
  }

  /* ── Pequeñas utilidades de interfaz ────────────────────────────── */
  function initCarruseles() {
    $$("[data-carrusel]").forEach(function (c) {
      var pista = $("[data-carrusel-pista]", c);
      function paso() { var t = pista.firstElementChild; return t ? t.getBoundingClientRect().width + 16 : 300; }
      $("[data-carrusel-prev]", c).addEventListener("click", function () { pista.scrollBy({ left: -paso() * 2, behavior: "smooth" }); });
      $("[data-carrusel-next]", c).addEventListener("click", function () { pista.scrollBy({ left: paso() * 2, behavior: "smooth" }); });
    });
  }
  function copiarTexto(texto, ok) {
    function plan() {
      var t = document.createElement("textarea"); t.value = texto; t.setAttribute("readonly", ""); t.style.position = "fixed"; t.style.opacity = "0";
      document.body.appendChild(t); t.select();
      try { document.execCommand("copy"); ok(); } catch (e) { toast("No se ha podido copiar: " + texto); }
      t.remove();
    }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(texto).then(ok, plan); else plan();
  }
  function initCopiar() {
    document.addEventListener("click", function (e) {
      var b = e.target.closest("[data-copiar]"); if (!b || !b.dataset.copiar) return;
      copiarTexto(b.dataset.copiar, function () { toast("Enlace copiado"); });
    });
  }
  function initBarraMovil() {
    var barra = $("[data-barra-movil]"), lead = $("#contactar");
    if (!barra || !lead || !("IntersectionObserver" in window)) return;
    new IntersectionObserver(function (es) { barra.classList.toggle("oculta", es[0].isIntersecting); }, { threshold: 0.15 }).observe(lead);
  }

  /* ── Datos de franquicias para las herramientas ─────────────────── */
  var promesaDatos = null;
  function cargarFranquicias() {
    if (!promesaDatos) promesaDatos = fetch(BASE + "/datos/franquicias.json").then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); });
    return promesaDatos;
  }
  var PERFIL_TXT = { autoempleo: "autoempleo", inversor: "inversión", multifranquicia: "multifranquicia" };
  var ICO_CHECK = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>';
  var ICO_MENOS = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 12h12"/></svg>';

  /* ── Asistente ──────────────────────────────────────────────────── */
  function initAsistente() {
    var cont = $("[data-asistente]"); if (!cont) return;
    var form = $("[data-asistente-form]", cont), lista = $("[data-asistente-lista]", cont);
    var resumen = $("[data-asistente-resumen]", cont), acciones = $("[data-asistente-acciones]", cont);
    var plantillas = {};
    $$(".tarjeta", $("#tpl-tarjetas").content).forEach(function (t) { plantillas[t.dataset.slug] = t; });
    var el = form.elements, params = new URLSearchParams(location.search);
    ["inversion", "provincia", "sector", "subsector", "prioridad"].forEach(function (k) {
      var v = params.get(k); if (v === null || !el[k]) return;
      el[k].value = v; if (k === "sector") cambio(el.sector);
      if (k === "prioridad" && !el[k].value) el[k].value = "equilibrio";
    });
    if (params.get("perfil")) { var r = form.querySelector('input[name="perfil"][value="' + params.get("perfil") + '"]'); if (r) r.checked = true; }
    function nombreProv(id) { var o = el.provincia.querySelector('option[value="' + id + '"]'); return o ? o.textContent : id; }

    cargarFranquicias().then(function (F) {
      function calcular() {
        var inv = el.inversion.value, prov = el.provincia.value, sector = el.sector.value, sub = el.subsector.value, prio = el.prioridad.value;
        var perfilEl = form.querySelector('input[name="perfil"]:checked'), perfil = perfilEl ? perfilEl.value : "";
        var min = 0, max = Infinity;
        if (inv) { var p = inv.split("-"); min = parseFloat(p[0]) || 0; max = p[1] ? parseFloat(p[1]) : Infinity; }
        var maxPrio = { inversion: 24, sin_canon: 22, consolidada: 26, sin_local: 22, equilibrio: 18 }[prio] || 18;
        var posible = 50 + (inv ? 12 : 0) + (prov ? 10 : 0) + (perfil ? 14 : 0) + (sector ? 6 : 0) + maxPrio;
        var res = [];
        F.forEach(function (f) {
          /* Un dato que la marca no publica no suma puntos, pero tampoco la descarta */
          var conInv = f.inversion !== null;
          if (conInv && f.inversion > max * 1.1) return;
          if (prov && f.zonas && f.zonas.indexOf("*") === -1 && f.zonas.indexOf(prov) === -1) return;
          if (sector && f.sector !== sector) return;
          if (sub && f.sub !== sub) return;
          var pts = 50, si = [], no = [];
          if (inv) {
            if (!conInv) no.push("No publica la inversión: confírmala con la marca.");
            else if (f.inversion <= max) { pts += 12; si.push("Encaja en tu presupuesto: " + f.inversionTxt.charAt(0).toLowerCase() + f.inversionTxt.slice(1) + "."); }
            else no.push("Supera algo tu presupuesto: " + f.inversionTxt.charAt(0).toLowerCase() + f.inversionTxt.slice(1) + ".");
            if (min && conInv && f.inversion < min * 0.5) pts -= 4;
          }
          if (prov) {
            if (!f.zonas) { pts += 4; no.push("No publica sus zonas: pregunta si tiene hueco en " + nombreProv(prov) + "."); }
            else if (f.zonas.indexOf(prov) > -1) { pts += 10; si.push(nombreProv(prov) + " está entre las zonas que publica la marca."); }
            else { pts += 8; si.push("Según su web, busca franquiciados en toda España."); }
          }
          if (perfil && f.perfiles.length) {
            if (f.perfiles.indexOf(perfil) > -1) { pts += 14; si.push("Orientada al perfil de " + PERFIL_TXT[perfil] + "."); }
            else { pts -= 8; no.push("Más orientada a otro perfil que el de " + PERFIL_TXT[perfil] + "."); }
          }
          if (sector) pts += 6;
          var anios = f.fundacion ? new Date().getFullYear() - f.fundacion : 0;
          var extra = {
            inversion: conInv ? Math.max(0, 24 - f.inversion / 20000) : -4,
            sin_canon: f.canon === null ? -4 : f.canon === 0 ? 22 : Math.max(0, 16 - f.canon / 2500),
            consolidada: Math.min(20, (f.locales || 0) / 15) + Math.min(6, anios / 4),
            sin_local: f.sinLocal ? 22 : -6,
            equilibrio: f.completo * 2
          }[prio] || 0;
          pts += extra;
          if (prio === "inversion" && conInv && !inv) si.push("Inversión publicada: " + f.inversionTxt.charAt(0).toLowerCase() + f.inversionTxt.slice(1) + ".");
          if (prio === "sin_canon") {
            if (f.canon === 0) si.push("No cobra canon de entrada.");
            else if (f.canon !== null) si.push("Canon de entrada: " + euros(f.canon) + ".");
            else no.push("No publica el canon de entrada.");
          }
          if (prio === "consolidada") {
            if (f.locales) si.push("Red publicada: " + f.redTxt.charAt(0).toLowerCase() + f.redTxt.slice(1) + ".");
            if (f.fundacion) si.push("En el mercado desde " + f.fundacion + ".");
            if (!f.locales && !f.fundacion) no.push("No publica el tamaño de su red ni su año de fundación.");
          }
          if (prio === "sin_local") {
            if (f.sinLocal) si.push("Puede empezar sin local (" + f.superficie.charAt(0).toLowerCase() + f.superficie.slice(1) + ").");
            else no.push(f.superficie ? "Necesita local: " + f.superficie.charAt(0).toLowerCase() + f.superficie.slice(1) + "." : "Necesita local.");
          }
          if (prio === "equilibrio") si.push("Publica " + f.completo + " de los 9 datos clave que recogemos en cada ficha.");
          res.push({ f: f, pts: pts, si: si, no: no });
        });
        res.sort(function (a, b) { return b.pts - a.pts; });
        var top = res.slice(0, 6);
        lista.innerHTML = "";
        top.forEach(function (r) {
          var encaje = Math.max(35, Math.min(99, Math.round(r.pts / posible * 100)));
          var li = document.createElement("li"); li.className = "resultado";
          li.appendChild(plantillas[r.f.slug].cloneNode(true));
          var info = document.createElement("div"); info.className = "resultado-info";
          info.innerHTML = '<p class="encaje"><span class="encaje-num">' + encaje + ' %</span><span>de encaje</span></p>' +
            '<div class="encaje-barra" aria-hidden="true"><span style="--v:' + encaje + '"></span></div>' +
            '<ul class="motivos">' + r.si.map(function (t) { return "<li>" + ICO_CHECK + "<span>" + esc(t) + "</span></li>"; }).join("") +
            r.no.map(function (t) { return '<li class="contra">' + ICO_MENOS + "<span>" + esc(t) + "</span></li>"; }).join("") + "</ul>";
          li.appendChild(info); lista.appendChild(li);
        });
        resumen.innerHTML = res.length
          ? "<p><strong>" + res.length + (res.length === 1 ? " franquicia encaja" : " franquicias encajan") + "</strong> con tus respuestas." + (res.length > top.length ? " Te mostramos las " + top.length + " con más encaje." : "") + "</p>"
          : "<p><strong>Ninguna franquicia cumple todos los criterios.</strong> Prueba con otra provincia, otro sector o un rango de inversión mayor.</p>";
        acciones.hidden = top.length < 2;
        var tres = top.slice(0, 3);
        $("[data-asistente-comparar]", cont).href = BASE + "/comparador/?f=" + tres.map(function (r) { return r.f.slug; }).join(",");
        if (history.replaceState) {
          var q = new URLSearchParams();
          ["inversion", "provincia", "sector", "subsector", "prioridad"].forEach(function (k) { if (el[k].value && !(k === "prioridad" && el[k].value === "equilibrio")) q.set(k, el[k].value); });
          if (perfil) q.set("perfil", perfil);
          history.replaceState(null, "", location.pathname + (q.toString() ? "?" + q.toString() : ""));
        }
        pintarSeleccion();
      }
      form.addEventListener("change", calcular);
      calcular();
    }).catch(function () { resumen.innerHTML = "<p>No se han podido cargar los datos del directorio. Recarga la página para intentarlo de nuevo.</p>"; });
  }

  /* ── Comparador ─────────────────────────────────────────────────── */
  function initComparador() {
    var cont = $("[data-comparador]"); if (!cont) return;
    var tabla = $("[data-comp-tabla]", cont), add = $("[data-comp-add]", cont), nota = $("[data-comp-nota]", cont);
    cargarFranquicias().then(function (F) {
      var por = {}; F.forEach(function (f) { por[f.slug] = f; });
      var lista = (new URLSearchParams(location.search).get("f") || "").split(",").filter(function (s) { return por[s]; });
      if (!lista.length) lista = seleccion().map(function (x) { return x.slug; }).filter(function (s) { return por[s]; });
      var ejemplo = false;
      if (!lista.length) {
        lista = F.slice().sort(function (a, b) { return b.completo - a.completo || a.nombre.localeCompare(b.nombre, "es"); })
          .slice(0, 3).map(function (f) { return f.slug; });
        ejemplo = true;
      }
      lista = lista.slice(0, 3);
      var NO_PUB = /^No publicad[oa]$/;
      var FILAS = [
        ["Sector", function (f) { return f.sectorNombre; }],
        ["Subsector", function (f) { return f.subsector; }],
        ["Inversión", function (f) { return f.inversionTxt; }, function (f) { return f.inversion; }, "min"],
        ["Canon de entrada", function (f) { return f.canonTxt; }, function (f) { return f.canon; }, "min"],
        ["Royalty", function (f) { return f.royaltyTxt; }, function (f) { return f.royaltyNum; }, "min"],
        ["Canon de publicidad", function (f) { return f.publicidadTxt; }],
        ["Duración del contrato", function (f) { return f.duracionTxt; }],
        ["Superficie del local", function (f) { return f.superficieTxt; }],
        ["Población mínima", function (f) { return f.poblacionTxt; }],
        ["Red", function (f) { return f.redTxt; }, function (f) { return f.locales; }, "max"],
        ["Año de fundación", function (f) { return f.fundacion ? String(f.fundacion) : "No publicado"; }],
        ["País de origen", function (f) { return f.pais || "No publicado"; }],
        ["Orientación", function (f) {
          if (!f.perfiles.length) return "Sin clasificar";
          var t = f.perfiles.map(function (p) { return PERFIL_TXT[p]; }).join(", ");
          return t.charAt(0).toUpperCase() + t.slice(1);
        }],
        ["Fuente", function (f) { return f.web ? '<a href="' + esc(f.web) + '" target="_blank" rel="noopener">Web oficial</a><br><small>Consultada el ' + esc(f.consultado) + "</small>" : "No publicado"; }, null, null, true]
      ];
      function pintar() {
        var fs = lista.map(function (s) { return por[s]; });
        var h = '<caption class="sr">Comparativa de franquicias</caption><thead><tr><th scope="col">Dato</th>';
        fs.forEach(function (f) {
          h += '<th scope="col"><div class="comp-col"><span class="comp-logo" style="--c:' + f.color + '" aria-hidden="true">' + esc(f.iniciales) + "</span>" +
            '<a href="' + f.url + '">' + esc(f.nombre) + '</a><button class="btn-texto" type="button" data-quitar="' + f.slug + '">Quitar</button></div></th>';
        });
        for (var i = fs.length; i < 3; i++) h += '<th scope="col" class="comp-vacia">Añade una marca</th>';
        h += "</tr></thead><tbody>";
        FILAS.forEach(function (fila) {
          /* «Mejor» solo entre las marcas que publican el dato, y solo si una destaca */
          var mejor = null;
          if (fila[2] && fs.length > 1) {
            var vals = fs.map(fila[2]).filter(function (v) { return v !== null && v !== undefined; });
            if (vals.length > 1) {
              var obj = fila[3] === "min" ? Math.min.apply(null, vals) : Math.max.apply(null, vals);
              if (vals.filter(function (v) { return v === obj; }).length === 1) mejor = obj;
            }
          }
          h += '<tr><th scope="row">' + fila[0] + "</th>";
          fs.forEach(function (f) {
            var txt = fila[1](f);
            var marca = mejor !== null && fila[2](f) === mejor ? ' <span class="mejor">Mejor</span>' : "";
            var celda = fila[4] ? txt : esc(txt);
            h += (NO_PUB.test(txt) ? '<td class="no-pub">' : "<td>") + celda + marca + "</td>";
          });
          for (var j = fs.length; j < 3; j++) h += "<td></td>";
          h += "</tr>";
        });
        tabla.innerHTML = h + "</tbody>";
        nota.textContent = ejemplo ? "Ejemplo con tres de las marcas que más datos publican. Añade las que te interesen." : "";
        $$("[data-quitar]", tabla).forEach(function (b) {
          b.addEventListener("click", function () { lista = lista.filter(function (s) { return s !== b.dataset.quitar; }); ejemplo = false; actualizar(); });
        });
      }
      function actualizar() {
        if (history.replaceState) history.replaceState(null, "", location.pathname + (lista.length ? "?f=" + lista.join(",") : ""));
        pintar();
      }
      add.addEventListener("change", function () {
        var s = add.value; add.value = "";
        if (!s || lista.indexOf(s) > -1) return;
        if (ejemplo) { lista = []; ejemplo = false; }
        if (lista.length >= 3) { toast("Puedes comparar hasta tres marcas. Quita una para añadir otra."); return; }
        lista.push(s); actualizar();
      });
      pintar();
    }).catch(function () { nota.textContent = "No se han podido cargar los datos. Recarga la página."; });
  }

  /* ── Calculadora de rentabilidad ────────────────────────────────── */
  var COSTE_PRODUCTO = {
    hosteleria: 30, alimentacion: 72, panaderias: 32, estetica: 15, gimnasios: 5, educacion: 6, lavanderias: 12,
    servicios: 10, salud: 12, opticas: 40, "energias-renovables": 60, informatica: 35, telefonia: 30, ropa: 55,
    "moda-infantil": 55, "calzado-y-complementos": 52, perfumes: 50, papeleria: 55, vending: 55,
    "servicios-financieros": 0, "agencias-de-viaje": 15, automovil: 12, ecologicas: 60, inmobiliarias: 0,
    consultoria: 0, "tiendas-especializadas": 55, decoracion: 55, transporte: 20, "administracion-de-fincas": 0
  };
  function initCalculadora() {
    var cont = $("[data-calculadora]"); if (!cont) return;
    var form = $("[data-calc-form]", cont), el = form.elements;
    function v(n) { var x = parseFloat(el[n].value); return isFinite(x) ? x : 0; }
    function fijar(n, x) { el[n].value = Math.round(x * 10) / 10; }
    function poner(clave, texto, negativo) {
      var dd = $('[data-r="' + clave + '"]', cont); dd.textContent = texto; dd.classList.toggle("negativo", Boolean(negativo));
    }
    function pasoBonito(x) { var e = Math.pow(10, Math.floor(Math.log10(x))), f = x / e; return (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * e; }
    function grafico(inv, ben, recupera) {
      var W = 640, H = 300, m = { t: 22, r: 22, b: 36, l: 86 }, meses = 60, serie = [];
      for (var i = 0; i <= meses; i++) serie.push(-inv + ben * i);
      var lo = Math.min(0, Math.min.apply(null, serie)), hi = Math.max(0, Math.max.apply(null, serie));
      if (hi === lo) hi = lo + 1000;
      var paso = pasoBonito((hi - lo) / 5), y0 = Math.floor(lo / paso) * paso, y1 = Math.ceil(hi / paso) * paso;
      function X(x) { return m.l + x / meses * (W - m.l - m.r); }
      function Y(y) { return m.t + (y1 - y) / (y1 - y0) * (H - m.t - m.b); }
      var s = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Caja acumulada mes a mes: empieza en ' + euros(-inv) + " y termina en " + euros(serie[meses]) + ' a los 60 meses">';
      for (var t = y0; t <= y1 + paso / 2; t += paso) {
        s += '<line class="g-rejilla" x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + Y(t).toFixed(1) + '" y2="' + Y(t).toFixed(1) + '"/>' +
          '<text class="g-texto" x="' + (m.l - 10) + '" y="' + (Y(t) + 4).toFixed(1) + '" text-anchor="end">' + euros(t) + "</text>";
      }
      [0, 12, 24, 36, 48, 60].forEach(function (mm) { s += '<text class="g-texto" x="' + X(mm).toFixed(1) + '" y="' + (H - 12) + '" text-anchor="middle">' + (mm ? mm + " meses" : "Apertura") + "</text>"; });
      var pts = serie.map(function (y, x) { return X(x).toFixed(1) + "," + Y(y).toFixed(1); });
      var area = "M" + X(0).toFixed(1) + "," + Y(0).toFixed(1) + " L" + pts.join(" L") + " L" + X(meses).toFixed(1) + "," + Y(0).toFixed(1) + " Z";
      var cero = Y(0);
      s += '<defs><clipPath id="g-pos"><rect x="0" y="0" width="' + W + '" height="' + cero.toFixed(1) + '"/></clipPath>' +
        '<clipPath id="g-neg"><rect x="0" y="' + cero.toFixed(1) + '" width="' + W + '" height="' + (H - cero).toFixed(1) + '"/></clipPath></defs>';
      s += '<path class="g-area-pos" d="' + area + '" clip-path="url(#g-pos)"/><path class="g-area-neg" d="' + area + '" clip-path="url(#g-neg)"/>';
      s += '<line class="g-cero" x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + cero.toFixed(1) + '" y2="' + cero.toFixed(1) + '"/>';
      s += '<polyline class="g-linea" points="' + pts.join(" ") + '"/>';
      if (isFinite(recupera) && recupera <= meses) {
        var px = X(recupera), etiquetaX = Math.min(Math.max(px, m.l + 90), W - m.r - 90);
        s += '<circle class="g-punto" cx="' + px.toFixed(1) + '" cy="' + cero.toFixed(1) + '" r="6"/>' +
          '<text class="g-etiqueta" x="' + etiquetaX.toFixed(1) + '" y="' + (cero - 14).toFixed(1) + '" text-anchor="middle">Recuperas la inversión en el mes ' + Math.ceil(recupera) + "</text>";
      }
      $("[data-calc-grafico]", cont).innerHTML = s + "</svg>";
    }
    function desglose(filas) {
      var h = '<caption class="sr">Desglose mensual</caption><thead><tr><th scope="col">Concepto</th><th scope="col" class="num">€ al mes</th><th scope="col" class="num">% ventas</th></tr></thead><tbody>';
      var ventas = filas[0][1] || 1;
      filas.forEach(function (f, i) {
        var total = i === filas.length - 1;
        h += '<tr' + (total ? ' class="total"' : "") + '><th scope="row">' + f[0] + '</th><td class="num' + (f[1] < 0 ? " negativo" : "") + '">' + euros(f[1]) + '</td><td class="num">' + pct(f[1] / ventas * 100) + "</td></tr>";
      });
      $("[data-calc-desglose]", cont).innerHTML = h + "</tbody>";
    }
    function calcular() {
      var inv = v("inversion"), ventas = v("ventas");
      var prod = ventas * v("producto") / 100;
      var roy = ventas * v("royalty_pct") / 100 + v("royalty_fijo");
      var pub = ventas * v("publi_pct") / 100 + v("publi_fijo");
      var personal = v("personal"), alquiler = v("alquiler"), otros = v("otros");
      var beneficio = ventas - prod - roy - pub - personal - alquiler - otros;
      var recupera = beneficio > 0 ? inv / beneficio : Infinity;
      var roi = inv > 0 ? beneficio * 12 / inv * 100 : 0;
      var margen = ventas > 0 ? beneficio / ventas * 100 : 0;
      poner("beneficio", euros(beneficio), beneficio < 0);
      poner("payback", isFinite(recupera) ? (recupera < 1 ? "Menos de 1 mes" : Math.ceil(recupera) + " meses") : "No se recupera", !isFinite(recupera));
      poner("roi", pct(roi), roi < 0);
      poner("margen", pct(margen), margen < 0);
      grafico(inv, beneficio, recupera);
      desglose([["Ventas", ventas], ["Coste de producto", -prod], ["Royalty", -roy], ["Canon de publicidad", -pub],
        ["Personal", -personal], ["Alquiler", -alquiler], ["Suministros y otros", -otros], ["Beneficio antes de impuestos", beneficio]]);
      if (history.replaceState) {
        var f = el.franquicia.value;
        history.replaceState(null, "", location.pathname + (f ? "?franquicia=" + encodeURIComponent(f) : ""));
      }
    }
    var notaFuente = $("[data-calc-nota]", cont);
    function lista(xs) { return xs.length > 1 ? xs.slice(0, -1).join(", ") + " y " + xs[xs.length - 1] : xs.join(""); }
    /* Solo se cargan los datos que la marca publica; ventas y costes fijos siguen siendo los tuyos */
    function partirDe(slug) {
      cargarFranquicias().then(function (F) {
        var f = F.filter(function (x) { return x.slug === slug; })[0];
        if (!f) { calcular(); return; }
        var faltan = [];
        if (f.inversion !== null) fijar("inversion", f.inversion); else faltan.push("la inversión");
        if (f.royaltyPct !== null && f.royaltyPct !== undefined) { fijar("royalty_pct", f.royaltyPct); fijar("royalty_fijo", 0); }
        else if (f.royaltyFijo) { fijar("royalty_fijo", f.royaltyFijo); fijar("royalty_pct", 0); }
        else if (f.sinRoyalty) { fijar("royalty_pct", 0); fijar("royalty_fijo", 0); }
        else faltan.push("el importe del royalty");
        if (f.publiPct !== null && f.publiPct !== undefined) { fijar("publi_pct", f.publiPct); fijar("publi_fijo", 0); }
        else if (f.publiFijo) { fijar("publi_fijo", f.publiFijo); fijar("publi_pct", 0); }
        else if (f.sinPublicidad) { fijar("publi_pct", 0); fijar("publi_fijo", 0); }
        else faltan.push("el canon de publicidad");
        fijar("producto", COSTE_PRODUCTO[f.sector] !== undefined ? COSTE_PRODUCTO[f.sector] : 35);
        if (notaFuente) {
          notaFuente.hidden = false;
          notaFuente.textContent = "Cargados los datos que publica " + f.nombre + " en su web" + (f.consultado ? " (consultada el " + f.consultado + ")" : "") + ". " +
            (faltan.length ? "No publica " + lista(faltan) + ": mantenemos tu valor. " : "") +
            "El coste de producto es una media orientativa del sector; las ventas y los costes fijos dependen de tu local.";
        }
        calcular();
        toast("Datos de " + f.nombre + " cargados");
      }).catch(calcular);
    }
    form.addEventListener("input", function (e) { if (e.target.name !== "franquicia") calcular(); });
    el.franquicia.addEventListener("change", function () {
      if (el.franquicia.value) partirDe(el.franquicia.value);
      else { if (notaFuente) notaFuente.hidden = true; calcular(); }
    });
    var inicial = new URLSearchParams(location.search).get("franquicia");
    if (inicial && el.franquicia.querySelector('option[value="' + inicial + '"]')) { el.franquicia.value = inicial; partirDe(inicial); }
    else calcular();
  }

  /* ── Buscador ───────────────────────────────────────────────────── */
  function resaltar(texto, tokens) {
    var n = norm(texto), marcas = [];
    tokens.forEach(function (t) { var i = n.indexOf(t); while (i > -1 && t) { marcas.push([i, i + t.length]); i = n.indexOf(t, i + t.length); } });
    if (!marcas.length || n.length !== texto.length) return esc(texto);
    marcas.sort(function (a, b) { return a[0] - b[0]; });
    var out = "", pos = 0;
    marcas.forEach(function (m) { if (m[0] < pos) return; out += esc(texto.slice(pos, m[0])) + "<mark>" + esc(texto.slice(m[0], m[1])) + "</mark>"; pos = m[1]; });
    return out + esc(texto.slice(pos));
  }
  function initBuscar() {
    var cont = $("[data-buscar]"); if (!cont) return;
    var form = $("[data-buscar-form]", cont), input = form.elements.q, res = $("[data-buscar-res]", cont), datos = null;
    var NOMBRES = { "Franquicia": "Franquicias", "Sector": "Sectores", "Provincia": "Provincias", "Publicación": "Publicaciones", "Página": "Páginas" };
    function buscar() {
      var q = input.value.trim(), tokens = norm(q).split(/\s+/).filter(Boolean);
      if (history.replaceState) history.replaceState(null, "", location.pathname + (q ? "?q=" + encodeURIComponent(q) : ""));
      if (!tokens.length) { res.innerHTML = '<p class="nota">Escribe lo que buscas: una marca, un sector, una provincia o un tema.</p>'; return; }
      var hallados = datos.filter(function (d) { var h = norm(d.n + " " + d.d + " " + d.k); return tokens.every(function (t) { return h.indexOf(t) > -1; }); });
      if (!hallados.length) { res.innerHTML = '<p class="nota">No hay resultados para «' + esc(q) + '». Prueba con otra palabra o explora el <a href="' + BASE + '/franquicias/">directorio</a>.</p>'; return; }
      var grupos = {};
      hallados.forEach(function (d) { (grupos[d.t] = grupos[d.t] || []).push(d); });
      var h = '<p class="nota">' + hallados.length + (hallados.length === 1 ? " resultado" : " resultados") + " para «" + esc(q) + "»</p>";
      Object.keys(NOMBRES).forEach(function (t) {
        if (!grupos[t]) return;
        h += '<div class="res-grupo"><h2>' + NOMBRES[t] + '</h2><ul class="res-lista">' + grupos[t].slice(0, 12).map(function (d) {
          return '<li><a href="' + d.u + '"><strong>' + resaltar(d.n, tokens) + "</strong>" + (d.d ? "<span>" + esc(d.d) + "</span>" : "") + "</a></li>";
        }).join("") + "</ul></div>";
      });
      res.innerHTML = h;
    }
    fetch(BASE + "/datos/buscador.json").then(function (r) { return r.json(); }).then(function (d) {
      datos = d; input.value = new URLSearchParams(location.search).get("q") || ""; buscar(); if (!input.value) input.focus();
    }).catch(function () { res.innerHTML = '<p class="nota">No se ha podido cargar el buscador. Recarga la página.</p>'; });
    form.addEventListener("submit", function (e) { e.preventDefault(); if (datos) buscar(); });
    input.addEventListener("input", function () { if (datos) buscar(); });
  }

  /* ── Rellenar el registro desde «Actualizar la ficha» ───────────── */
  function initRegistro() {
    var f = $('form[data-form="registro"]'), marca = new URLSearchParams(location.search).get("marca");
    if (f && marca && f.elements.marca && !f.elements.marca.value) f.elements.marca.value = marca;
  }

  /* ── Arranque ───────────────────────────────────────────────────── */
  [initTema, initNav, initSelects, initBuscadorHero, initListados, initSeleccion, initModales, initForms, initCookies, initMedicion, initRegistro,
    initCarruseles, initCopiar, initBarraMovil, initAsistente, initComparador, initCalculadora, initBuscar]
    .forEach(function (fn) { try { fn(); } catch (err) { if (window.console) console.error(fn.name, err); } });
})();
