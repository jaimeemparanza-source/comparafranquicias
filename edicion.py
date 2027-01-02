#!/usr/bin/env python3
"""La edición diaria de Actualidad Franquicias, de las notas a la portada (docs/redaccion-automatica.md).

Los usa quien escribe la edición:
    python edicion.py contexto             qué se ha publicado, qué análisis tocan, qué se puede enlazar y cómo es el archivo
    python edicion.py marca "Kumon" …      lo que dice el directorio de esas marcas
    python edicion.py comprobar ARCHIVO    pasa las reglas fijas al artículo y a sus notas
    python edicion.py entregar ARCHIVO     si las pasa, lo sube a la rama claude/edicion-AAAA-MM-DD
    python edicion.py entregar             si el artículo de hoy ya estaba en main, solo pide que salga a su hora
Con «--fecha AAAA-MM-DD» los tres primeros trabajan como si fuera ese día, para preparar o ensayar una edición.

Lo usa GitHub (.github/workflows/recibir-edicion.yml):
    python edicion.py recibir RAMA         vuelve a pasar las reglas, espera a la hora de salir y deja el artículo en main
    python edicion.py red                  si a las 08:20 no hay edición, publica la que esté entregada o una de reserva
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from motor import control, diario, pauta  # noqa: E402
from motor.base import RAIZ, ahora_madrid, fecha_larga, normalizar  # noqa: E402
from motor.sitio import Sitio  # noqa: E402

SALIDA, REPASO = dt.time(7, 58), dt.time(8, 20)  # sube a main; última comprobación del día
CONTENIDO, NOTAS = "contenido/actualidad", "edicion/notas.json"
MAXIMO = 60_000  # bytes de un artículo o de sus notas
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
TURNO = ("hostelería y restauración", "alimentación, supermercados y panaderías", "estética, salud y cuidado de mayores",
         "gimnasios, ocio y turismo", "moda, hogar y tiendas especializadas", "educación y servicios a empresas",
         "inmobiliarias, automóvil y lavanderías")

CABECERA = """---
titulo: …                 (45 a 90 caracteres, sin punto final)
titulo_seo: …             (hasta 60; se puede quitar)
fecha: {hoy}
categoria: …              ({secciones})
estado: …                 (confirmada, sin-confirmar o analisis)
sector: …                 (identificador del sector; se puede quitar)
resumen: …                (110 a 155 caracteres)
destacado: …              (hasta 20 caracteres; se puede quitar)
ambito: …                 (espana o internacional)
tema: …                   (marca-y-seccion; en un análisis, el que se da abajo)
marcas: ["…"]             (identificadores del directorio; se puede quitar)
resuelve: …               (solo si aclara un artículo nuestro sin confirmar: su dirección, y «desenlace: confirmado» o «desenlace: desmentido»)
ia: si
claves: ["…", "…", "…"]
linkedin: ["…", "…"]      (resumen para LinkedIn: dos o tres párrafos, 300 a 600 caracteres en total)
breves: [{{"titulo": "…", "texto": "…", "estado": "confirmada", "marca": "…"}}]
fuentes: [{{"nombre": "…", "url": "https://…"}}]
---

