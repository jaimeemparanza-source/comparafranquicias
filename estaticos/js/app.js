/* Compara Franquicias: interacción del sitio, sin dependencias.
   Analítica: Google Analytics 4 con Consent Mode v2. Nada sale hacia Google hasta que el visitante
   acepta las cookies analíticas, y ningún evento lleva datos personales. Eventos: docs/analitica.md */
(function () {
  "use strict";

  var CFG = {};
  try { CFG = JSON.parse(document.getElementById("fex-config").textContent); } catch (e) { CFG = {}; }
  var BASE = CFG.base || "";
  var PAGINA = {};
  try { PAGINA = JSON.parse(document.body.getAttribute("data-pagina") || "{}") || {}; } catch (e) { PAGINA = {}; }
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };
  var almacen = {
    leer: function (k, d) { try { var v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
    guardar: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* sin almacenamiento */ } }
  };
  var SUAVE = !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

  function norm(t) { return String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }
  function esc(t) { return String(t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  /* Logotipo oficial de la marca si lo tenemos; si no, su emblema: el pictograma (pictos.svg, generado por
     build.py) sobre el degradado de su color */
  function emblema(f, tam) {
    if (f.logo) {
      var w = f.logoW | 0 || 1, h = f.logoH | 0 || 1;
      var forma = w > h * 1.3 ? "ancho" : (h > w * 1.3 ? "alto" : "cuadrado");
      /* --r y --nh: la CSS fija el tamaño antes de que cargue la imagen (igual que motor/pictos.py: logo) */
      return '<span class="marca-logo marca-logo--' + forma + (tam ? " marca-logo--" + tam : "") + '"' +
        (f.logoFondo ? ' style="--logo-fondo:' + esc(f.logoFondo) + '"' : "") + ' aria-hidden="true"><img src="' +
        esc(f.logo) + '" alt="" width="' + w + '" height="' + h + '" style="--r:' + (w / h).toFixed(4) + ';--nh:' + h +
        'px" loading="lazy" decoding="async"></span>';
    }
    return '<span class="picto picto--marca' + (tam ? " picto--" + tam : "") + '" style="--em:' + esc(f.tono || f.color || "") + '" aria-hidden="true">' +
      '<svg class="ico" viewBox="0 0 24 24" focusable="false"><use href="' + esc((CFG.pictos || "") + "#p-" + (f.picto || "tienda")) + '"></use></svg></span>';
  }
  function miles(n) { var s = String(Math.round(Math.abs(n))).replace(/\B(?=(\d{3})+(?!\d))/g, "."); return (n < 0 ? "−" : "") + s; }
  function euros(n) { return miles(n) + "\u00a0€"; }
  function pct(n) { return (n < 0 ? "−" : "") + Math.abs(n).toFixed(1).replace(".", ",") + "\u00a0%"; }
  function cambio(el) { el.dispatchEvent(new Event("change", { bubbles: true })); }
  function listaHumana(xs) { return xs.length > 1 ? xs.slice(0, -1).join(", ") + " y " + xs[xs.length - 1] : xs.join(""); }
  function unicos(xs) { return xs.filter(function (x, i) { return xs.indexOf(x) === i; }); }
  function retrasar(fn, ms) {
    var t;
    return function () { var a = arguments; clearTimeout(t); t = setTimeout(function () { fn.apply(null, a); }, ms); };
  }
  function anchoMovil() { return window.matchMedia && window.matchMedia("(max-width: 760px)").matches; }

  var ICO_X = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M6 6l12 12M18 6 6 18"/></svg>';
  var ICO_MAS = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 5v14M5 12h14"/></svg>';
  var ICO_CHECK = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>';
  var ICO_MENOS = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M6 12h12"/></svg>';

  var toastT;
  function toast(msg) {
    var t = $("#toast"); if (!t) return;
    t.textContent = msg; t.hidden = false;
    clearTimeout(toastT); toastT = setTimeout(function () { t.hidden = true; }, 2800);
  }

  /* ── Analítica: GA4 con Consent Mode v2 (modo básico) ───────────── */
  // Por defecto todo está denegado y gtag.js no se carga: nada sale hacia Google Analytics hasta que
  // la persona acepta las cookies analíticas. Si después las retira, se desactiva y se borran.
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
  // Evento de GA4. Mientras la persona no decide, espera en memoria y solo sale si acepta; si rechaza, se descarta.
  // Los de uso de la web (cf_*) ocupan como mucho 20 huecos de la cola, para que siempre quepan los del asesoramiento
  function enviarGA(evento, params) {
    if (!CFG.ga4) return;
    if (gaActivo) { window.gtag("event", evento, params || {}); return; }
    var est = almacen.leer("fex-cookies", null);
    if (est && !est.analitica) return;
    if (colaGA.length < (evento.indexOf("cf_") === 0 ? 20 : 30)) colaGA.push([evento, params || {}]);
  }
  /* Un email, un teléfono o un DNI escritos en un buscador no se miden ni pasan a la URL
     (la URL de cada página llega a GA4 como page_location) */
  function pareceDatoPersonal(t) { return /@/.test(t) || /\d{7,}/.test(String(t).replace(/(\d)[\s.\-]+(?=\d)/g, "$1")); }
  function limpiarTermino(t) {
    t = String(t || "").trim().replace(/\s+/g, " ").toLowerCase();
    if (pareceDatoPersonal(t)) return "(omitido)";
    return t.slice(0, 50);
  }
  function terminoEnUrl(q) { return q && !pareceDatoPersonal(q) ? q : ""; }
  // Evento de uso de la web (buscar, filtrar, comparar…): prefijo cf_ y tipo de página; los datos vacíos no se envían
  function medir(evento, datos) {
    var params = {};
    Object.keys(datos || {}).forEach(function (k) {
      var v = datos[k];
      if (v !== undefined && v !== null && v !== "") params[k] = v;
    });
    if (PAGINA.tipo) params.tipo_pagina = PAGINA.tipo;
    enviarGA("cf_" + evento, params);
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
    var nav = $("#nav"), toggle = $(".nav-toggle"), botones = $$(".nav-boton"), cab = $("#cabecera");
    var bBtn = $("[data-abrir-busqueda]"), caja = $("#busqueda");
    var hover = window.matchMedia ? window.matchMedia("(hover: hover) and (min-width: 1081px)") : null;
    function cerrarTodos(excepto) { botones.forEach(function (b) { if (b !== excepto) b.setAttribute("aria-expanded", "false"); }); }
    function abrirMenu() {
      if (cab) nav.style.setProperty("--nav-top", Math.max(0, cab.getBoundingClientRect().bottom) + "px");
      toggle.setAttribute("aria-expanded", "true"); toggle.setAttribute("aria-label", "Cerrar menú");
      document.body.classList.add("menu-abierto");
      cerrarBusqueda();
    }
    function cerrarMenu() {
      if (!toggle) return;
      toggle.setAttribute("aria-expanded", "false"); toggle.setAttribute("aria-label", "Abrir menú");
      document.body.classList.remove("menu-abierto");
    }
    function cerrarBusqueda() { if (caja && !caja.hidden) { caja.hidden = true; bBtn.setAttribute("aria-expanded", "false"); } }
    botones.forEach(function (b) {
      b.addEventListener("click", function (e) {
        e.stopPropagation();
        var abierto = b.getAttribute("aria-expanded") === "true";
        cerrarTodos(b); b.setAttribute("aria-expanded", abierto ? "false" : "true");
      });
      /* Con ratón, al pasar a otro menú se cierra el que se abrió con un clic */
      var item = b.closest(".nav-item");
      if (item) item.addEventListener("mouseenter", function () { if (hover && hover.matches) cerrarTodos(b); });
    });
    document.addEventListener("click", function (e) { if (!e.target.closest(".nav-item")) cerrarTodos(); });
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape") return;
      var abierto = botones.filter(function (b) { return b.getAttribute("aria-expanded") === "true"; })[0];
      cerrarTodos();
      if (abierto && abierto.closest(".nav-item").contains(document.activeElement)) abierto.focus();
      else if (document.body.classList.contains("menu-abierto")) { cerrarMenu(); toggle.focus(); }
      cerrarBusqueda();
    });
    if (toggle && nav) toggle.addEventListener("click", function () { if (document.body.classList.contains("menu-abierto")) cerrarMenu(); else abrirMenu(); });
    if (hover && hover.addEventListener) hover.addEventListener("change", function () { cerrarMenu(); cerrarTodos(); });
    if (bBtn && caja) bBtn.addEventListener("click", function () {
      caja.hidden = !caja.hidden; bBtn.setAttribute("aria-expanded", String(!caja.hidden));
      if (!caja.hidden) { cerrarMenu(); var q = $("#busqueda-q"); if (q) q.focus(); }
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

  /* ── Buscador de la portada ─────────────────────────────────────── */
  function initBuscadorHero() {
    $$("form[data-buscador]").forEach(function (f) {
      f.addEventListener("submit", function (e) {
        e.preventDefault();
        var el = f.elements;
        var q = el.q ? el.q.value.trim() : "", sector = el.sector ? el.sector.value : "", inv = el.inversion ? el.inversion.value : "";
        var s = (CFG.sectores || []).filter(function (x) { return x.id === sector; })[0];
        var p = new URLSearchParams(), destino = f.getAttribute("action") || BASE + "/franquicias/";
        /* Solo un sector: se va a su página, que tiene su propio listado */
        if (s && !q) destino = s.url;
        else { if (terminoEnUrl(q)) p.set("q", q); if (sector) p.set("sector", sector); }
        if (inv) p.set("inversion", inv);
        medir("buscar", { origen: "portada", termino: limpiarTermino(q), sector: sector, inversion: inv });
        location.href = destino + (p.toString() ? "?" + p.toString() : "");
      });
    });
  }

  /* ── Tarjeta de una marca ───────────────────────────────────────── */
  /* Gemela de motor/ui.py: tarjeta. Los listados largos traen en la página las primeras; las demás, y las del
     asistente, se pintan aquí con /datos/franquicias.json. Si cambia una, hay que cambiar la otra */
  var ICO_DOC = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M6 3h8.5L19 7.5V21H6z"/><path d="M14 3v5h5M9 13h6M9 17h6"/></svg>';
  function dato(v) { return v ? esc(v) : '<span class="no-pub">Sin datos</span>'; }
  function htmlTarjeta(f) {
    var nombre = esc(f.nombre), url = esc(f.url);
    var insignias = [[f.canon === 0, "Sin canon"], [f.sinRoyalty, "Sin royalty"], [f.sinLocal, "Sin local"], [f.inter, "Internacional"]]
      .filter(function (x) { return x[0]; }).slice(0, 3).map(function (x) { return '<span class="insignia">' + x[1] + "</span>"; }).join("");
    var asesoria = CFG.asesoria ? '<a class="btn btn-linea btn-sm" href="' + esc(enlaceConMarcas(CFG.asesoria, [f])) +
      '" target="_blank" rel="sponsored noopener" data-asesoria="tarjeta" data-franquicia="' + esc(f.slug) + '" data-franquicia-nombre="' + nombre +
      '" data-franquicia-sector="' + esc(f.sectorNombre) + '">Asesoramiento<span class="sr"> para invertir en ' + nombre + " (en la web de " +
      esc(CFG.consultora || "") + ", se abre en otra pestaña)</span></a>" : "";
    return '<article class="tarjeta" data-slug="' + esc(f.slug) + '" data-sector="' + esc(f.sector) + '" style="--marca-f:' + esc(f.color) + '">' +
      '<a class="tarjeta-logo" href="' + url + '" tabindex="-1" aria-hidden="true">' + emblema(f, f.logo ? "tarjeta" : "") + "</a>" +
      '<div class="tarjeta-cab"><div class="tarjeta-tit"><h3 class="tarjeta-nombre"><a href="' + url + '">' + nombre + "</a></h3>" +
      '<p class="tarjeta-sub">' + esc(f.subsector) + " · " + esc(f.sectorCorto) + "</p></div></div>" +
      '<p class="tarjeta-lema">' + esc(f.lema) + "</p>" +
      '<dl class="tarjeta-datos"><div><dt>Inversión desde</dt><dd>' + dato(f.inversion === null ? "" : euros(f.inversion)) + "</dd></div>" +
      "<div><dt>Canon</dt><dd>" + dato(f.canonCorto) + "</dd></div><div><dt>Royalty</dt><dd>" + dato(f.royaltyCorto) + "</dd></div></dl>" +
      (insignias ? '<p class="tarjeta-insignias">' + insignias + "</p>" : "") +
      '<p class="tarjeta-linea">' + ICO_DOC + "<span>" + (f.revisado ? "Datos revisados el " + esc(f.revisado) : "Datos orientativos") + "</span></p>" +
      '<div class="tarjeta-acciones"><a class="btn btn-marca btn-sm" href="' + url + '">Ver ficha<span class="sr"> de ' + nombre + "</span></a>" + asesoria +
      '<button type="button" class="btn-add btn-add--tarjeta" data-add="' + esc(f.slug) + '" data-nombre="' + nombre + '" aria-pressed="false">' +
      ICO_MAS.replace('"ico"', '"ico ico-add"') + ICO_CHECK.replace('"ico"', '"ico ico-ok"') +
      '<span class="t-off" aria-hidden="true">Comparar</span><span class="t-on" aria-hidden="true">Añadida</span><span class="sr">Comparar ' +
      nombre + "</span></button></div></article>";
  }
  function crearTarjeta(f) {
    var t = document.createElement("template");
    t.innerHTML = htmlTarjeta(f);
    return t.content.firstChild;
  }
  /* Los mismos datos que lleva en sus atributos data-* una tarjeta pintada por motor/ui.py */
  function datosFiltro(f) {
    var si = function (v) { return v ? "1" : ""; };
    return { slug: f.slug, nombre: f.nombre, sector: f.sector, subsector: f.sub, perfiles: f.perfiles.join(" "), alta: f.alta,
      inversion: f.inversion === null ? "" : f.inversion, establecimientos: f.locales === null ? "" : f.locales,
      sinlocal: si(f.sinLocal), sincanon: si(f.canon === 0), sinroyalty: si(f.sinRoyalty), internacional: si(f.inter),
      texto: norm([f.nombre, f.subsector, f.sectorNombre, f.sectorCorto, f.lema, f.claves].join(" ")) };
  }
  /* Marcas de un listado, en su orden: la regla de data-lista (motor/paginas.py: listado) o los slugs uno a uno */
  function marcasDeLista(F, regla) {
    var orden = function (a, b) { return a.orden - b.orden; }, p = regla.split(":"), por = {};
    if (regla === "todas") return F.slice().sort(orden);
    if (p[0] === "sector") return F.filter(function (f) { return f.sector === p[1]; }).sort(orden);
    if (p[0] === "provincia") {
      return F.filter(function (f) { return !f.zonas || f.zonas.indexOf("*") > -1 || f.zonas.indexOf(p[1]) > -1; })
        .sort(function (a, b) { return (a.zonas ? 0 : 1) - (b.zonas ? 0 : 1) || orden(a, b); });
    }
    F.forEach(function (f) { por[f.slug] = f; });
    return regla.split(" ").map(function (s) { return por[s]; }).filter(Boolean);
  }

  /* ── Listados filtrables ────────────────────────────────────────── */
  var POR_TANDA = 24;
  var CASILLAS = { "sin-local": "sinlocal", "sin-canon": "sincanon", "sin-royalty": "sinroyalty", "internacional": "internacional" };
  var VACIAS = ["de", "del", "la", "las", "el", "los", "y", "e", "en", "para", "con", "un", "una", "a", "o", "que", "por", "franquicia", "franquicias"];
  function palabras(q) { return norm(q).split(/[\s,.;:]+/).filter(function (t) { return t.length > 1 && VACIAS.indexOf(t) === -1; }); }
  /* «cafeterias» también encuentra «cafeteria» */
  function contiene(texto, t) {
    if (texto.indexOf(t) > -1) return true;
    return t.length > 4 && /s$/.test(t) && texto.indexOf(t.replace(/e?s$/, "")) > -1;
  }
  function initListados() {
    $$("[data-listado]").forEach(function (cont) {
      var form = $("[data-filtros]", cont), rejilla = $("[data-rejilla]", cont);
      var conteo = $("[data-conteo]", cont), vacio = $("[data-vacio]", cont), activos = $("[data-activos]", cont);
      var toggle = $("[data-filtros-toggle]", cont), nFiltros = $("[data-filtros-n]", cont);
      var mas = $("[data-mas]", cont), masTexto = $("[data-mas-texto]", cont), masBoton = $("[data-mas-boton]", cont);
      /* Cada marca es una pieza: sus datos para filtrar y ordenar y, si ya está pintada, su tarjeta. Si la página no las
         trae todas, el resto se pide la primera vez que hace falta (al bajar, al filtrar o si la URL ya lleva filtros) */
      var piezas = $$(".tarjeta", rejilla).map(function (t, i) { return { d: t.dataset, el: t, orden: i }; });
      var regla = cont.getAttribute("data-lista"), listo = !regla, espera = null;
      var visibles = piezas, limite = regla ? POR_TANDA : piezas.length;
      var limpiar = $$("[data-limpiar]", cont);
      var chips = $$("[data-chip-sub]", cont.parentNode);
      var el = form.elements;
      var fijo = el.sector && el.sector.type === "hidden";
      var casillas = $$('input[type="checkbox"]', form);
      if (conteo) conteo.setAttribute("tabindex", "-1");

      function valida(sel, v) { return Array.prototype.some.call(sel.options, function (o) { return o.value === v; }); }
      var params = new URLSearchParams(location.search);
      ["sector", "subsector", "inversion", "perfil", "orden"].forEach(function (k) {
        var v = params.get(k), campo = el[k];
        if (!campo || v === null || campo.type === "hidden" || !valida(campo, v)) return;
        campo.value = v;
        if (k === "sector") cambio(campo);
      });
      if (el.q && params.get("q")) el.q.value = params.get("q");
      casillas.forEach(function (c) { c.checked = params.get(c.name) === "1"; });
      if (el.orden && !el.orden.value) el.orden.value = "relevancia";

      function rango(v) { if (!v) return null; var p = v.split("-"); return [parseFloat(p[0]) || 0, p[1] ? parseFloat(p[1]) : Infinity]; }
      /* Las marcas sin un dato llevan el atributo vacío y van al final al ordenar */
      function numero(v, defecto) { return v === "" || v === undefined ? defecto : +v; }
      function porOrden(a, b) { return a.orden - b.orden; }
      function porNumero(k, defecto, signo) {
        return function (a, b) {
          var x = numero(a.d[k], defecto), y = numero(b.d[k], defecto);
          return (x === y ? 0 : (x < y ? -1 : 1) * signo) || porOrden(a, b);
        };
      }
      var comparadores = {
        "recientes": function (a, b) { return (b.d.alta || "").localeCompare(a.d.alta || "") || porOrden(a, b); },
        "inversion-asc": porNumero("inversion", Infinity, 1),
        "inversion-desc": porNumero("inversion", -Infinity, -1),
        "establecimientos": porNumero("establecimientos", -1, -1),
        "nombre": function (a, b) { return a.d.nombre.localeCompare(b.d.nombre, "es"); }
      };
      function estado() {
        return {
          sector: fijo || !el.sector ? "" : el.sector.value,
          subsector: el.subsector ? el.subsector.value : "",
          inversion: el.inversion ? el.inversion.value : "",
          perfil: el.perfil ? el.perfil.value : "",
          q: el.q ? el.q.value.trim() : "",
          orden: el.orden ? el.orden.value : "relevancia",
          casillas: casillas.filter(function (c) { return c.checked; }).map(function (c) { return c.name; })
        };
      }
      function cumple(d, e, tokens, r) {
        var inv = numero(d.inversion, NaN);
        if (e.sector && d.sector !== e.sector) return false;
        if (e.subsector && d.subsector !== e.subsector) return false;
        if (r && (isNaN(inv) || !((inv > r[0] || r[0] === 0) && inv <= r[1]))) return false;
        if (e.perfil && (" " + d.perfiles + " ").indexOf(" " + e.perfil + " ") === -1) return false;
        for (var i = 0; i < e.casillas.length; i++) {
          var c = e.casillas[i];
          if (c === "con-inversion") { if (isNaN(inv)) return false; }
          else if (d[CASILLAS[c]] !== "1") return false;
        }
        var texto = d.texto || norm(d.nombre);
        for (var j = 0; j < tokens.length; j++) if (!contiene(texto, tokens[j])) return false;
        return true;
      }
      function textoOpcion(sel) { return sel && sel.selectedIndex > -1 ? sel.options[sel.selectedIndex].text : ""; }
      function etiquetaCasilla(c) { var s = c.parentNode.querySelector("span"); return s && s.firstChild ? s.firstChild.textContent.trim() : c.name; }
      function pintarActivos(e) {
        var items = [];
        if (e.q) items.push(["q", "«" + e.q + "»"]);
        if (e.sector) items.push(["sector", textoOpcion(el.sector)]);
        if (e.subsector) items.push(["subsector", textoOpcion(el.subsector)]);
        if (e.inversion) items.push(["inversion", textoOpcion(el.inversion)]);
        if (e.perfil) items.push(["perfil", "Perfil: " + textoOpcion(el.perfil)]);
        casillas.forEach(function (c) { if (c.checked) items.push([c.name, etiquetaCasilla(c)]); });
        activos.innerHTML = items.map(function (it) {
          return '<li><button class="activo-chip" type="button" data-quitar-filtro="' + it[0] + '" aria-label="Quitar el filtro ' + esc(it[1]) + '">' +
            esc(it[1]) + ICO_X + "</button></li>";
        }).join("");
        activos.hidden = items.length === 0;
        limpiar.forEach(function (b) { if (!b.closest("[data-vacio]")) b.hidden = items.length === 0; });
        var enPanel = items.filter(function (it) { return it[0] !== "q"; }).length;
        if (nFiltros) { nFiltros.textContent = enPanel; nFiltros.hidden = enPanel === 0; }
        if (toggle) toggle.setAttribute("aria-label", enPanel ? "Filtros, " + enPanel + (enPanel === 1 ? " activo" : " activos") : "Filtros");
      }
      /* Pide las marcas que no vienen en la página */
      function completar() {
        if (!espera) espera = cargarFranquicias().then(function (F) {
          var pintadas = {}, sinTocar = visibles === piezas;
          piezas.forEach(function (p) { pintadas[p.d.slug] = p.el; });
          /* Las que ya se ven siguen delante y en su orden: así la página puede abrir con las que elija */
          var puesto = {}, n = piezas.length;
          piezas.forEach(function (p, i) { puesto[p.d.slug] = i; });
          piezas = marcasDeLista(F, regla).map(function (f, i) {
            return { d: datosFiltro(f), f: f, el: pintadas[f.slug], orden: f.slug in puesto ? puesto[f.slug] : n + i };
          }).sort(function (a, b) { return a.orden - b.orden; });
          if (sinTocar) visibles = piezas;
          listo = true;
        }).catch(function (err) { espera = null; throw err; });
        return espera;
      }
      function ocupado(si) { rejilla.setAttribute("aria-busy", String(si)); cont.classList.toggle("listado--cargando", si); }
      var cuentaPrevia = "";
      function conTodas(fn) {
        if (listo) { fn(); return; }
        ocupado(true);
        completar().then(function () {
          ocupado(false);
          if (cuentaPrevia) { conteo.innerHTML = cuentaPrevia; cuentaPrevia = ""; }
          fn();
        }, function () {
          ocupado(false);
          if (!cuentaPrevia) cuentaPrevia = conteo.innerHTML;
          conteo.textContent = "No se ha podido cargar el listado completo. Comprueba la conexión y vuelve a intentarlo.";
        });
      }
      function elemento(p) { if (!p.el) p.el = crearTarjeta(p.f); return p.el; }
      function pintarMas() {
        if (!mas) return;
        var n = listo ? visibles.length : +cont.getAttribute("data-total"), vistas = Math.min(limite, n);
        mas.hidden = n === 0;
        masTexto.textContent = vistas < n ? "Ves " + miles(vistas) + " de " + miles(n) + " franquicias" : "Has llegado al final de la lista";
        masBoton.hidden = vistas >= n;
      }
      function aplicar(actualizarUrl) {
        var e = estado(), r = rango(e.inversion), tokens = palabras(e.q);
        visibles = piezas.filter(function (p) { return cumple(p.d, e, tokens, r); }).sort(comparadores[e.orden] || porOrden);
        if (regla) limite = POR_TANDA;
        var trozo = document.createDocumentFragment(), n = visibles.length;
        visibles.slice(0, limite).forEach(function (p) { trozo.appendChild(elemento(p)); });
        rejilla.textContent = ""; rejilla.appendChild(trozo);
        marcarElegidas(); pintarMas();
        conteo.innerHTML = "<strong>" + miles(n) + "</strong> " + (n === 1 ? "franquicia" : "franquicias");
        vacio.hidden = n > 0; rejilla.hidden = n === 0;
        pintarActivos(e);
        chips.forEach(function (c) { c.setAttribute("aria-pressed", String(e.subsector !== "" && c.dataset.chipSub === e.subsector)); });
        if (actualizarUrl) escribirUrl(e);
        return n;
      }
      /* El estado va a la URL para poder compartirlo. GA4 cuenta cada cambio de URL como una vista de página:
         lo escrito en el buscador se apunta cuando la persona deja de escribir, y nunca si parece un dato personal */
      function escribirUrl(e) {
        if (!history.replaceState) return;
        var p = new URLSearchParams();
        if (terminoEnUrl(e.q)) p.set("q", e.q);
        if (e.sector) p.set("sector", e.sector);
        if (e.subsector) p.set("subsector", e.subsector);
        if (e.inversion) p.set("inversion", e.inversion);
        if (e.perfil) p.set("perfil", e.perfil);
        e.casillas.forEach(function (c) { p.set(c, "1"); });
        if (e.orden && e.orden !== "relevancia") p.set("orden", e.orden);
        var nueva = location.pathname + (p.toString() ? "?" + p.toString() : "") + location.hash;
        if (nueva !== location.pathname + location.search + location.hash) history.replaceState(history.state, "", nueva);
      }
      var urlRetrasada = retrasar(function () { escribirUrl(estado()); }, 1000);
      var ultimo = null;
      var medirBusqueda = retrasar(function (q, n) {
        if (!q || q === ultimo) return;
        ultimo = q; medir("buscar", { origen: "listado", termino: limpiarTermino(q), resultados: n });
      }, 1500);

      form.addEventListener("change", function (ev) {
        var t = ev.target; if (!t.name || t.name === "q") return;
        /* Solo se miden los cambios que hace el visitante, no los que hace el propio script */
        var suyo = ev.isTrusted !== false, valor = t.type === "checkbox" ? (t.checked ? "1" : "(quitado)") : (t.value || "(quitado)");
        conTodas(function () {
          var n = aplicar(true);
          if (suyo) medir(t.name === "orden" ? "ordenar" : "filtrar", { filtro: t.name, valor: valor, resultados: n });
        });
      });
      form.addEventListener("input", function (ev) {
        if (ev.target.name !== "q") return;
        conTodas(function () { medirBusqueda(el.q.value.trim(), aplicar(false)); });
        urlRetrasada();
      });
      form.addEventListener("submit", function (ev) {
        ev.preventDefault();
        conTodas(function () { var n = aplicar(true); medirBusqueda(el.q ? el.q.value.trim() : "", n); });
        if (anchoMovil() && document.activeElement) document.activeElement.blur();
      });
      activos.addEventListener("click", function (ev) {
        var b = ev.target.closest("[data-quitar-filtro]"); if (!b) return;
        var k = b.getAttribute("data-quitar-filtro"), campo = el[k];
        if (k === "sector") { campo.value = ""; cambio(campo); }
        else if (campo && campo.type === "checkbox") campo.checked = false;
        else if (campo) campo.value = "";
        conTodas(function () {
          var n = aplicar(true);
          medir("filtrar", { filtro: k, valor: "(quitado)", resultados: n });
          ($("button", activos) || conteo).focus();
        });
      });
      limpiar.forEach(function (b) {
        b.addEventListener("click", function () {
          ["subsector", "inversion", "perfil", "q"].forEach(function (k) { if (el[k]) el[k].value = ""; });
          casillas.forEach(function (c) { c.checked = false; });
          if (el.sector && !fijo) { el.sector.value = ""; cambio(el.sector); }
          conTodas(function () {
            var n = aplicar(true);
            medir("filtrar", { filtro: "todos", valor: "(quitado)", resultados: n });
            conteo.focus();
          });
        });
      });
      chips.forEach(function (c) {
        c.addEventListener("click", function () {
          el.subsector.value = el.subsector.value === c.dataset.chipSub ? "" : c.dataset.chipSub;
          var valor = el.subsector.value || "(quitado)";
          conTodas(function () { var n = aplicar(true); medir("filtrar", { filtro: "subsector", valor: valor, resultados: n }); });
        });
      });
      if (toggle) toggle.addEventListener("click", function () {
        var abierto = form.classList.toggle("filtros--abiertos");
        toggle.setAttribute("aria-expanded", String(abierto));
        if (abierto) { var primero = $("select:not([disabled]), input", $("[data-filtros-mas]", form)); if (primero) primero.focus(); }
      });
      if (listo) { aplicar(false); return; }
      /* Listado largo: las primeras ya están pintadas. Con filtros en la URL se piden todas; si no, al acercarse al final */
      var e0 = estado();
      if (e0.q || e0.sector || e0.subsector || e0.inversion || e0.perfil || e0.casillas.length || e0.orden !== "relevancia") conTodas(function () { aplicar(false); });
      else pintarMas();
      masBoton.addEventListener("click", function () {
        conTodas(function () {
          var nuevas = visibles.slice(limite, limite + POR_TANDA), trozo = document.createDocumentFragment();
          nuevas.forEach(function (p) { trozo.appendChild(elemento(p)); });
          rejilla.appendChild(trozo); limite += POR_TANDA;
          marcarElegidas(); pintarMas();
          var a = nuevas.length ? $(".tarjeta-nombre a", nuevas[0].el) : null;
          if (a) a.focus({ preventScroll: true });
        });
      });
      form.addEventListener("focusin", function () { completar().catch(function () { /* se avisa al filtrar */ }); }, { once: true });
      if ("IntersectionObserver" in window) {
        var cerca = new IntersectionObserver(function (es) {
          if (!es.some(function (x) { return x.isIntersecting; })) return;
          cerca.disconnect(); completar().catch(function () { /* se avisa al pulsar */ });
        }, { rootMargin: "900px 0px" });
        cerca.observe(mas);
      }
    });
  }

  /* El enlace al índice de marcas lo abre además de bajar hasta él */
  function initIndice() {
    var indice = $(".az"); if (!indice) return;
    function abrir() { if (location.hash === "#" + indice.id) { indice.open = true; indice.scrollIntoView(); } }
    window.addEventListener("hashchange", abrir); abrir();
  }

  /* ── Selección para comparar ────────────────────────────────────── */
  var CLAVE_SEL = "fex-seleccion", MAX_SEL = 12;
  function seleccion() {
    var s = almacen.leer(CLAVE_SEL, []);
    return Array.isArray(s) ? s.filter(function (x) { return x && x.slug && x.nombre; }) : [];
  }
  function guardarSeleccion(s) { almacen.guardar(CLAVE_SEL, s); pintarSeleccion(); }
  /* Mismos parámetros que motor/ui.py: url_asesoria (docs/integracion-ia-franquicias.md). Con marcas elegidas,
     utm_content lleva sus slugs, franquicia sus nombres y, si es una sola, ficha la URL de su ficha */
  function sectorDe(id) { return (CFG.sectores || []).filter(function (x) { return x.id === id; })[0] || null; }
  function urlFicha(m) {
    var s = m.url ? null : sectorDe(m.sector), ruta = m.url || (s ? s.url + m.slug + "/" : "");
    return ruta ? (CFG.dominio || location.origin) + ruta : "";
  }
  function enlaceConMarcas(href, marcas) {
    var u;
    try { u = new URL(href, location.href); } catch (e) { return href; }
    var p = u.searchParams, fs = marcas.slice(0, 3);
    if (fs.length) {
      p.set("utm_content", fs.map(function (x) { return x.slug; }).join(","));
      p.set("franquicia", fs.map(function (x) { return x.nombre; }).join(", "));
      var ficha = fs.length === 1 ? urlFicha(fs[0]) : "";
      if (ficha) p.set("ficha", ficha); else p.delete("ficha");
    }
    return u.toString();
  }
  /* Enlace al asesoramiento con las marcas elegidas y los datos que lee la medición (click_advisory) */
  function marcarEnlace(a, base, marcas) {
    var fs = marcas.slice(0, 3), sectores = unicos(fs.map(function (x) { return x.sector || ""; }));
    var s = sectores.length === 1 ? sectorDe(sectores[0]) : null;
    a.href = enlaceConMarcas(base, fs);
    var datos = { franquicia: fs.map(function (x) { return x.slug; }).join(","),
      franquiciaNombre: fs.map(function (x) { return x.nombre; }).join(", "), franquiciaSector: s ? s.nombre : "" };
    Object.keys(datos).forEach(function (k) { if (datos[k]) a.dataset[k] = datos[k]; else delete a.dataset[k]; });
  }
  function enlacesConSeleccion(s) {
    $$("a[data-con-seleccion]").forEach(function (a) {
      if (!a.hasAttribute("data-href-base")) a.setAttribute("data-href-base", a.getAttribute("href"));
      marcarEnlace(a, a.getAttribute("data-href-base"), s);
      var fs = s.slice(0, 3);
      /* Se dice qué marcas viajan en el enlace */
      var caja = a.parentNode, nota = caja.nextElementSibling;
      if (!nota || !nota.hasAttribute("data-con-seleccion-nota")) {
        nota = document.createElement("p"); nota.className = "nota"; nota.setAttribute("data-con-seleccion-nota", "");
        caja.parentNode.insertBefore(nota, caja.nextSibling);
      }
      nota.hidden = !fs.length;
      nota.textContent = fs.length ? "El enlace incluye " + (fs.length === 1 ? "la marca" : "las marcas") + " de tu selección: " +
        listaHumana(fs.map(function (x) { return x.nombre; })) + "." : "";
    });
  }
  function marcarElegidas() {
    var s = seleccion();
    $$("[data-add]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(s.some(function (x) { return x.slug === b.dataset.add; })));
    });
    return s;
  }
  function pintarSeleccion() {
    var s = marcarElegidas();
    enlacesConSeleccion(s);
    var bandeja = $("#bandeja"); if (!bandeja) return;
    bandeja.hidden = s.length === 0;
    document.body.classList.toggle("con-bandeja", s.length > 0);
    $("[data-bandeja-n]", bandeja).textContent = s.length;
    $("[data-bandeja-label]", bandeja).textContent = s.length === 1 ? "marca para comparar" : "marcas para comparar";
    var lista = $("[data-bandeja-lista]", bandeja); lista.innerHTML = "";
    s.forEach(function (x) {
      var li = document.createElement("li"); li.className = "bandeja-item";
      li.appendChild(document.createTextNode(x.nombre));
      var q = document.createElement("button"); q.type = "button"; q.className = "bandeja-quitar";
      q.setAttribute("data-quitar-sel", x.slug); q.setAttribute("aria-label", "Quitar " + x.nombre + " de la selección");
      q.innerHTML = ICO_X;
      li.appendChild(q); lista.appendChild(li);
    });
    var comp = $("[data-bandeja-comparar]", bandeja);
    if (comp) comp.href = BASE + "/comparador/" + (s.length ? "?f=" + s.slice(0, 3).map(function (x) { return x.slug; }).join(",") : "");
    medirBandeja();
  }
  function medirBandeja() {
    var b = $("#bandeja");
    document.body.style.setProperty("--bandeja-h", b && !b.hidden ? b.offsetHeight + "px" : "0px");
  }
  function origenDe(el) {
    if (el.closest(".tarjeta")) return "tarjeta";
    if (el.closest(".ficha-cab")) return "ficha";
    if (el.closest(".bandeja")) return "bandeja";
    return PAGINA.tipo || "pagina";
  }
  function initSeleccion() {
    document.addEventListener("click", function (e) {
      var b = e.target.closest("[data-add]");
      if (b) {
        var s = seleccion(), slug = b.dataset.add, i = -1;
        s.forEach(function (x, j) { if (x.slug === slug) i = j; });
        if (i > -1) {
          s.splice(i, 1); toast(b.dataset.nombre + " ya no está en tu selección");
          medir("seleccion_quitar", { franquicia: slug, origen: origenDe(b) });
        } else {
          if (s.length >= MAX_SEL) { toast("Puedes guardar hasta " + MAX_SEL + " franquicias para comparar"); return; }
          var t = b.closest(".tarjeta");
          var sector = t ? t.getAttribute("data-sector") : (PAGINA.franquicia === slug ? PAGINA.sector : "");
          s.push({ slug: slug, nombre: b.dataset.nombre, sector: sector || "" });
          toast(b.dataset.nombre + " añadida para comparar");
          medir("seleccion_anadir", { franquicia: slug, origen: origenDe(b), total: s.length });
        }
        guardarSeleccion(s);
        return;
      }
      var q = e.target.closest("[data-quitar-sel]");
      if (q) {
        var slugQ = q.getAttribute("data-quitar-sel");
        guardarSeleccion(seleccion().filter(function (x) { return x.slug !== slugQ; }));
        medir("seleccion_quitar", { franquicia: slugQ, origen: "bandeja" });
        var sig = $("[data-quitar-sel]") || $("[data-bandeja-comparar]");
        if (sig && !$("#bandeja").hidden) sig.focus();
      }
    });
    var vaciar = $("[data-bandeja-vaciar]");
    if (vaciar) vaciar.addEventListener("click", function () { guardarSeleccion([]); toast("Selección vaciada"); medir("seleccion_vaciar", {}); });
    window.addEventListener("storage", function (e) { if (e.key === CLAVE_SEL) pintarSeleccion(); });
    window.addEventListener("resize", retrasar(medirBandeja, 150));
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
    anunciante: ["Mensaje enviado", "Te responderemos en 24 horas laborables."],
    registro: ["Registro recibido", "Te escribiremos para completar la ficha de tu franquicia."],
    contacto: ["Mensaje enviado", "Te responderemos lo antes posible."],
    informacion: ["Hemos recibido tus datos", "Te contactaremos para darte más información sobre {marca}."]
  };
  var ASUNTOS = { anunciante: "Quiero anunciar mi franquicia", registro: "Ficha de mi franquicia", contacto: "Consulta desde la web",
    informacion: "Quiero más información sobre" };
  function etiqueta(el) {
    var l = el.id && document.querySelector('label[for="' + el.id + '"]');
    return l ? l.textContent.replace(/\(.*?\)/g, "").trim() : el.name;
  }
  function mensajeError(el) {
    if (el.type === "checkbox") return "Necesitamos que aceptes la política de privacidad para enviar el formulario.";
    if (el.validity.valueMissing) return "Completa el campo «" + etiqueta(el) + "».";
    if (el.validity.typeMismatch && el.type === "email") return "Revisa el email: parece incompleto.";
    if (el.validity.typeMismatch && el.type === "url") return "Escribe la web completa, empezando por https://";
    if (el.validity.patternMismatch) return el.type === "email" ? "Revisa el email: parece incompleto." : "Revisa el teléfono: escribe al menos 9 cifras.";
    return "Revisa el campo «" + etiqueta(el) + "».";
  }
  /* modo: "enviado" (servicio de formularios), "correo" (se abrió el correo del visitante) o "demo" */
  function exito(f, tipo, modo) {
    var m = MENSAJES[tipo] || MENSAJES.contacto, email = esc(CFG.email || "");
    var marca = tipo === "informacion" && f.elements.franquicia ? f.elements.franquicia.value : "";
    var div = document.createElement("div");
    div.className = "form-exito" + (modo === "enviado" ? " form-exito--ok" : ""); div.setAttribute("role", "status"); div.setAttribute("tabindex", "-1");
    if (modo === "correo") {
      div.innerHTML = "<strong>Tu mensaje está listo en tu correo</strong><p>Hemos abierto tu programa de correo con el mensaje preparado para " +
        '<a href="mailto:' + email + '">' + email + "</a>. Revísalo y pulsa Enviar para que nos llegue.</p>" +
        '<p class="nota">Si no se ha abierto ningún programa de correo, escríbenos directamente a esa dirección.</p>';
    } else {
      div.innerHTML = "<strong>" + m[0] + "</strong><p>" + m[1].replace("{marca}", function () { return esc(marca); }) + "</p>" +
        (modo === "enviado" ? "" : '<p class="nota">Modo demostración: este formulario aún no está conectado, así que no se ha enviado nada.</p>');
      f.reset();
    }
    f.hidden = true; f.parentNode.insertBefore(div, f.nextSibling); div.focus();
    medir("formulario", { tipo: tipo, modo: modo, franquicia: marca ? PAGINA.franquicia : "" });
    if (marca) registrarInteres("informacion");
  }
  /* Sin servicio de formularios: se abre el correo del visitante con el mensaje ya escrito */
  function abrirCorreo(f, tipo) {
    var lineas = [];
    $$("input, select, textarea", f).forEach(function (el) {
      if (!el.name || el.type === "hidden" || el.name === "privacidad" || el.name === "no_rellenar") return;
      if (el.type === "checkbox" || el.type === "radio") { if (el.checked) lineas.push(etiqueta(el)); return; }
      var v = el.tagName === "SELECT" ? (el.value ? el.options[el.selectedIndex].text : "") : el.value.trim();
      if (v) lineas.push(etiqueta(el) + ": " + v);
    });
    var asunto = ASUNTOS[tipo] || ASUNTOS.contacto;
    if (tipo === "contacto" && f.elements.asunto) asunto = f.elements.asunto.value;
    else if (tipo === "registro" && f.elements.marca && f.elements.marca.value) asunto += ": " + f.elements.marca.value;
    else if (tipo === "informacion") asunto += " " + f.elements.franquicia.value;
    lineas.push("", "Enviado desde: " + location.href.split("?")[0]);
    location.href = "mailto:" + CFG.email + "?subject=" + encodeURIComponent(asunto) + "&body=" + encodeURIComponent(lineas.join("\n"));
  }
  /* Entrega los datos al servicio que los manda por correo (docs/formularios.md). Van como texto plano porque
     Google Apps Script no admite la consulta previa (CORS) que exigiría application/json. Solo se da por
     enviado si el servicio lo confirma con {"ok": true} */
  function enviarDatos(url, datos) {
    var corte = window.AbortController ? new AbortController() : null;
    var reloj = setTimeout(function () { if (corte) corte.abort(); }, 25000);
    return fetch(url, { method: "POST", headers: { "Content-Type": "text/plain;charset=utf-8" }, body: JSON.stringify(datos), signal: corte ? corte.signal : undefined })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (r) { clearTimeout(reloj); return r.ok === true; },
        function () { clearTimeout(reloj); return false; });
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
        if (est) { est.textContent = mensajeError(invalidos[0]); est.className = "form-estado error"; }
        return;
      }
      var datos = {};
      new FormData(f).forEach(function (v, k) { datos[k] = k in datos ? [].concat(datos[k], v) : v; });
      datos.pagina = location.href; datos.enviado = new Date().toISOString();
      var url = CFG.endpoint;
      var boton = $("button[type=submit]", f), textoBoton = boton ? boton.textContent : "";
      if (boton) { boton.disabled = true; if (url) boton.textContent = "Enviando…"; }
      if (est) { est.textContent = ""; est.className = "form-estado"; }
      function fin(ok) {
        if (boton) { boton.disabled = false; boton.textContent = textoBoton; }
        if (ok) exito(f, tipo, url ? "enviado" : "demo");
        else if (est) { est.textContent = "No hemos podido enviar el formulario. Revisa tu conexión y vuelve a intentarlo, o escríbenos a " + (CFG.email || "nuestro correo") + "."; est.className = "form-estado error"; }
      }
      if (!url) {
        if (!CFG.demo && CFG.email) { abrirCorreo(f, tipo); if (boton) boton.disabled = false; exito(f, tipo, "correo"); return; }
        setTimeout(function () { fin(true); }, 350); return;
      }
      enviarDatos(url, datos).then(fin);
    });
  }

  /* ── Cookies ────────────────────────────────────────────────────── */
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
    document.documentElement.classList.remove("pide-cookies"); // desde aquí manda el atributo hidden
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
  // franchise_interest: primera vez en la página que se usa cada acción de interés de la ficha (data-interes o el
  // envío del formulario de información).
  // click_advisory: clic en un enlace al asesoramiento de IA Franquicias (data-asesoria), en cualquier página.
  // Sin datos personales: solo la franquicia, su sector y el botón pulsado.
  var registrarInteres = function () {};   // la prepara initMedicion en las fichas
  function initMedicion() {
    if (!CFG.ga4) return;
    var ficha = $("[data-ficha]"), usadas = {}, ultimoClic = 0;
    var datosFicha = ficha ? { franchise_slug: ficha.dataset.ficha, franchise_name: ficha.dataset.fichaNombre, franchise_sector: ficha.dataset.fichaSector } : null;
    if (datosFicha) {
      enviarGA("view_franchise", datosFicha);
      registrarInteres = function (accion) {
        if (usadas[accion]) return;
        usadas[accion] = true;
        enviarGA("franchise_interest", { franchise_slug: datosFicha.franchise_slug, franchise_name: datosFicha.franchise_name,
          franchise_sector: datosFicha.franchise_sector, interest_action: accion });
      };
    }
    function alPulsar(e) {
      var a = e.target.closest("[data-asesoria]");
      if (a && Date.now() - ultimoClic > 1500) {   // un doble clic cuenta una vez
        ultimoClic = Date.now();
        var p = { franchise_slug: a.dataset.franquicia, franchise_name: a.dataset.franquiciaNombre, franchise_sector: a.dataset.franquiciaSector,
          button_location: a.dataset.asesoria };
        Object.keys(p).forEach(function (k) { if (!p[k]) delete p[k]; });   // los enlaces sin marca no llevan franchise_*
        var mismaPestana = a.target !== "_blank" && e.button === 0 && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey;
        if (mismaPestana && gaActivo) {
          // Si el enlace se abre en esta pestaña, se espera a que salga el evento (como mucho, 0,8 s)
          e.preventDefault();
          var ido = false, ir = function () { if (!ido) { ido = true; location.href = a.href; } };
          p.event_callback = ir; p.event_timeout = 800;
          setTimeout(ir, 900);
        }
        enviarGA("click_advisory", p);
      }
      if (!datosFicha) return;
      var el = e.target.closest("[data-interes]"); if (!el) return;
      var accion = el.dataset.interes;
      if (accion === "comparar" && el.getAttribute("aria-pressed") !== "true") return;   // solo cuenta al añadirla
      registrarInteres(accion);
    }
    document.addEventListener("click", alPulsar);
    // El clic con la rueda abre el enlace en otra pestaña sin pasar por «click»
    document.addEventListener("auxclick", function (e) { if (e.button === 1) alPulsar(e); });
  }

  /* ── Pequeñas utilidades de interfaz ────────────────────────────── */
  function initCarruseles() {
    $$("[data-carrusel]").forEach(function (c) {
      var pista = $("[data-carrusel-pista]", c), prev = $("[data-carrusel-prev]", c), next = $("[data-carrusel-next]", c);
      if (!pista || !prev || !next) return;
      function paso() { var t = pista.firstElementChild; return t ? t.getBoundingClientRect().width + 16 : 300; }
      function extremos() {
        var max = pista.scrollWidth - pista.clientWidth - 2;
        prev.setAttribute("aria-disabled", String(pista.scrollLeft <= 2));
        next.setAttribute("aria-disabled", String(pista.scrollLeft >= max));
      }
      prev.addEventListener("click", function () { pista.scrollBy({ left: -paso() * 2, behavior: SUAVE ? "smooth" : "auto" }); });
      next.addEventListener("click", function () { pista.scrollBy({ left: paso() * 2, behavior: SUAVE ? "smooth" : "auto" }); });
      pista.addEventListener("scroll", retrasar(extremos, 80), { passive: true });
      window.addEventListener("resize", retrasar(extremos, 150));
      extremos();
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
      copiarTexto(b.dataset.copiar, function () { toast("Enlace copiado"); medir("copiar_enlace", { origen: PAGINA.tipo || "pagina" }); });
    });
  }
  /* La barra inferior de la ficha (móvil) se aparta cuando ya se ven los botones de arriba, el formulario o la caja lateral */
  function initBarraMovil() {
    var barra = $("[data-barra-movil]");
    if (!barra || !("IntersectionObserver" in window)) return;
    var vistos = {}, objetivos = [$(".ficha-acciones"), $("#informacion"), $("#contactar")].filter(Boolean);
    var obs = new IntersectionObserver(function (es) {
      es.forEach(function (e) { vistos[objetivos.indexOf(e.target)] = e.isIntersecting; });
      barra.classList.toggle("oculta", Object.keys(vistos).some(function (k) { return vistos[k]; }));
    }, { threshold: 0.1 });
    objetivos.forEach(function (o) { obs.observe(o); });
  }
  /* Índice de la ficha: marca la sección que se está leyendo */
  function initFichaNav() {
    var nav = $("[data-ficha-nav]");
    if (!nav || !("IntersectionObserver" in window)) return;
    var ul = $("ul", nav), enlaces = $$('a[href^="#"]', nav), mapa = {}, visibles = {}, actual = null;
    var secciones = enlaces.map(function (a) {
      var s = document.getElementById(decodeURIComponent(a.getAttribute("href").slice(1)));
      if (s) mapa[s.id] = a;
      return s;
    }).filter(Boolean);
    function marcar(id) {
      if (id === actual) return;
      actual = id;
      enlaces.forEach(function (a) { if (a === mapa[id]) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current"); });
      var a = mapa[id];
      if (a && ul && ul.scrollWidth > ul.clientWidth) {
        var r = a.getBoundingClientRect(), ru = ul.getBoundingClientRect();
        var x = ul.scrollLeft + (r.left - ru.left) - (ru.width - r.width) / 2;
        if (ul.scrollTo) ul.scrollTo({ left: x, behavior: SUAVE ? "smooth" : "auto" }); else ul.scrollLeft = x;
      }
    }
    var obs = new IntersectionObserver(function (es) {
      es.forEach(function (e) { visibles[e.target.id] = e.isIntersecting; });
      for (var i = 0; i < secciones.length; i++) if (visibles[secciones[i].id]) { marcar(secciones[i].id); return; }
    }, { rootMargin: "-140px 0px -55% 0px" });
    secciones.forEach(function (s) { obs.observe(s); });
  }

  /* ── Datos de franquicias para las herramientas ─────────────────── */
  var promesaDatos = null;
  function cargarFranquicias() {
    if (!promesaDatos) promesaDatos = fetch(CFG.marcas || BASE + "/datos/franquicias.json").then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .catch(function (err) { promesaDatos = null; throw err; });
    return promesaDatos;
  }
  var PERFIL_TXT = { autoempleo: "autoempleo", inversor: "inversión", multifranquicia: "multifranquicia" };

  /* ── Asistente ──────────────────────────────────────────────────── */
  function initAsistente() {
    var cont = $("[data-asistente]"); if (!cont) return;
    var form = $("[data-asistente-form]", cont), lista = $("[data-asistente-lista]", cont);
    var resumen = $("[data-asistente-resumen]", cont), acciones = $("[data-asistente-acciones]", cont);
    var el = form.elements, params = new URLSearchParams(location.search);
    ["inversion", "provincia", "sector", "subsector", "prioridad"].forEach(function (k) {
      var v = params.get(k); if (v === null || !el[k]) return;
      el[k].value = v; if (k === "sector") cambio(el.sector);
      if (k === "prioridad" && !el[k].value) el[k].value = "equilibrio";
    });
    if (params.get("perfil")) { var r = form.querySelector('input[name="perfil"][value="' + CSS.escape(params.get("perfil")) + '"]'); if (r) r.checked = true; }
    function nombreProv(id) { var o = el.provincia.querySelector('option[value="' + CSS.escape(id) + '"]'); return o ? o.textContent : id; }
    function perfilElegido() { var p = form.querySelector('input[name="perfil"]:checked'); return p ? p.value : ""; }
    var medirAsistente = retrasar(function (n) {
      medir("asistente_resultado", { inversion: el.inversion.value, provincia: el.provincia.value, sector: el.sector.value,
        perfil: perfilElegido(), prioridad: el.prioridad.value, resultados: n });
    }, 1500);

    cargarFranquicias().then(function (F) {
      function calcular() {
        var inv = el.inversion.value, prov = el.provincia.value, sector = el.sector.value, sub = el.subsector.value, prio = el.prioridad.value;
        var perfil = perfilElegido();
        var min = 0, max = Infinity;
        if (inv) { var p = inv.split("-"); min = parseFloat(p[0]) || 0; max = p[1] ? parseFloat(p[1]) : Infinity; }
        var maxPrio = { inversion: 24, sin_canon: 22, consolidada: 26, sin_local: 22, equilibrio: 18 }[prio] || 18;
        var posible = 50 + (inv ? 12 : 0) + (prov ? 10 : 0) + (perfil ? 14 : 0) + (sector ? 6 : 0) + maxPrio;
        var res = [];
        F.forEach(function (f) {
          /* Un dato que no tenemos no suma puntos, pero tampoco descarta la marca */
          var conInv = f.inversion !== null;
          if (conInv && f.inversion > max * 1.1) return;
          if (prov && f.zonas && f.zonas.indexOf("*") === -1 && f.zonas.indexOf(prov) === -1) return;
          if (sector && f.sector !== sector) return;
          if (sub && f.sub !== sub) return;
          var pts = 50, si = [], no = [];
          if (inv) {
            if (!conInv) no.push("Sin datos de inversión: confírmala con la marca.");
            else if (f.inversion <= max) { pts += 12; si.push("Encaja en tu presupuesto: " + f.inversionTxt.charAt(0).toLowerCase() + f.inversionTxt.slice(1) + "."); }
            else no.push("Supera algo tu presupuesto: " + f.inversionTxt.charAt(0).toLowerCase() + f.inversionTxt.slice(1) + ".");
            if (min && conInv && f.inversion < min * 0.5) pts -= 4;
          }
          if (prov) {
            if (!f.zonas) { pts += 4; no.push("No conocemos sus zonas: pregunta si tiene hueco en " + nombreProv(prov) + "."); }
            else if (f.zonas.indexOf(prov) > -1) { pts += 10; si.push(nombreProv(prov) + " está entre sus zonas de expansión."); }
            else { pts += 8; si.push("Busca franquiciados en toda España."); }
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
          if (prio === "inversion" && conInv && !inv) si.push("Inversión: " + f.inversionTxt.charAt(0).toLowerCase() + f.inversionTxt.slice(1) + ".");
          if (prio === "sin_canon") {
            if (f.canon === 0) si.push("No cobra canon de entrada.");
            else if (f.canon !== null) si.push("Canon de entrada: " + euros(f.canon) + ".");
            else no.push("Sin datos del canon de entrada.");
          }
          if (prio === "consolidada") {
            var red = f.redTxt !== "Sin datos";
            if (red) si.push("Red: " + f.redTxt.charAt(0).toLowerCase() + f.redTxt.slice(1) + ".");
            if (f.fundacion) si.push("En el mercado desde " + f.fundacion + ".");
            if (!red && !f.fundacion) no.push("Sin datos del tamaño de su red ni de su año de fundación.");
          }
          if (prio === "sin_local") {
            var sup = f.superficie ? f.superficie.charAt(0).toLowerCase() + f.superficie.slice(1) : "";
            if (f.sinLocal) si.push("Puede empezar sin local.");
            else no.push(sup ? "Necesita local: " + sup + "." : "Sin datos sobre si necesita local.");
          }
          if (prio === "equilibrio") si.push("Tenemos " + f.completo + " de los 9 datos clave de su ficha.");
          res.push({ f: f, pts: pts, si: si, no: no });
        });
        res.sort(function (a, b) { return b.pts - a.pts; });
        var top = res.slice(0, 6);
        lista.innerHTML = "";
        top.forEach(function (r) {
          var encaje = Math.max(35, Math.min(99, Math.round(r.pts / posible * 100)));
          var li = document.createElement("li"); li.className = "resultado";
          li.appendChild(crearTarjeta(r.f));
          var info = document.createElement("div"); info.className = "resultado-info";
          info.innerHTML = '<p class="encaje"><span class="encaje-num">' + encaje + ' %</span><span>de encaje con tus respuestas</span></p>' +
            '<div class="encaje-barra" aria-hidden="true"><span style="--v:' + (encaje / 100) + '"></span></div>' +
            '<ul class="motivos">' + r.si.map(function (t) { return "<li>" + ICO_CHECK + "<span>" + esc(t) + "</span></li>"; }).join("") +
            r.no.map(function (t) { return '<li class="contra">' + ICO_MENOS + "<span>" + esc(t) + "</span></li>"; }).join("") + "</ul>";
          li.appendChild(info); lista.appendChild(li);
        });
        resumen.innerHTML = res.length
          ? "<p><strong>" + miles(res.length) + (res.length === 1 ? " franquicia encaja" : " franquicias encajan") + "</strong> con tus respuestas." + (res.length > top.length ? " Te mostramos las " + top.length + " con más encaje." : "") +
            " El encaje solo mide cuánto coinciden tus respuestas con los datos que tenemos de cada marca: no es una previsión de rentabilidad.</p>"
          : "<p><strong>Ninguna franquicia cumple todos los criterios.</strong> Prueba con otra provincia, otro sector o un rango de inversión mayor.</p>";
        acciones.hidden = top.length < 2;
        var tres = top.slice(0, 3);
        $("[data-asistente-comparar]", cont).href = BASE + "/comparador/?f=" + tres.map(function (r) { return r.f.slug; }).join(",");
        if (history.replaceState) {
          var q = new URLSearchParams();
          ["inversion", "provincia", "sector", "subsector", "prioridad"].forEach(function (k) { if (el[k].value && !(k === "prioridad" && el[k].value === "equilibrio")) q.set(k, el[k].value); });
          if (perfil) q.set("perfil", perfil);
          history.replaceState(history.state, "", location.pathname + (q.toString() ? "?" + q.toString() : ""));
        }
        pintarSeleccion();
        return res.length;
      }
      form.addEventListener("change", function () { medirAsistente(calcular()); });
      calcular();
    }).catch(function () { resumen.innerHTML = "<p>No se han podido cargar los datos del directorio. Recarga la página para intentarlo de nuevo.</p>"; });
  }

  /* ── Comparador ─────────────────────────────────────────────────── */
  function initComparador() {
    var cont = $("[data-comparador]"); if (!cont) return;
    var tabla = $("[data-comp-tabla]", cont), caja = $("[data-comp-caja]", cont), add = $("[data-comp-add]", cont), nota = $("[data-comp-nota]", cont);
    var vacio = $("[data-comp-vacio]", cont), leyenda = $("[data-comp-leyenda]", cont), asesoria = $("[data-comp-asesoria]", cont);
    var dif = $("[data-comp-diferencias]", cont), copiar = $("[data-comp-copiar]", cont);
    var sugeridas = $("[data-comp-sugeridas]", cont), sugLista = $("[data-comp-sugeridas-lista]", cont);
    var enlace = $("[data-comp-enlace]", cont), enlaceBase = enlace ? enlace.getAttribute("href") : "";
    var MAX = 3, NO_PUB = /^Sin datos$/;
    var PERFIL = { autoempleo: "Autoempleo", inversor: "Inversión", multifranquicia: "Multifranquicia" };
    /* [etiqueta, campo de texto o función, campo numérico, criterio para destacar, es HTML, texto de la etiqueta] */
    var GRUPOS = [
      ["Inversión y costes", [
        ["Inversión", "inversionTxt", "inversion", "min", false, "Más baja"],
        ["Canon de entrada", "canonTxt", "canon", "min", false, "Más bajo"],
        ["Royalty", "royaltyTxt", "royaltyNum", "min", false, "Más bajo"],
        ["Canon de publicidad", "publicidadTxt"]
      ]],
      ["Local y contrato", [
        ["¿Necesita local?", "localTxt"],
        ["Superficie del local", "superficieTxt"],
        ["Población mínima", "poblacionTxt"],
        ["Duración del contrato", "duracionTxt"]
      ]],
      ["La marca", [
        ["Sector", "sectorNombre"],
        ["Actividad", "subsector"],
        ["Red", "redTxt", "locales", "max", false, "Mayor red"],
        ["Año de fundación", function (f) { return f.fundacion ? String(f.fundacion) : "Sin datos"; }],
        ["País de origen", function (f) { return f.pais || "Sin datos"; }],
        ["Perfil", function (f) { return f.perfiles.length ? f.perfiles.map(function (p) { return PERFIL[p] || p; }).join(", ") : "Sin clasificar"; }]
      ]],
      ["Datos de la ficha", [
        ["Datos disponibles", function (f) { return f.completo + " de 9"; }, "completo", "max", false, "Más datos"],
        ["Última revisión", function (f) { return f.consultado; }]
      ]]
    ];
    cargarFranquicias().then(function (F) {
      var por = {}; F.forEach(function (f) { por[f.slug] = f; });
      var params = new URLSearchParams(location.search);
      var lista = unicos((params.get("f") || "").split(",").filter(function (s) { return por[s]; })).slice(0, MAX);
      var desdeSeleccion = false, totalSel = 0;
      if (!lista.length) {
        var sel = seleccion().map(function (x) { return x.slug; }).filter(function (s) { return por[s]; });
        totalSel = sel.length; lista = sel.slice(0, MAX); desdeSeleccion = lista.length > 0;
      }
      if (dif && params.get("dif") === "1") dif.checked = true;
      var ultimaClave = null;

      function valor(fila, f) {
        var v = typeof fila[1] === "function" ? fila[1](f) : f[fila[1]];
        return v === null || v === undefined || v === "" ? "Sin datos" : String(v);
      }
      function pintar() {
        var fs = lista.map(function (s) { return por[s]; }), n = fs.length;
        caja.hidden = n === 0; vacio.hidden = n > 0; leyenda.hidden = n < 2;
        if (asesoria) asesoria.hidden = n === 0;
        if (copiar) copiar.hidden = n === 0;
        if (dif) dif.disabled = n < 2;
        tabla.classList.toggle("solo-diferencias", Boolean(dif && dif.checked && n > 1));
        tabla.style.setProperty("--n", n);
        if (n === 1) nota.textContent = "Añade al menos otra marca para compararlas.";
        else if (desdeSeleccion && totalSel > MAX) nota.textContent = "Tu selección tiene " + totalSel + " marcas y el comparador muestra tres a la vez. Cambia las que quieras desde «De tu selección».";
        else if (desdeSeleccion) nota.textContent = "Estas son las marcas que guardaste para comparar.";
        else nota.textContent = "";
        pintarSugeridas();
        actualizarEnlace(fs);
        if (!n) { tabla.innerHTML = '<caption class="sr">Comparativa de franquicias</caption>'; return; }
        var h = '<caption class="sr">Comparativa de ' + esc(listaHumana(fs.map(function (f) { return f.nombre; }))) + "</caption><thead><tr><td></td>";
        fs.forEach(function (f) {
          h += '<th scope="col" class="comp-col"><div class="comp-cab">' + emblema(f, "xs") +
            '<div><a href="' + esc(f.url) + '">' + esc(f.nombre) + "</a><small>" + esc(f.sectorCorto || f.sectorNombre) + "</small></div>" +
            '<button class="icono-boton comp-quitar" type="button" data-quitar="' + esc(f.slug) + '" aria-label="Quitar ' + esc(f.nombre) + ' de la comparativa">' + ICO_X + "</button></div></th>";
        });
        h += "</tr></thead>";
        GRUPOS.forEach(function (g) {
          var filas = "", iguales = 0;
          g[1].forEach(function (fila) {
            var vals = fs.map(function (f) { return valor(fila, f); });
            var nums = fila[2] ? fs.map(function (f) { var v = f[fila[2]]; return v === null || v === undefined ? null : v; }) : null;
            /* Se destaca un valor solo entre las marcas con ese dato, y solo si una sobresale.
               La etiqueta describe el dato («Más baja»); no es una recomendación.
               Si una marca tiene un dato que no se puede comparar («Más de 5.000 (mundo)», «300 € al mes»), no se destaca ninguna */
            var mejor = null;
            var comparables = nums && !nums.some(function (v, i) { return v === null && !NO_PUB.test(vals[i]); });
            if (comparables && n > 1) {
              var con = nums.filter(function (v) { return v !== null; });
              if (con.length > 1) {
                var obj = fila[3] === "min" ? Math.min.apply(null, con) : Math.max.apply(null, con);
                if (con.filter(function (v) { return v === obj; }).length === 1) mejor = obj;
              }
            }
            var igual = n > 1 && vals.every(function (v) { return v === vals[0]; });
            if (igual) iguales++;
            filas += "<tr" + (igual ? ' class="igual"' : "") + '><th scope="row">' + fila[0] + "</th>";
            fs.forEach(function (f, i) {
              var v = vals[i], es = mejor !== null && nums[i] === mejor;
              var celda = NO_PUB.test(v) ? '<span class="no-pub">' + esc(v) + "</span>" : (fila[4] ? v : esc(v));
              filas += '<td data-marca="' + esc(f.nombre) + '"' + (es ? ' class="mejor"' : "") + ">" + celda + (es ? ' <span class="mejor-tag">' + (fila[5] || "Destaca") + "</span>" : "") + "</td>";
            });
            filas += "</tr>";
          });
          h += "<tbody" + (iguales === g[1].length ? ' class="todo-igual"' : "") + '><tr class="grupo"><th scope="colgroup" colspan="' + (n + 1) + '">' + g[0] + "</th></tr>" + filas + "</tbody>";
        });
        tabla.innerHTML = h;
        var clave = lista.join(",");
        if (n > 1 && clave !== ultimaClave) { ultimaClave = clave; medir("comparar", { franquicias: clave, n: n }); }
      }
      function pintarSugeridas() {
        if (!sugeridas) return;
        var otras = seleccion().filter(function (x) { return por[x.slug] && lista.indexOf(x.slug) === -1; });
        sugeridas.hidden = !otras.length || lista.length >= MAX;
        sugLista.innerHTML = otras.map(function (x) {
          return '<li><button class="chip" type="button" data-comp-sugerir="' + esc(x.slug) + '">' + ICO_MAS + esc(por[x.slug].nombre) +
            '<span class="sr"> (añadir a la comparativa)</span></button></li>';
        }).join("");
      }
      function actualizarEnlace(fs) {
        if (!enlace) return;
        marcarEnlace(enlace, enlaceBase, fs.map(function (f) { return { slug: f.slug, nombre: f.nombre, sector: f.sector, url: f.url }; }));
      }
      function actualizar() {
        if (history.replaceState) {
          var p = new URLSearchParams();
          if (lista.length) p.set("f", lista.join(","));
          if (dif && dif.checked) p.set("dif", "1");
          history.replaceState(history.state, "", location.pathname + (p.toString() ? "?" + p.toString().replace(/%2C/g, ",") : ""));
        }
        pintar();
      }
      function anadir(slug, origen) {
        if (!slug || !por[slug] || lista.indexOf(slug) > -1) return;
        if (lista.length >= MAX) { toast("Puedes comparar hasta tres marcas. Quita una para añadir otra."); return; }
        lista.push(slug); desdeSeleccion = false;
        medir("comparador_anadir", { franquicia: slug, origen: origen });
        actualizar();
      }
      add.addEventListener("change", function () { var s = add.value; add.value = ""; anadir(s, "selector"); });
      cont.addEventListener("click", function (e) {
        var q = e.target.closest("[data-quitar]");
        if (q) {
          var slug = q.getAttribute("data-quitar");
          lista = lista.filter(function (s) { return s !== slug; }); desdeSeleccion = false;
          medir("comparador_quitar", { franquicia: slug });
          actualizar();
          var sig = $("[data-quitar]", tabla);
          (sig || add).focus();
          return;
        }
        var sg = e.target.closest("[data-comp-sugerir]");
        if (sg) { anadir(sg.getAttribute("data-comp-sugerir"), "seleccion"); add.focus(); }
      });
      if (dif) dif.addEventListener("change", function () { medir("comparador_diferencias", { activo: dif.checked ? "1" : "0" }); actualizar(); });
      if (copiar) copiar.addEventListener("click", function () {
        var url = location.origin + location.pathname + (lista.length ? "?f=" + lista.join(",") : "");
        copiarTexto(url, function () { toast("Enlace de la comparativa copiado"); medir("copiar_enlace", { origen: "comparador" }); });
      });
      window.addEventListener("storage", function (e) { if (e.key === CLAVE_SEL) pintarSugeridas(); });
      pintar();
    }).catch(function () { nota.textContent = "No se han podido cargar los datos. Recarga la página."; });
  }

  /* ── Calculadora de rentabilidad ────────────────────────────────── */
  /* Valores de ejemplo por sector (no son de ninguna marca): el visitante debe sustituirlos */
  var COSTE_PRODUCTO = {
    hosteleria: 30, alimentacion: 72, panaderias: 32, estetica: 15, gimnasios: 5, educacion: 6, lavanderias: 12,
    servicios: 10, salud: 12, opticas: 40, "energias-renovables": 60, informatica: 35, telefonia: 30, ropa: 55,
    "moda-infantil": 55, "moda-intima": 55, "calzado-y-complementos": 52, perfumes: 50, papeleria: 55, vending: 55,
    "servicios-financieros": 0, "agencias-de-viaje": 15, automovil: 12, ecologicas: 60, inmobiliarias: 0, reciclaje: 40,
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
        h += "<tr" + (total ? ' class="total"' : "") + '><th scope="row">' + f[0] + '</th><td class="num' + (f[1] < 0 ? " negativo" : "") + '">' + euros(f[1]) + '</td><td class="num">' + pct(f[1] / ventas * 100) + "</td></tr>";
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
        history.replaceState(history.state, "", location.pathname + (f ? "?franquicia=" + encodeURIComponent(f) : ""));
      }
    }
    var notaFuente = $("[data-calc-nota]", cont);
    /* Solo se cargan los datos que tenemos de la marca; ventas y costes fijos siguen siendo los tuyos */
    function partirDe(slug, medirlo) {
      cargarFranquicias().then(function (F) {
        var f = F.filter(function (x) { return x.slug === slug; })[0];
        if (!f) { calcular(); return; }
        var faltan = [];
        if (f.inversion !== null) fijar("inversion", f.inversion); else faltan.push("la inversión");
        if (f.royaltyPct !== null && f.royaltyPct !== undefined) { fijar("royalty_pct", f.royaltyPct); fijar("royalty_fijo", f.royaltyFijo || 0); }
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
          notaFuente.textContent = "Cargados los datos de " + f.nombre + (f.consultado ? " (revisados el " + f.consultado + ")" : "") + ". " +
            (faltan.length ? "No tenemos " + listaHumana(faltan) + ": mantenemos tu valor. " : "") +
            "El coste de producto es un valor de ejemplo para su sector, no un dato de la marca. Las ventas y los costes fijos dependen de tu local.";
        }
        calcular();
        toast("Datos de " + f.nombre + " cargados");
        if (medirlo) medir("calculadora_marca", { franquicia: f.slug, sector: f.sector });
      }).catch(calcular);
    }
    form.addEventListener("input", function (e) { if (e.target.name !== "franquicia") calcular(); });
    el.franquicia.addEventListener("change", function () {
      if (el.franquicia.value) partirDe(el.franquicia.value, true);
      else { if (notaFuente) notaFuente.hidden = true; calcular(); }
    });
    var inicial = new URLSearchParams(location.search).get("franquicia");
    if (inicial && el.franquicia.querySelector('option[value="' + CSS.escape(inicial) + '"]')) { el.franquicia.value = inicial; partirDe(inicial, false); }
    else calcular();
  }

  /* ── Buscador del portal ────────────────────────────────────────── */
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
    var NOMBRES = { "Tipo de negocio": "Tipos de negocio", "Franquicia": "Franquicias", "Sector": "Sectores", "Provincia": "Provincias", "Publicación": "Publicaciones", "Página": "Páginas" };
    var ultimo = null;
    var medirla = retrasar(function (q, n) { if (!q || q === ultimo) return; ultimo = q; medir("buscar", { origen: "buscador", termino: limpiarTermino(q), resultados: n }); }, 1500);
    /* Igual que en el directorio: la búsqueda pasa a la URL al dejar de escribir y nunca si parece un dato personal */
    var urlRetrasada = retrasar(function (q) {
      if (!history.replaceState) return;
      q = terminoEnUrl(q);
      var nueva = location.pathname + (q ? "?q=" + encodeURIComponent(q) : "");
      if (nueva !== location.pathname + location.search) history.replaceState(history.state, "", nueva);
    }, 1000);
    function buscar() {
      var q = input.value.trim(), tokens = palabras(q);
      urlRetrasada(q);
      if (!tokens.length) { res.innerHTML = '<p class="nota">Escribe lo que buscas: una marca, un sector, una provincia o un tema.</p>'; return; }
      var hallados = datos.filter(function (d) { var h = norm(d.n + " " + d.d + " " + d.k); return tokens.every(function (t) { return contiene(h, t); }); });
      medirla(q, hallados.length);
      if (!hallados.length) {
        res.innerHTML = '<p class="nota">No hay resultados para «' + esc(q) + '». Prueba con otra palabra o explora el <a href="' + BASE + '/franquicias/">directorio</a> y los <a href="' + BASE + '/sectores/">sectores</a>.</p>';
        return;
      }
      var grupos = {};
      hallados.forEach(function (d) { (grupos[d.t] = grupos[d.t] || []).push(d); });
      var h = '<p class="nota">' + miles(hallados.length) + (hallados.length === 1 ? " resultado" : " resultados") + " para «" + esc(q) + "»</p>";
      Object.keys(NOMBRES).forEach(function (t) {
        if (!grupos[t]) return;
        h += '<div class="res-grupo"><h2>' + NOMBRES[t] + '</h2><ul class="res-lista">' + grupos[t].slice(0, 12).map(function (d) {
          return '<li><a href="' + esc(d.u) + '"><strong>' + resaltar(d.n, tokens) + "</strong>" + (d.d ? "<span>" + esc(d.d) + "</span>" : "") + "</a></li>";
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
  // initMedicion va después de initSeleccion: así el botón «Comparar» ya se ve pulsado cuando se mide
  [initCookies, initTema, initNav, initSelects, initBuscadorHero, initListados, initIndice, initSeleccion, initMedicion, initModales, initForms,
    initRegistro, initCarruseles, initCopiar, initBarraMovil, initFichaNav, initAsistente, initComparador, initCalculadora, initBuscar]
    .forEach(function (fn) { try { fn(); } catch (err) { if (window.console) console.error(fn.name, err); } });
})();
