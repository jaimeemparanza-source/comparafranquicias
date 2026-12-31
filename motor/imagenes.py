"""Imágenes PNG generadas sin dependencias: iconos e imagen social por defecto.

Si Pillow está instalado (pip install pillow) y hay una fuente TrueType disponible, también se genera
una imagen social de 1200x630 con el título de cada publicación (mejora mucho el alcance en redes).
"""
from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

from . import diario
from .base import escribir, unir_unidades
from .sitio import CATEGORIAS
from .ui import PULSOS, _xy

# Paleta de la marca: azul noche, azul técnico y un celeste para resaltar
MARCA = (11, 27, 51)
SENAL = (56, 189, 248)
BLANCO = (255, 255, 255)
FONDO_1 = (8, 20, 43)
FONDO_2 = (20, 46, 92)
PIE = (203, 213, 225)
AMBAR = (251, 191, 36)
# El mapa de la imagen social ocupa la derecha (el recuadro de Canarias empieza hacia x = 665):
# el texto del pie no pasa de aquí
PIE_LIMITE = 620

FUENTES = [
    "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
]


def _png(ancho: int, alto: int, px: bytearray) -> bytes:
    fila = ancho * 3
    crudo = b"".join(b"\x00" + bytes(px[y * fila:(y + 1) * fila]) for y in range(alto))

    def bloque(tipo: bytes, datos: bytes) -> bytes:
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + bloque(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 2, 0, 0, 0))
            + bloque(b"IDAT", zlib.compress(crudo, 9)) + bloque(b"IEND", b""))


class Lienzo:
    """Lienzo RGB mínimo con antialiasing por cobertura."""

    def __init__(self, ancho: int, alto: int, color=(0, 0, 0)):
        self.w, self.h = ancho, alto
        self.px = bytearray(bytes(color) * (ancho * alto))

    def degradado(self, c1, c2) -> None:
        fila = bytearray()
        for x in range(self.w):
            t = x / max(1, self.w - 1)
            fila += bytes(int(c1[k] + (c2[k] - c1[k]) * t) for k in range(3))
        self.px = bytearray(bytes(fila) * self.h)

    def _mezcla(self, x, y, color, a) -> None:
        if a <= 0 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        a = 1.0 if a > 1 else a
        i = (y * self.w + x) * 3
        px = self.px
        px[i] = int(px[i] + (color[0] - px[i]) * a + 0.5)
        px[i + 1] = int(px[i + 1] + (color[1] - px[i + 1]) * a + 0.5)
        px[i + 2] = int(px[i + 2] + (color[2] - px[i + 2]) * a + 0.5)

    def disco(self, cx, cy, r, color, a=1.0) -> None:
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                cob = r - math.hypot(x + 0.5 - cx, y + 0.5 - cy) + 0.5
                if cob > 0:
                    self._mezcla(x, y, color, a * min(1.0, cob))

    def aro(self, cx, cy, r, grosor, color, a=1.0) -> None:
        g = grosor / 2
        for y in range(int(cy - r - grosor - 1), int(cy + r + grosor + 2)):
            for x in range(int(cx - r - grosor - 1), int(cx + r + grosor + 2)):
                cob = g - abs(math.hypot(x + 0.5 - cx, y + 0.5 - cy) - r) + 0.5
                if cob > 0:
                    self._mezcla(x, y, color, a * min(1.0, cob))

    def linea(self, x0, y0, x1, y1, grosor, color, a=1.0) -> None:
        r = grosor / 2
        dx, dy = x1 - x0, y1 - y0
        l2 = dx * dx + dy * dy or 1.0
        largo = math.sqrt(l2)

        def pix(x, y):
            px, py = x + 0.5, y + 0.5
            t = ((px - x0) * dx + (py - y0) * dy) / l2
            t = 0.0 if t < 0 else 1.0 if t > 1 else t
            cob = r - math.hypot(px - x0 - t * dx, py - y0 - t * dy) + 0.5
            if cob > 0:
                self._mezcla(x, y, color, a * min(1.0, cob))

        if abs(dx) >= abs(dy):
            ext = r * largo / max(abs(dx), 1e-6) + 1.5
            for x in range(int(min(x0, x1) - r - 1), int(max(x0, x1) + r + 2)):
                yc = y0 + (x + 0.5 - x0) * dy / dx if dx else y0
                for y in range(int(yc - ext), int(yc + ext) + 1):
                    pix(x, y)
        else:
            ext = r * largo / max(abs(dy), 1e-6) + 1.5
            for y in range(int(min(y0, y1) - r - 1), int(max(y0, y1) + r + 2)):
                xc = x0 + (y + 0.5 - y0) * dx / dy if dy else x0
                for x in range(int(xc - ext), int(xc + ext) + 1):
                    pix(x, y)

    def rect_redondeado(self, x0, y0, x1, y1, radio, color, a=1.0) -> None:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        hx, hy = (x1 - x0) / 2 - radio, (y1 - y0) / 2 - radio
        for y in range(int(y0) - 1, int(y1) + 2):
            for x in range(int(x0) - 1, int(x1) + 2):
                qx, qy = abs(x + 0.5 - cx) - hx, abs(y + 0.5 - cy) - hy
                d = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - radio
                if 0.5 - d > 0:
                    self._mezcla(x, y, color, a * min(1.0, 0.5 - d))

    def arco(self, cx, cy, radio, grosor, color, a=1.0) -> None:
        """Cuarto de circunferencia del cuadrante superior derecho, con extremos redondeados."""
        e1, e2, g = (cx, cy - radio), (cx + radio, cy), grosor / 2
        for y in range(int(cy - radio - grosor) - 1, int(cy + grosor) + 2):
            for x in range(int(cx - grosor) - 1, int(cx + radio + grosor) + 2):
                px, py = x + 0.5, y + 0.5
                if px >= cx and py <= cy:
                    d = abs(math.hypot(px - cx, py - cy) - radio) - g
                else:
                    d = min(math.hypot(px - e1[0], py - e1[1]), math.hypot(px - e2[0], py - e2[1])) - g
                if 0.5 - d > 0:
                    self._mezcla(x, y, color, a * min(1.0, 0.5 - d))

    def png(self) -> bytes:
        return _png(self.w, self.h, self.px)