Texto en Markdown."""
EJEMPLO_NOTAS = """{
  "clase": "noticia | internacional | rumor | analisis",
  "base": "organismo | empresa | varios-medios | un-medio | directorio",
  "fecha_hecho": "AAAA-MM-DD",
  "hechos": [{"dato": "frase completa con su cifra, su unidad y su fecha", "url": "https://página-donde-se-ha-leído"}],
  "fuentes": [{"nombre": "…", "url": "https://…", "tipo": "medio | empresa | organismo"}],
  "breves": [{"base": "…", "fecha_hecho": "AAAA-MM-DD", "hechos": [{"dato": "…", "url": "https://…"}]}],
  "verificacion": {"veredicto": "publicar", "motivo": "…", "personas": []}
}"""


def rama_de(dia: dt.date) -> str:
    return f"claude/edicion-{dia.isoformat()}"


def git(*args, mirar: bool = True) -> str:
    r = subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")
    if mirar and r.returncode:
        raise RuntimeError(f"git {args[0]}: {(r.stderr or r.stdout).strip()[-400:]}")
    return r.stdout.strip() if not r.returncode else ""


def de_hoy(S, solo_diario: bool = False) -> list:
    """Lo que ya hay escrito para hoy. Con solo_diario no cuentan los artículos de reserva."""
    return [p for p in S.posts if p["fecha"] == S.hoy and (not solo_diario or p["categoria"] in diario.DIARIO)]


def entregada(dia: dt.date) -> bool:
    return bool(git("ls-remote", "--heads", "origin", rama_de(dia), mirar=False))


def en_la_web(S) -> bool:
    """Si la web publicada ya enseña todo lo de hoy. Si no se puede mirar, se da por hecho que no."""
    pedido = urllib.request.Request(S.absoluta(f"/datos/actualidad.json?{int(time.time())}"), headers={"User-Agent": "edicion/1.0"})
    try:
        with urllib.request.urlopen(pedido, timeout=20) as r:
            publicado = {p["slug"] for p in json.loads(r.read())["publicaciones"]}
    except (OSError, ValueError, KeyError):
        return False
    return {p["slug"] for p in de_hoy(S)} <= publicado


# ── Para quien escribe ───────────────────────────────────────────────────

def contexto(S) -> str:
    hoy = S.hoy
    if entregada(hoy):
        return f"NADA QUE HACER: la edición de hoy ya está entregada en la rama {rama_de(hoy)}."
    if de_hoy(S):
        archivos = ", ".join(p["archivo"] for p in de_hoy(S))
        if en_la_web(S):
            return f"NADA QUE HACER: la edición de hoy ya está publicada ({archivos})."
        return f"YA ESCRITA: el artículo de hoy se preparó antes ({archivos}). Ejecuta «python3 edicion.py entregar», sin nada más, para que salga a su hora, y termina."
    recientes = [p for p in S.publicadas if p["categoria"] in diario.DIARIO and (hoy - p["fecha"]).days <= control.REPETIR]
    reserva = len(list((RAIZ / "contenido" / "reserva").glob("*.md")))
    t = [f"EDICIÓN DEL {DIAS[hoy.weekday()].upper()}, {fecha_larga(hoy).upper()}",
         f"Artículo: {CONTENIDO}/{hoy.isoformat()}-<direccion>.md\nNotas: {NOTAS}",
         f"Noticias desde el {fecha_larga(hoy - dt.timedelta(days=3))}; si no hay nada que valga la pena, desde el {fecha_larga(hoy - dt.timedelta(days=7))}.",
         f"Sectores que hoy toca mirar con más detalle: {TURNO[hoy.weekday()]}.",
         f"Artículos de reserva: {reserva}.",
         "YA PUBLICADO (no se repite, salvo que haya una novedad clara)\n" + ("\n".join(
             f"- {p['fecha']} [{p['slug']}] {p['titulo']}" + (" · Breves: " + " / ".join(b["titulo"] for b in p["breves"]) if p["breves"] else "")
             for p in recientes) or "- Nada todavía."),
         "SIN CONFIRMAR QUE SEGUIMOS (si se sabe algo más, es noticia)\n" + ("\n".join(f"- [{p['slug']}] {p['titulo']}" for p in S.rumores) or "- Nada."),
         "CABECERA DEL ARTÍCULO\n" + CABECERA.format(hoy=hoy.isoformat(), secciones=", ".join(diario.DIARIO)),
         "NOTAS\n" + EJEMPLO_NOTAS,
         "PÁGINAS QUE SE PUEDEN ENLAZAR (las de cada marca, su tipo y su sector salen con «python3 edicion.py marca»)\n" + "\n".join(
             f"- {u} · {p}" for u, p in [*pauta.PAGINAS, *((s["url"], f"franquicias de {s['nombre'].lower()} (sector: {s['id']})") for s in S.sectores),
                                         *((p["url"], p["titulo"]) for p in S.publicadas if p["categoria"] == "guias")])]
    for i, a in enumerate(pauta.analisis(S), 1):
        t.append(f"ANÁLISIS PREPARADO {i}\nPregunta: {a['pregunta']}\ntema: {a['tema']} · categoria: {a['seccion']} · sector: {a['sector']}\n"
                 + "\n".join(f"- {h}" for h in a["hechos"]) + "\nTabla (la marca va enlazada a su dirección):\n| "
                 + " | ".join(a["columnas"]) + " |\n" + "\n".join(f"| {f[0]} ({f[1]}) | " + " | ".join(f[2:]) + " |" for f in a["filas"])
                 + "\nEnlaces: " + ", ".join(f"{u} ({x})" for u, x in a["enlaces"]))
    return "\n\n".join(t)


def marca(S, nombres: list) -> str:
    def clave(t):
        return re.sub(r"\W+", " ", re.sub(r"['’´`]", "", normalizar(t))).strip()
    t = []
    for n in nombres:
        buscado = clave(n)
        iguales = [f for f in S.franquicias if clave(f["nombre"]) == buscado or f["slug"] == n]
        parecidas = [f for f in S.franquicias if buscado and (f" {buscado} " in f" {clave(f['nombre'])} " or f" {clave(f['nombre'])} " in f" {buscado} ")]
        if not iguales:
            t.append(f"{n}: no está en el directorio." + (" Puede que sea: " + ", ".join(f"{f['nombre']} [{f['slug']}]" for f in parecidas[:6]) if parecidas else ""))
        for f in iguales:
            tipos = [x for x in S.tipos if f in x["marcas"]]
            t.append(f"{f['nombre']} [{f['slug']}] · {f['subsector']} · sector: {f['sector']}\n" + "\n".join(f"- {d}" for d in control.datos_ficha(f) or ["Sin condiciones conocidas"])
                     + "\nEnlaces: " + ", ".join([f["_url"], *(x["url"] for x in tipos), f["_sector"]["url"]]))
    return "\n\n".join(t)


def comprobar(S, ruta: Path) -> int:
    try:
        notas = json.loads((RAIZ / NOTAS).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"No se pueden leer las notas ({NOTAS}): {e}")
        return 1
    malos, leves = control.revisar(S, ruta, notas)
    for titulo, lista in (("ERRORES. Impiden publicar:", malos), ("AVISOS. Corrígelos si puedes:", leves)):
        if lista:
            print(titulo + "\n" + "\n".join(f"- {x}" for x in lista))
    if not malos:
        print("El artículo puede salir.")
    return 1 if malos else 0


def entregar(S, ruta: Path | None) -> int:
    rama = rama_de(S.hoy)
    if entregada(S.hoy):
        print("La edición de hoy ya estaba entregada: no se cambia.")
        return 0
    quien = () if git("config", "user.email", mirar=False) else ("-c", "user.name=Actualidad Franquicias", "-c", "user.email=edicion@users.noreply.github.com")
    if ruta is None:
        if f"{CONTENIDO}/{S.hoy.isoformat()}-" not in git("ls-tree", "-r", "--name-only", "origin/main", "--", f"{CONTENIDO}/"):
            print("No hay ningún artículo de hoy en main: di qué archivo se entrega.")
            return 1
        git("switch", "-C", rama)
        git(*quien, "commit", "--allow-empty", "-m", f"Publicar a su hora la edición del {fecha_larga(S.hoy)}")
        git("push", "origin", f"HEAD:refs/heads/{rama}")
        print("Pedido. GitHub publicará a su hora el artículo que ya estaba en main.")
        return 0
    if comprobar(S, ruta):
        print("No se entrega hasta que no quede ningún error.")
        return 1
    git("switch", "-C", rama)
    git("add", "-f", "--", f"{CONTENIDO}/{ruta.name}", NOTAS)
    git(*quien, "commit", "-m", f"Edición del {fecha_larga(S.hoy)}", "--", f"{CONTENIDO}/{ruta.name}", NOTAS)
    git("push", "origin", f"HEAD:refs/heads/{rama}")
    print(f"Entregada en la rama {rama}. GitHub la publicará a su hora.")
    return 0


# ── Para GitHub ──────────────────────────────────────────────────────────

def esperar(hora: dt.time) -> None:
    ahora = ahora_madrid()
    falta = (ahora.replace(hour=hora.hour, minute=hora.minute, second=0, microsecond=0) - ahora).total_seconds()
    if falta > 0:
        print(f"Son las {ahora:%H:%M} en Madrid. Se espera hasta las {hora:%H:%M}.", flush=True)
        time.sleep(falta)


def al_dia() -> Sitio:
    """Pone la copia de trabajo como está main ahora mismo y la lee."""
    git("fetch", "origin", "+refs/heads/main:refs/remotes/origin/main")
    git("reset", "--hard", "origin/main")
    return Sitio(RAIZ, hoy=ahora_madrid().date())


def leer_entrega(S, rama: str) -> tuple:
    """Artículo y notas de la rama, sin tocar nada más de lo que traiga: ({nombre, texto} o None, errores).
    Sin artículo y sin errores: la rama solo pide publicar lo que ya hay en main."""
    git("fetch", "origin", f"+refs/heads/{rama}:refs/remotes/origin/{rama}")
    hoy, archivos = S.hoy.isoformat(), {}
    for linea in git("-c", "core.quotepath=off", "ls-tree", "-r", "-l", f"origin/{rama}", "--", f"{CONTENIDO}/", NOTAS).splitlines():
        datos, _, ruta = linea.partition("\t")
        modo, _, objeto, peso = datos.split()
        if ruta == NOTAS or ruta.startswith(f"{CONTENIDO}/{hoy}-") and not (RAIZ / ruta).exists():  # lo que ya está en main no cuenta
            archivos[ruta] = (modo, objeto, int(peso) if peso.isdigit() else MAXIMO + 1)
    articulos = [r for r in archivos if r != NOTAS]
    if not articulos and de_hoy(S):
        return None, []
    if len(articulos) != 1 or NOTAS not in archivos:
        return None, [f"La rama trae {len(articulos)} artículos de hoy y {'sus' if NOTAS in archivos else 'ninguna'} notas; se esperaba uno con sus notas."]
    if any(modo != "100644" or peso > MAXIMO for modo, _, peso in archivos.values()):
        return None, ["El artículo o las notas no son archivos normales o pesan demasiado."]
    nombre = articulos[0].rsplit("/", 1)[1]
    texto = git("cat-file", "blob", archivos[articulos[0]][1]).replace("\r\n", "\n") + "\n"
    try:
        notas = json.loads(git("cat-file", "blob", archivos[NOTAS][1]))
    except ValueError as e:
        return None, [f"No se pueden leer las notas: {e}"]
    if not re.fullmatch(r"[a-z0-9-]+\.md", nombre):
        return None, [f"Nombre de archivo no válido: {nombre}"]
    ruta = RAIZ / CONTENIDO / nombre
    ruta.write_text(texto, encoding="utf-8", newline="\n")
    try:
        malos, leves = control.revisar(S, ruta, notas)
    finally:
        ruta.unlink()
    for x in leves:
        print(f"::notice::{x}")
    return {"nombre": nombre, "texto": texto, "ruta": ruta}, malos


def guardar(mensaje: str, escribir) -> bool:
    """Deja en main lo que escriba «escribir(S)», que devuelve False si ya no hace falta. Reintenta si main se mueve."""
    for intento in range(4):
        S = al_dia()
        if escribir(S) is False:
            return False
        git("add", "-A", "contenido")
        git("-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
            "commit", "-m", mensaje)
        try:
            git("push", "origin", "HEAD:main")
            return True
        except RuntimeError as e:
            print(e)
            time.sleep(5 * (intento + 1))
    raise RuntimeError("No se ha podido guardar en main.")


def avisar_salida(clave: str, valor: str) -> None:
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"{clave}={valor}\n")
    print(f"{clave}={valor}")


def publicar_entrega(rama: str, hora: dt.time | None) -> bool:
    """Comprueba la edición de la rama y la deja en main a su hora. False si no se puede publicar."""
    S = al_dia()
    entrega, malos = (None, []) if de_hoy(S, solo_diario=True) else leer_entrega(S, rama)
    if entrega is None and not malos:
        # Escrita antes de hoy o ya guardada: solo falta que la web se regenere a su hora
        print("La edición de hoy ya está en main.")
        if hora:
            esperar(hora)
        return True
    if malos:
        print("::error::La edición no pasa el control: " + " ".join(malos))
        if entrega:
            print("---- Artículo rechazado ----\n" + entrega["texto"])
        return False
    print(f"La edición «{entrega['nombre']}» pasa el control.", flush=True)
    if hora:
        esperar(hora)

    def escribir(S):
        if de_hoy(S, solo_diario=True):
            return False
        momento = max(f"{ahora_madrid():%H:%M}", "07:59")
        cabecera, cuerpo = entrega["texto"].split("\n---\n", 1)
        cabecera = re.sub(r"(?m)^hora:.*\n?", "", cabecera).rstrip()
        entrega["ruta"].write_text(f"{cabecera}\nhora: {momento}\n---\n{cuerpo}", encoding="utf-8", newline="\n")
    guardar(f"Edición del {fecha_larga(S.hoy)}", escribir)
    return True


def recibir(rama: str) -> int:
    if not re.fullmatch(r"claude/edicion-\d{4}-\d\d-\d\d", rama) or rama != rama_de(ahora_madrid().date()):
        print(f"::warning::La rama {rama} no es la de la edición de hoy: no se hace nada.")
        return 0
    bien = publicar_entrega(rama, SALIDA)
    avisar_salida("publicar", "si" if bien else "no")
    git("push", "origin", "--delete", rama, mirar=False)  # así, si algo falló, se puede entregar otra
    return 0 if bien else 1


def red() -> int:
    """Red de seguridad. La lanza la hora programada de GitHub, que se retrasa mucho, así que hay varias a lo largo de la
    noche: la que cae cerca de las 08:20 espera hasta entonces y las demás no hacen nada."""
    ahora = ahora_madrid()
    if (dt.datetime.combine(ahora.date(), REPASO, ahora.tzinfo) - ahora).total_seconds() > 150 * 60:
        print(f"Son las {ahora:%H:%M} en Madrid: todavía es pronto.")
        return 0

    def en_main(S) -> bool:
        """Si lo de hoy está en main, se encarga de que también esté en la web."""
        if not de_hoy(S):
            return False
        if en_la_web(S):
            print("La edición de hoy ya ha salido.")
        else:
            print("La edición de hoy está en main y falta en la web.")
            esperar(SALIDA)
            avisar_salida("publicar", "si")
        return True
    if en_main(al_dia()):
        return 0
    esperar(REPASO)
    S = al_dia()
    if en_main(S):
        return 0
    if entregada(S.hoy) and publicar_entrega(rama_de(S.hoy), None):
        git("push", "origin", "--delete", rama_de(S.hoy), mirar=False)
        avisar_salida("publicar", "si")
        return 0

    def reserva(S):
        r = subprocess.run([sys.executable, "reserva.py", "--ahora"], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")
        print(r.stdout, r.stderr)
        return bool(git("status", "--porcelain", "--", "contenido"))
    if guardar("Publica el artículo de reserva de hoy", reserva):
        avisar_salida("publicar", "si")
    return 0


def main() -> int:
    for f in (sys.stdout, sys.stderr):
        try:
            f.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    orden, args = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if orden in ("recibir", "red"):
        if os.environ.get("GITHUB_ACTIONS") != "true":
            print("Esto solo lo ejecuta GitHub: deja la copia de trabajo como está main.")
            return 2
        return red() if orden == "red" else recibir(args[0])
    hoy = ahora_madrid().date()
    if len(args) > 1 and args[-2] == "--fecha" and orden != "entregar":
        hoy, args = dt.date.fromisoformat(args[-1]), args[:-2]
    S = Sitio(RAIZ, hoy=hoy)
    if orden == "contexto":
        print(contexto(S))
        return 0
    if orden == "marca" and args:
        print(marca(S, args))
        return 0
    if orden == "entregar" and not args:
        return entregar(S, None)
    if orden in ("comprobar", "entregar") and len(args) == 1:
        ruta = RAIZ / CONTENIDO / Path(args[0]).name
        if not ruta.is_file():
            print(f"No existe {CONTENIDO}/{ruta.name}.")
            return 1
        return comprobar(S, ruta) if orden == "comprobar" else entregar(S, ruta)
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
