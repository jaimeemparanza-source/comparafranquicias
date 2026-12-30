"""Logotipos de las marcas y pictogramas propios de Compara Franquicias.

Cada marca muestra su logotipo o icono oficial (estaticos/logos, con su origen en datos/logos.json). Si no lo
tenemos, lleva el pictograma de su actividad sobre un degradado de su color; cada sector lleva el suyo. Los
pictogramas son propios, en una rejilla de 24 × 24 con trazo redondeado, como el resto de iconos (ui.ICONOS).
"""
from __future__ import annotations

import colorsys
import hashlib
import unicodedata

PICTOS = {
    # ── Sectores ──────────────────────────────────────────────────────────
    "carrito": '<path d="M3 4h2.2l2.4 10.2a1.5 1.5 0 0 0 1.5 1.1h8.3a1.5 1.5 0 0 0 1.4-1.1L20.6 8H6.2"/>'
               '<circle cx="9.6" cy="19.4" r="1.4"/><circle cx="17" cy="19.4" r="1.4"/>',
    "edificio": '<rect x="5" y="3" width="14" height="18" rx="1.5"/>'
                '<path d="M9 7h1.5M13.5 7H15M9 10.5h1.5M13.5 10.5H15M9 14h1.5M13.5 14H15M10.5 21v-3h3v3"/>',
    "avion": '<path transform="rotate(45 12 12)" d="M12 2.5c.83 0 1.5.9 1.5 2V9l7 4.5v2l-7-2.2V18l2 1.6V21L12 20l-3.5 1'
             'v-1.4l2-1.6v-4.7l-7 2.2v-2l7-4.5V4.5c0-1.1.67-2 1.5-2z"/>',
    "coche": '<path d="M5 11.5 6.6 7.4A2 2 0 0 1 8.5 6h7a2 2 0 0 1 1.9 1.4l1.6 4.1"/>'
             '<path d="M3.5 13.5a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2V17h-17z"/><path d="M5.5 17v2M18.5 17v2"/>'
             '<circle cx="7.3" cy="14.3" r="1"/><circle cx="16.7" cy="14.3" r="1"/>',
    "anillo": '<circle cx="12" cy="15" r="6"/><path d="M9.5 6.3 11 4h2l1.5 2.3L12 9z"/>',
    "zapato": '<path d="M3 18V8h5c.4 1.5 1.6 2.6 3 2.6l2.8 1.7 4.4 1c1.6.4 2.8 1.8 2.8 3.4V18z"/>'
              '<path d="M3 15.4h18M10.9 12.2l1-1.4M13.4 13.5l1-1.4"/>',
    "maletin": '<rect x="3" y="7" width="18" height="13" rx="2"/>'
               '<path d="M8.5 7V5.5A1.5 1.5 0 0 1 10 4h4a1.5 1.5 0 0 1 1.5 1.5V7M3 12.5h18M10.5 12.5V14h3v-1.5"/>',
    "sofa": '<path d="M5 11V8a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3"/>'
            '<path d="M3 18v-4.5a2 2 0 0 1 4 0V15h10v-1.5a2 2 0 0 1 4 0V18z"/><path d="M5 18v2M19 18v2"/>',
    "birrete": '<path d="M2.5 9.5 12 5l9.5 4.5L12 14z"/>'
               '<path d="M6.5 11.6v4c0 1.4 2.5 2.5 5.5 2.5s5.5-1.1 5.5-2.5v-4M21.5 9.5v5"/>',
    "aerogenerador": '<path d="M12 10.4V21M9.5 21h5"/><circle cx="12" cy="9" r="1.4"/><path transform="rotate(25 12 9)" d="M12 7.8c-.9-2-1.2-4.6 0-6.6 1.2 2 .9 4.6 0 6.6z"/><path transform="rotate(145 12 9)" d="M12 7.8c-.9-2-1.2-4.6 0-6.6 1.2 2 .9 4.6 0 6.6z"/><path transform="rotate(265 12 9)" d="M12 7.8c-.9-2-1.2-4.6 0-6.6 1.2 2 .9 4.6 0 6.6z"/>',
    "brillo": '<path d="M10 3.5c.5 3.6 2.4 5.5 6 6-3.6.5-5.5 2.4-6 6-.5-3.6-2.4-5.5-6-6 3.6-.5 5.5-2.4 6-6z"/>'
              '<path d="M18 14c.3 1.7 1.1 2.5 2.8 2.8-1.7.3-2.5 1.1-2.8 2.8-.3-1.7-1.1-2.5-2.8-2.8 1.7-.3 2.5-1.1 2.8-2.8z"/>',
    "pesa": '<rect x="5" y="6.5" width="3" height="11" rx="1"/><rect x="16" y="6.5" width="3" height="11" rx="1"/>'
            '<path d="M8 12h8M3 9.5v5M21 9.5v5"/>',
    "cubiertos": '<path d="M7 3v5a2 2 0 0 0 4 0V3M9 3v18"/>'
                 '<path d="M17 21V3c-2.2 1.4-3.3 3.9-3.3 7.2 0 1.6 1.1 2.6 3.3 2.6"/>',
    "portatil": '<rect x="4.5" y="4.5" width="15" height="10.5" rx="1.5"/><path d="M2.5 19h19M4.5 15l-2 4M19.5 15l2 4"/>',
    "casa": '<path d="M3.5 11 12 4l8.5 7"/><path d="M5.5 9.5V20h13V9.5"/><path d="M10 20v-5.5h4V20"/>',
    "lavadora": '<rect x="4.5" y="3" width="15" height="18" rx="2"/><path d="M4.5 7h15"/><circle cx="12" cy="14" r="4"/>'
                '<path d="M7.5 5h.01M10 5h.01"/><path d="M9.6 14.6c.8-.7 1.6-.7 2.4 0s1.6.7 2.4 0"/>',
    "osito": '<circle cx="12" cy="13" r="6.5"/><circle cx="6.3" cy="6.8" r="2.3"/><circle cx="17.7" cy="6.8" r="2.3"/>'
             '<path d="M9.8 11.8h.01M14.2 11.8h.01"/><path d="M10.6 15.4c.8.6 2 .6 2.8 0"/>',
    "lazo": '<path d="M12 12 5.2 8.3C4.1 7.7 3 8.5 3 9.7v4.6c0 1.2 1.1 2 2.2 1.4zM12 12l6.8-3.7c1.1-.6 2.2.2 2.2 1.4v4.6'
            'c0 1.2-1.1 2-2.2 1.4z"/><circle cx="12" cy="12" r="1.7"/><path d="M10.9 13.5 9.3 19.5M13.1 13.5l1.6 6"/>',
    "gafas": '<circle cx="6.5" cy="14.5" r="3.5"/><circle cx="17.5" cy="14.5" r="3.5"/>'
             '<path d="M10 14c1.2-.9 2.8-.9 4 0M3 14 4.6 8M21 14l-1.6-6"/>',
    "pan": '<path d="M4.6 18.8 3.2 15a9 9 0 0 1 17.6 0l-1.4 3.8-2-2.2a6 6 0 0 0-10.8 0z"/><path d="M8.1 14.6 6.2 10M12 13.2V7.9M15.9 14.6l1.9-4.6"/>',
    "lapiz": '<path d="M4 20l1.2-4.6L15.6 5a2.1 2.1 0 0 1 3 0l.4.4a2.1 2.1 0 0 1 0 3L8.6 18.8z"/>'
             '<path d="M13.8 6.8l3.4 3.4"/>',
    "perfume": '<rect x="5" y="9.5" width="14" height="11.5" rx="3"/><path d="M9.5 9.5V7h5v2.5"/>'
               '<rect x="10" y="3" width="4" height="4" rx="1"/><path d="M8.5 13.5c.4-.9 1.1-1.5 2-1.8"/>',
    "megafono": '<path d="M4 9.5v5h2.5L17 19V5L6.5 9.5z"/><path d="M6.5 14.5 8 20h2.5l-1.2-4.6M20 10v4"/>',
    "reciclar": '<path d="M19.5 10.5A7.7 7.7 0 0 0 6 6.6L4.5 8"/><path d="M4.5 4v4h4"/>'
                '<path d="M4.5 13.5A7.7 7.7 0 0 0 18 17.4l1.5-1.4"/><path d="M19.5 20v-4h-4"/>',
    "camiseta": '<path d="M8.5 3.5 3.5 5.7 2.3 10.4l3.2 1.2v8.9h13v-8.9l3.2-1.2-1.2-4.7-5-2.2c-.5 1.4-1.9 2.4-3.5 2.4'
                's-3-1-3.5-2.4z"/>',
    "cruz": '<path d="M9.5 4h5v5.5H20v5h-5.5V20h-5v-5.5H4v-5h5.5z"/>',
    "herramienta": '<path d="M20.1 6.16A4.5 4.5 0 0 1 13.87 11.97L6.12 19.72a1.3 1.3 0 0 1-1.84-1.84L12.03 10.13'
                   'A4.5 4.5 0 0 1 17.84 3.9L15.7 6l2.3 2.3z"/>',
    "monedas": '<circle cx="12" cy="12" r="9"/><path d="M15.4 8.6a4.6 4.6 0 1 0 0 6.8M7 10.9h6.2M7 13.1h6.2"/>',
    "movil": '<rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
    "tienda": '<path d="M3 8.5 4.2 4h15.6L21 8.5a2.25 2.25 0 0 1-4.5 0 2.25 2.25 0 0 1-4.5 0 2.25 2.25 0 0 1-4.5 0'
              ' 2.25 2.25 0 0 1-4.5 0z"/><path d="M4.5 10.8V20h15v-9.2M10 20v-5h4v5"/>',
    "furgoneta": '<path d="M14 16.5V6.5H3.5a1 1 0 0 0-1 1v9h2"/><path d="M14 9.5h4.3l3.2 3.5v3.5h-2"/>'
                 '<path d="M8.5 16.5h7"/><circle cx="6.5" cy="16.8" r="2"/><circle cx="17.5" cy="16.8" r="2"/>',
    "brujula": '<circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2 5-5 2 2-5z"/>',
    "vending": '<rect x="4.5" y="2.5" width="15" height="19" rx="1.5"/><rect x="7" y="5" width="7" height="10" rx=".8"/><path d="M7 8.4h7M7 11.7h7M7 18h7M16.8 6v2.5M16.8 11.5h.01M16.8 14h.01"/>',
    "hoja": '<path d="M20 4c-9 0-15 4.6-14.2 13.7C15 18.5 20 12.6 20 4z"/><path d="M4 20 13.5 10.5"/>',
    "globo": '<circle cx="12" cy="12" r="9"/>'
             '<path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/>',
    # ── Actividades ───────────────────────────────────────────────────────
    "cafe": '<path d="M4.5 9.5h12V14a5 5 0 0 1-5 5h-2a5 5 0 0 1-5-5z"/><path d="M16.5 11h1.3a2.3 2.3 0 0 1 0 4.6h-1.6"/>'
            '<path d="M8.5 3.5c-.7.9-.7 2 0 2.9M12.5 3.5c-.7.9-.7 2 0 2.9"/><path d="M3.5 21.5h15"/>',
    "cerveza": '<path d="M5.5 8.5h10v11a1.5 1.5 0 0 1-1.5 1.5H7a1.5 1.5 0 0 1-1.5-1.5z"/>'
               '<path d="M15.5 11h2a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2h-2"/>'
               '<path d="M5.5 8.5c-1-1.9.3-4.2 2.4-4.2.6-1 1.7-1.5 2.9-1.2 1-.9 2.7-.6 3.4.6 1.5.2 2.1 2 1.3 3.2V8.5"/>'
               '<path d="M9 12v6M12 12v6"/>',
    "hamburguesa": '<path d="M4 10.5C4 6.9 7.6 4 12 4s8 2.9 8 6.5z"/>'
                   '<path d="M3 14c1.5 0 1.5-1.2 3-1.2s1.5 1.2 3 1.2 1.5-1.2 3-1.2 1.5 1.2 3 1.2 1.5-1.2 3-1.2 1.5 1.2 3 1.2"/>'
                   '<path d="M4 17h16v.5a2.5 2.5 0 0 1-2.5 2.5h-11A2.5 2.5 0 0 1 4 17.5z"/>'
                   '<path d="M9 7.6h.01M12 6.6h.01M15 7.6h.01"/>',
    "helado": '<path d="M7.8 12.4 12 21.5l4.2-9.1"/><path d="M6.5 11.5a5.5 5.5 0 1 1 11 0c-.9 0-.9 1-1.8 1s-.9-1-1.8-1-.9 1-1.9 1-.9-1-1.8-1-.9 1-1.8 1-.9-1-1.9-1z"/><path d="M10.2 15.2l2.9 2.1M10.9 13.4l3.4 2.4"/>',
    "pasta": '<path d="M3.5 12h17a8.5 8.5 0 0 1-17 0z"/><path d="M15.5 3v4.2a1.5 1.5 0 0 1-3 0V3M14 7.2V12"/>'
             '<path d="M7.5 12c0-1.5.8-2.2.8-3.5M10 12c0-1.2.6-1.8.6-2.8"/>',
    "cuenco": '<path d="M3.5 12h17a8.5 8.5 0 0 1-17 0z"/><path d="M12 10 19 3M9 10 14.5 2.5"/>',
    "guindilla": '<path d="M15.5 6.5c-4.5.3-8.5 4-11.5 12.5 5.5-1.2 10.7-4 13.5-8.4.6-1 .6-2.2-.1-3.1-.5-.6-1.2-1-1.9-1z"/><path d="M15.5 6.5c.3-1.5 1.2-2.6 2.6-3.1M14.2 7.3c1.2-.4 2.5-.2 3.4.6"/>',
    "pizza": '<g transform="rotate(-28 12 12)"><path d="M12 21.5 3.5 6.2a14 14 0 0 1 17 0z"/><path d="M5.1 9.1a11.2 11.2 0 0 1 13.8 0"/><circle cx="10" cy="12" r="1.2"/><circle cx="14.1" cy="13.4" r="1.2"/><circle cx="11.8" cy="16.6" r="1"/></g>',
    "muslo": '<g transform="rotate(40 12 12)"><path d="M10.6 15.5C7.6 14.3 6 11.6 6 8.6 6 5.2 8.7 2.5 12 2.5s6 2.7 6 6.1c0 3-1.6 5.7-4.6 6.9z"/><path d="M10.6 15.5v2.6M13.4 15.5v2.6M9 7.6c.6-1.6 1.9-2.6 3.5-2.9"/><circle cx="10.3" cy="19.4" r="1.6"/><circle cx="13.7" cy="19.4" r="1.6"/></g>',
    "bocadillo": '<path d="M3 11c0-1.9 1.6-3.5 3.5-3.5h11c1.9 0 3.5 1.6 3.5 3.5v.5H3z"/>'
                 '<path d="M3.3 14c1.2 0 1.2.8 2.4.8s1.2-.8 2.4-.8 1.2.8 2.4.8 1.2-.8 2.4-.8 1.2.8 2.4.8 1.2-.8 2.4-.8'
                 ' 1.2.8 2.4.8"/><path d="M3 16.5h18v.5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "brocheta": '<path d="M3.5 20.5 20.5 3.5"/><circle cx="8.3" cy="15.7" r="2.4"/><circle cx="12.4" cy="11.6" r="2.4"/><circle cx="16.5" cy="7.5" r="2.4"/>',
    "tijeras": '<circle cx="6.5" cy="17.5" r="3"/><circle cx="17.5" cy="17.5" r="3"/>'
               '<path d="M8.7 15.4 18.5 3.5M15.3 15.4 5.5 3.5"/>',
    "percha": '<path d="M10 6a2 2 0 1 1 2 2v1.5"/>'
              '<path d="M12 9.5 3.5 15.8c-.8.6-.4 1.7.6 1.7h15.8c1 0 1.4-1.1.6-1.7z"/>',
    "rayo": '<path d="M13 2.5 4.5 13.5H11l-1 8 8.5-11H12z"/>',
    "idiomas": '<path d="M4 4h10a1.5 1.5 0 0 1 1.5 1.5v6A1.5 1.5 0 0 1 14 13H9l-3.5 3v-3H4a1.5 1.5 0 0 1-1.5-1.5v-6'
               'A1.5 1.5 0 0 1 4 4z"/><path d="M18.5 8.5H20a1.5 1.5 0 0 1 1.5 1.5v6a1.5 1.5 0 0 1-1.5 1.5h-1.5v3'
               'L15 17.5h-4a1.5 1.5 0 0 1-1.5-1.5v-.5"/>',
    "libro": '<path d="M12 6.5C10.3 5.2 8 4.5 5.5 4.5H3v14h2.5c2.5 0 4.8.7 6.5 2 1.7-1.3 4-2 6.5-2H21v-14h-2.5'
             'c-2.5 0-4.8.7-6.5 2z"/><path d="M12 6.5v14"/>',
    "pulso": '<path d="M3 12.5h4l2-5.5 4 11 2.5-5.5H21"/>',
    "ola": '<path d="M2.5 7.5c1.6 0 1.6-1.5 3.2-1.5s1.6 1.5 3.2 1.5 1.6-1.5 3.1-1.5 1.6 1.5 3.2 1.5 1.6-1.5 3.2-1.5'
           ' 1.5 1.5 3.1 1.5M2.5 12.5c1.6 0 1.6-1.5 3.2-1.5s1.6 1.5 3.2 1.5 1.6-1.5 3.1-1.5 1.6 1.5 3.2 1.5'
           ' 1.6-1.5 3.2-1.5 1.5 1.5 3.1 1.5M2.5 17.5c1.6 0 1.6-1.5 3.2-1.5s1.6 1.5 3.2 1.5 1.6-1.5 3.1-1.5'
           ' 1.6 1.5 3.2 1.5 1.6-1.5 3.2-1.5 1.5 1.5 3.1 1.5"/>',
    "burbujas": '<circle cx="9" cy="14.5" r="5.5"/><circle cx="17" cy="7" r="3"/><circle cx="18.8" cy="16" r="1.8"/>'
                '<path d="M6.4 12.6a3 3 0 0 1 2.4-1.6"/>',
    "etiqueta": '<path d="M3.5 12.3V4.5a1 1 0 0 1 1-1h7.8a1 1 0 0 1 .7.3l8 8a1 1 0 0 1 0 1.4l-7.8 7.8a1 1 0 0 1-1.4 0'
                'l-8-8a1 1 0 0 1-.3-.7z"/><circle cx="8" cy="8" r="1.5"/>',
    "corazon": '<path d="M12 20s-7.5-4.4-7.5-10A4.2 4.2 0 0 1 12 7.4 4.2 4.2 0 0 1 19.5 10c0 5.6-7.5 10-7.5 10z"/>',
    "manzana": '<path d="M12 8.2c-1.3-1-2.9-1.4-4.4-1.1C4.7 7.6 3 10.6 3.4 14c.5 4.1 3.3 7.4 5.8 7.4 1.1 0 1.8-.5 2.8-.5'
               's1.7.5 2.8.5c2.5 0 5.3-3.3 5.8-7.4.4-3.4-1.3-6.4-4.2-6.9-1.5-.3-3.1.1-4.4 1.1z"/>'
               '<path d="M12 8.2c0-2.2.9-3.9 2.6-4.9"/>',
    "tetera": '<path d="M6 11h11v3.5a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5z"/><path d="M8.6 11a2.9 2.9 0 0 1 5.8 0M11.5 8.1V6.6"/>'
              '<path d="M6 15 3.4 11.2c-.3-.5.2-1.1.8-.8L6 11.8M17 12.2h1.2a2.3 2.3 0 0 1 0 4.6h-1.6"/>',
    "paquete": '<path d="M12 3 20.5 7.5v9L12 21l-8.5-4.5v-9z"/><path d="M3.5 7.5 12 12l8.5-4.5M12 12v9M7.8 5.2l8.5 4.6"/>',
    "globos": '<path d="M12 3.2a5.6 5.6 0 0 1 5.6 5.6c0 3.3-2.7 6.7-5.6 6.7s-5.6-3.4-5.6-6.7A5.6 5.6 0 0 1 12 3.2z"/>'
              '<path d="M12 15.5l-1.3 1.8h2.6zM12 17.3c0 1.8 1.6 1.7 1 3.5M14.3 6.3a2.8 2.8 0 0 1 1.3 2.2"/>',
    # ── Categorías de la actualidad ───────────────────────────────────────
    "periodico": '<path d="M5 4h12a1 1 0 0 1 1 1v14a2 2 0 0 0 2 2H6a2 2 0 0 1-2-2V5a1 1 0 0 1 1-1z"/>'
                 '<path d="M18 8.5h2a1 1 0 0 1 1 1V19a2 2 0 0 1-2 2"/><path d="M7.5 8h7M7.5 11.5h7M7.5 15h4.5"/>',
    "microfono": '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7"/>',
    "grafica": '<path d="M3 20.5h18M6 17V11M10.5 17V6.5M15 17v-4M19.5 17V8.5"/>',
    "comillas": '<path d="M5 17v-4.5h4V17zM5 12.5c0-2.7 1.4-4.6 3.8-5.5M14 17v-4.5h4V17zM14 12.5c0-2.7 1.4-4.6 3.8-5.5"/>',
    "trofeo": '<path d="M8 4h8v5a4 4 0 0 1-8 0z"/><path d="M8 5.5H5.5A1.5 1.5 0 0 0 4 7c0 2 1.6 3.5 4.2 3.9'
              'M16 5.5h2.5A1.5 1.5 0 0 1 20 7c0 2-1.6 3.5-4.2 3.9M12 13v4M8.5 20.5h7"/>'
              '<path d="M9.5 20.5v-2a1.5 1.5 0 0 1 1.5-1.5h2a1.5 1.5 0 0 1 1.5 1.5v2"/>',
}