def marca(L: Lienzo, ox, oy, lado, fondo=True) -> None:
    k = lado / 40
    if fondo:
        L.rect_redondeado(ox, oy, ox + lado, oy + lado, 11 * k, MARCA)
    # Dos columnas de distinta altura: la idea de comparar
    L.rect_redondeado(ox + 10 * k, oy + 17 * k, ox + 18 * k, oy + 31 * k, 2.5 * k, BLANCO)
    L.rect_redondeado(ox + 22 * k, oy + 9 * k, ox + 30 * k, oy + 31 * k, 2.5 * k, SENAL)


def icono(lado: int) -> bytes:
    L = Lienzo(lado, lado, MARCA)
    marca(L, 0, 0, lado, fondo=False)
    return L.png()


def fondo_social(S) -> Lienzo:
    """Fondo de 1200x630 con el mapa de expansión dibujado a la derecha."""
    L = Lienzo(1200, 630)
    L.degradado(FONDO_1, FONDO_2)
    ox, oy, k = 650, 40, 1.1
    pts = {}
    for p in S.provincias:
        x, y = _xy(p)
        pts[p["id"]] = (ox + x * k, oy + y * k)
    mx, my = pts["madrid"]
    x0, y0, x1, y1 = ox + 14 * k, oy + 400 * k, ox + 178 * k, oy + 472 * k
    for a, b, c, d in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        L.linea(a, b, c, d, 1.2, BLANCO, 0.25)
    for pid, (x, y) in pts.items():
        if pid != "madrid":
            L.linea(mx, my, x, y, 1.3, BLANCO, 0.14)
    for x, y in pts.values():
        L.disco(x, y, 4.3, BLANCO, 0.9)
    for pid in PULSOS:
        x, y = pts[pid]
        L.aro(x, y, 10, 1.6, SENAL, 0.8)
        L.disco(x, y, 5.2, SENAL)
    L.aro(mx, my, 15, 2, SENAL, 0.9)
    L.disco(mx, my, 7.5, SENAL)
    return L


def _fuente():
    for ruta in FUENTES:
        if Path(ruta).exists():
            return ruta
    return None


def _pillow():
    try:
        from PIL import Image, ImageDraw, ImageFont  # noqa: F401
        return True
    except Exception:
        return False


def asegurar_estaticas(S, carpeta: Path) -> list:
    """Crea los iconos y la imagen social por defecto si aún no existen."""
    creadas = []
    for nombre, lado in (("apple-touch-icon.png", 180), ("icono-192.png", 192), ("icono-512.png", 512)):
        destino = carpeta / nombre
        if not destino.exists():
            escribir(destino, icono(lado))
            creadas.append(nombre)
    destino = carpeta / "og-por-defecto.png"
    if not destino.exists():
        L = fondo_social(S)
        if _pillow() and _fuente():
            marca(L, 72, 516, 52)
            datos = _texto_pil(L, "DIRECTORIO DE FRANQUICIAS", _dominio(S), S.nombre, tam=76, pie_x=140)
        else:
            marca(L, 90, 205, 220)
            datos = L.png()
        escribir(destino, datos)
        creadas.append(destino.name)
    return creadas


def _dominio(S) -> str:
    """Dominio sin protocolo ni www («comparafranquicias.es») para el pie de la imagen por defecto."""
    d = S.dominio.split("://")[-1].rstrip("/")
    return d[4:] if d.startswith("www.") else d


def _lineas(draw, texto, fuente, ancho):
    """Reparte el texto en líneas sin separar una cifra de su unidad («250.000 €», «11 %»)."""
    palabras, lineas, actual = [p for p in unir_unidades(texto).split(" ") if p], [], ""
    for p in palabras:
        prueba = f"{actual} {p}".strip()
        if draw.textlength(prueba, font=fuente) <= ancho:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = p
    if actual:
        lineas.append(actual)
    return [linea.replace("\u00a0", " ") for linea in lineas]


