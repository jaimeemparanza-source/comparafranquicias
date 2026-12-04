#!/usr/bin/env python3
"""Servidor local para ver la web generada: python servidor.py [puerto]

Sirve la carpeta public/ en http://localhost:8765 (o el puerto indicado), con la página 404
propia del sitio y soporte de rutas largas en Windows.
"""
from __future__ import annotations

import http.server
import os
import posixpath
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from motor.base import RAIZ  # noqa: E402

PUBLICO = RAIZ / "public"


class Manejador(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".webmanifest": "application/manifest+json", ".svg": "image/svg+xml",
                      ".js": "text/javascript", ".json": "application/json", ".xml": "application/xml"}

    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(PUBLICO), **k)

    def translate_path(self, path):
        ruta = urllib.parse.unquote(urllib.parse.urlsplit(path).path)
        partes = [p for p in posixpath.normpath(ruta).split("/") if p and p not in (".", "..")]
        destino = str(PUBLICO.joinpath(*partes)) if partes else str(PUBLICO)
        if ruta.endswith("/") and not destino.endswith(os.sep):
            destino += os.sep
        return destino

    def send_error(self, code, message=None, explain=None):
        pagina = PUBLICO / "404.html"
        if code == 404 and pagina.exists():
            cuerpo = pagina.read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(cuerpo)
            return
        super().send_error(code, message, explain)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main() -> int:
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    if not PUBLICO.exists():
        print("Primero genera la web con:  python build.py")
        return 1
    print(f"Sirviendo la web en http://localhost:{puerto}  (Ctrl+C para parar)")
    http.server.ThreadingHTTPServer(("127.0.0.1", puerto), Manejador).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