SECTOR = {
    "alimentacion": "carrito", "administracion-de-fincas": "edificio", "agencias-de-viaje": "avion",
    "automovil": "coche", "bisuteria": "anillo", "calzado-y-complementos": "zapato", "consultoria": "maletin",
    "decoracion": "sofa", "educacion": "birrete", "energias-renovables": "aerogenerador", "estetica": "brillo",
    "gimnasios": "pesa", "hosteleria": "cubiertos", "informatica": "portatil", "inmobiliarias": "casa",
    "lavanderias": "lavadora", "moda-infantil": "osito", "moda-intima": "lazo", "opticas": "gafas",
    "panaderias": "pan", "papeleria": "lapiz", "perfumes": "perfume", "publicidad": "megafono",
    "reciclaje": "reciclar", "ropa": "camiseta", "salud": "cruz", "servicios": "herramienta",
    "servicios-financieros": "monedas", "telefonia": "movil", "tiendas-especializadas": "tienda",
    "transporte": "furgoneta", "turismo": "brujula", "vending": "vending", "ecologicas": "hoja", "online": "globo",
}

# Actividad (subsector de la ficha, sin tildes y en minúscula) → pictograma. Si no está, va el del sector.
ACTIVIDAD = {
    "agencias de viaje": "avion", "supermercados": "carrito", "supermercados de proximidad": "carrito",
    "talleres": "herramienta", "consultoria energetica": "rayo", "eficiencia energetica": "rayo", "muebles": "sofa",
    "academias de idiomas": "idiomas", "refuerzo escolar": "libro", "depilacion": "brillo", "peluquerias": "tijeras",
    "boutique fitness": "pulso", "gimnasios 24 horas": "pesa", "asiaticos": "cuenco", "bocadillerias": "bocadillo",
    "cafeterias": "cafe", "cervecerias": "cerveza", "hamburgueserias": "hamburguesa", "heladerias": "helado",
    "italianos": "pasta", "mexicanos": "guindilla", "pizzerias": "pizza", "pollo frito": "muslo", "restaurantes": "cubiertos",
    "tapas y pintxos": "brocheta", "tiendas de informatica": "portatil", "agencias inmobiliarias": "casa",
    "tintorerias": "percha", "bano": "ola", "lenceria": "lazo", "opticas": "gafas", "panaderias": "pan",
    "papelerias": "lapiz", "cosmetica natural": "hoja", "droguerias": "burbujas", "segunda mano": "etiqueta",
    "cuidado de mayores": "corazon", "dietetica y nutricion": "manzana", "tiendas multioperador": "movil",
    "tes e infusiones": "tetera", "mensajeria urgente": "paquete",
    "barberias": "tijeras", "autoescuelas": "coche", "escuelas infantiles": "osito", "ocio educativo": "osito",
    "ocio infantil": "osito", "jugueterias": "osito", "musica y artes escenicas": "microfono", "kebabs": "brocheta",
    "pilates": "pulso", "deportes de contacto": "pulso", "gimnasios de gama media": "pesa",
    "mantenimiento de edificios": "edificio", "marketing olfativo": "perfume", "proteccion de datos": "maletin",
    "fruterias": "manzana", "limpieza": "burbujas", "fotovoltaica": "rayo", "audiologia": "cruz", "herbolarios": "hoja",
    "yoga": "pulso", "articulos de fiesta": "globos", "alquiler de trasteros": "paquete",
    "coctelerias": "cerveza", "masajes y bienestar": "corazon", "padel": "trofeo", "articulos deportivos": "trofeo",
    "floristerias": "hoja", "psicologia": "corazon", "terapia infantil": "osito", "bodas y eventos": "globos",
    "librerias": "libro", "movilidad electrica": "rayo", "mercancia paletizada": "furgoneta",
    "carnicerias": "muslo", "escuelas y eventos deportivos": "trofeo", "pickleball": "trofeo", "escalada": "trofeo",
    "ortopedias": "corazon", "reconocimientos medicos": "pulso", "ecografias 5d": "osito",
    "construccion de viviendas": "casa", "centros de negocios": "edificio", "aparcamientos": "coche",
    "maquinas expendedoras": "vending",
}