def _pega_logotipos(img, S, marcas) -> None:
    """Pone sobre el mapa el logotipo oficial de una o dos marcas, en una placa del color que lleva en su ficha.
    Pillow no lee SVG: esas marcas se quedan sin logotipo en la imagen para compartir."""
    from PIL import Image, ImageDraw
    placas = []
    for f in marcas:
        info = S.logos.get(f["slug"]) or {}
        ruta = S.raiz / "estaticos" / "logos" / info.get("archivo", "")
        if ruta.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp", ".gif") or not ruta.exists():
            continue
        logo = Image.open(ruta).convert("RGBA")
        k = min(230 / logo.width, 120 / logo.height)
        logo = logo.resize((max(1, round(logo.width * k)), max(1, round(logo.height * k))), Image.LANCZOS)
        ancho, alto = max(logo.width + 60, 190), logo.height + 60
        placa = Image.new("RGBA", (ancho * 2, alto * 2), (0, 0, 0, 0))
        ImageDraw.Draw(placa).rounded_rectangle((0, 0, ancho * 2 - 1, alto * 2 - 1), radius=56, fill=info.get("fondo") or "#ffffff")
        placa = placa.resize((ancho, alto), Image.LANCZOS)
        placa.alpha_composite(logo, ((ancho - logo.width) // 2, (alto - logo.height) // 2))
        placas.append(placa)
    alto = sum(p.height for p in placas) + 24 * (len(placas) - 1)
    y = max(40, (img.height - alto) // 2)
    for placa in placas[:2]:
        img.paste(placa, (930 - placa.width // 2, y), placa)
        y += placa.height + 24


def _texto_pil(L: Lienzo, etiqueta: str, pie: str, titulo: str, tam=58, pie_x=72, aviso="", pinta=None) -> bytes:
    """Texto sobre el fondo. aviso va en ámbar detrás de la etiqueta; pinta(img) añade algo más antes de guardar."""
    import io

    from PIL import Image, ImageDraw, ImageFont
    ruta = _fuente()
    img = Image.frombytes("RGB", (L.w, L.h), bytes(L.px))
    d = ImageDraw.Draw(img)
    f_et = ImageFont.truetype(ruta, 28)
    d.text((72, 64), etiqueta, font=f_et, fill=SENAL)
    if aviso:
        d.text((72 + d.textlength(etiqueta + "  ·  ", font=f_et), 64), aviso, font=f_et, fill=AMBAR)
    if pinta:
        pinta(img)
    for t in (tam, tam - 6, tam - 12, tam - 18, tam - 24):
        f_t = ImageFont.truetype(ruta, t)
        lineas = _lineas(d, titulo, f_t, 560)
        if len(lineas) * (t + 12) <= 370:
            break
    y = 122
    for linea in lineas[:6]:
        d.text((72, y), linea, font=f_t, fill=BLANCO)
        y += t + 12
    if pie:
        # Si no cabe antes del mapa, se reduce la letra y, en último caso, se recorta el texto
        tam_pie = 26
        f_pie = ImageFont.truetype(ruta, tam_pie)
        while tam_pie > 18 and d.textlength(pie, font=f_pie) > PIE_LIMITE - pie_x:
            tam_pie -= 1
            f_pie = ImageFont.truetype(ruta, tam_pie)
        while len(pie) > 2 and d.textlength(pie, font=f_pie) > PIE_LIMITE - pie_x:
            pie = pie[:-2].rstrip() + "…"
        d.text((pie_x, 528 + (26 - tam_pie) // 2), pie, font=f_pie, fill=PIE)
    salida = io.BytesIO()
    img.save(salida, "PNG", optimize=True)
    return salida.getvalue()


def imagenes_publicaciones(S, carpeta: Path) -> dict:
    """Devuelve {slug: ruta de la imagen social}. Sin Pillow, todas usan la imagen por defecto."""
    rutas = {p["slug"]: "/assets/img/og-por-defecto.png" for p in S.posts}
    if not (_pillow() and _fuente()):
        return rutas
    base = fondo_social(S)
    for p in S.posts:
        L = Lienzo(base.w, base.h)
        L.px = bytearray(base.px)
        marca(L, 72, 516, 52)
        etiqueta = CATEGORIAS[p["categoria"]]["singular"].upper()
        # Lo no confirmado lo dice también en la imagen con la que se comparte
        aviso = diario.etiqueta(p)[1].upper() if p["estado"] == "sin-confirmar" else ""
        try:
            datos = _texto_pil(L, etiqueta, S.nombre, p["titulo"], pie_x=140, aviso=aviso,
                               pinta=(lambda img, m=p["marcas"][:2]: _pega_logotipos(img, S, m)) if p["marcas"] else None)
        except Exception as e:  # un logotipo raro no puede dejar sin publicar la web
            print(f"AVISO  Imagen de {p['slug']} sin logotipo: {e}")
            datos = _texto_pil(L, etiqueta, S.nombre, p["titulo"], pie_x=140, aviso=aviso)
        escribir(carpeta / f"{p['slug']}.png", datos)
        rutas[p["slug"]] = f"/og/{p['slug']}.png"
    return rutas