CATEGORIA = {"aperturas": "tienda", "marcas": "etiqueta", "inversion": "monedas", "oportunidades": "maletin",
             "noticias": "periodico", "entrevistas": "microfono", "reportajes": "grafica", "historias": "comillas",
             "rankings": "trofeo", "guias": "brujula"}

# Color de cada sector. Los que tienen marcas usan el mismo que sus fichas; todos dejan el blanco a más de 4,5:1.
COLOR = {
    "alimentacion": "#1C6687", "administracion-de-fincas": "#3D5A80", "agencias-de-viaje": "#136686",
    "automovil": "#4A5B6B", "bisuteria": "#93407F", "calzado-y-complementos": "#8B4A24", "consultoria": "#3B4F7A",
    "decoracion": "#7A5A2E", "educacion": "#1B5B99", "energias-renovables": "#876200", "estetica": "#963A66",
    "gimnasios": "#B9352A", "hosteleria": "#A8401A", "informatica": "#3A4C9E", "inmobiliarias": "#962B2B",
    "lavanderias": "#1B71A6", "moda-infantil": "#2B7286", "moda-intima": "#B0385A", "opticas": "#1F5E8C",
    "panaderias": "#93542A", "papeleria": "#9C3535", "perfumes": "#A0416E", "publicidad": "#A33C52",
    "reciclaje": "#3F7A2E", "ropa": "#5847A6", "salud": "#1F7A6B", "servicios": "#4A5D75",
    "servicios-financieros": "#2C6E4E", "telefonia": "#6B3FA0", "tiendas-especializadas": "#A62D73",
    "transporte": "#B04E1E", "turismo": "#0E6F7C", "vending": "#5E6A26", "ecologicas": "#2E7342", "online": "#2D5CA8",
}


def _clave(texto: str) -> str:
    return unicodedata.normalize("NFD", texto or "").encode("ascii", "ignore").decode().lower().strip()


def _rgb(color: str) -> tuple:
    c = color.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _hex(rgb) -> str:
    return "#" + "".join(f"{round(max(0.0, min(1.0, c)) * 255):02X}" for c in rgb)


def contraste_con_blanco(color: str) -> float:
    def lineal(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lineal(c) for c in _rgb(color))
    return 1.05 / (0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05)


def _variar(color: str, giro: float, luz: float) -> str:
    """Gira el tono y cambia la luz del color sin bajar de 4,5:1 frente al blanco."""
    h, l, s = colorsys.rgb_to_hls(*_rgb(color))
    h, l = (h + giro) % 1.0, max(0.12, min(0.6, l + luz))
    while True:
        salida = _hex(colorsys.hls_to_rgb(h, l, s))
        if contraste_con_blanco(salida) >= 4.5 or l <= 0.12:
            return salida
        l -= 0.01


def picto_marca(f) -> str:
    return ACTIVIDAD.get(_clave(f.get("subsector")), SECTOR.get(f["sector"], "tienda"))


def tono_marca(f) -> str:
    """Color del emblema: el de la marca con un giro de tono de ±10° fijo por marca, para distinguir las vecinas."""
    n = int(hashlib.md5(f["slug"].encode()).hexdigest()[:8], 16)
    return _variar(f.get("color") or COLOR.get(f["sector"], "#2457F5"), ((n % 21) - 10) / 360, (((n >> 5) % 9) - 4) / 100)


def picto_sector(sector_id: str) -> str:
    return SECTOR.get(sector_id, "tienda")


def color_sector(s) -> str:
    return COLOR.get(s["id"]) or (s["marcas"][0]["color"] if s.get("marcas") else "#2457F5")


def svg(clave: str, clase: str = "ico") -> str:
    return f'<svg class="{clase}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{PICTOS[clave]}</svg>'


def emblema(f, tam: str = "", extra: str = "") -> str:
    """Emblema de una marca: su pictograma sobre el degradado de su color. Es decorativo: el nombre va al lado."""
    mod = f" picto--{tam}" if tam else ""
    return f'<span class="picto picto--marca{mod}{extra}" style="--em:{f["_tono"]}" aria-hidden="true">{svg(f["_picto"])}</span>'


def logo(f, extra: str = "", diferida: bool = True) -> str:
    """Logotipo oficial de la marca, sin deformarlo, sobre una placa blanca (o sobre su color si el logotipo es
    blanco). Es decorativo: el nombre va siempre al lado. Vacío si no lo tenemos.
    --r (proporción) y --nh (altura natural) dejan a la CSS fijar su tamaño antes de que cargue la imagen.
    diferida=False para el que se ve nada más abrir la página (cabecera de la ficha)."""
    info = f.get("_logo")
    if not info:
        return ""
    ancho, alto = info["ancho"], info["alto"]
    forma = "ancho" if ancho > alto * 1.3 else ("alto" if alto > ancho * 1.3 else "cuadrado")
    estilo = f' style="--logo-fondo:{info["fondo"]}"' if info.get("fondo") else ""
    carga = ' loading="lazy"' if diferida else ""
    return (f'<span class="marca-logo marca-logo--{forma}{extra}"{estilo} aria-hidden="true">'
            f'<img src="{info["url"]}" alt="" width="{ancho}" height="{alto}" style="--r:{ancho / alto:.4f};'
            f'--nh:{alto}px"{carga} decoding="async"></span>')


def marca(f, tam: str = "", extra: str = "", diferida: bool = True) -> str:
    """Logotipo de la marca si lo tenemos; si no, su emblema. tam: "", "xs" o "xl"."""
    if f.get("_logo"):
        return logo(f, (f" marca-logo--{tam}" if tam else "") + extra, diferida)
    return emblema(f, tam, extra)


def sector(s, extra: str = "") -> str:
    return f'<span class="picto sector-cod{extra}" style="--em:{s["_color"]}" aria-hidden="true">{svg(s["_picto"])}</span>'


def mini(s) -> str:
    return f'<span class="picto picto--mini" style="--em:{s["_color"]}" aria-hidden="true">{svg(s["_picto"])}</span>'


def sprite() -> str:
    """Todos los pictogramas en un solo SVG, para que app.js los use con <use href="…#p-clave">."""
    simbolos = "".join(f'<symbol id="p-{k}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" '
                       f'stroke-linejoin="round">{v}</symbol>' for k, v in PICTOS.items())
    return f'<svg xmlns="http://www.w3.org/2000/svg">{simbolos}</svg>\n'
