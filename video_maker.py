"""Editor automático 720x1280 para TikTok: clips -> composición con Pillow -> ffmpeg.

Flujo: voz (edge-tts) -> clips (YouTube / Reddit / propios / capturas) -> cortes sincronizados con
los juegos que nombra la voz -> render -> informe de clips (log + informe_clips.txt).
"""
import os
import re
import io
import glob
import json
import math
import time
import wave
import random
import shutil
import hashlib
import asyncio
import tempfile
import subprocess
from difflib import SequenceMatcher

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

from menciones import menciones, juegos_por_bloque, bloques_top

W, H, FPS, SR = 720, 1280, 30, 44100
DUR_CIERRE = 4.0
HISTORIAL_FILE = "historial.json"
INFORME_FILE = "informe_clips.txt"
VOCES = ["es-MX-JorgeNeural", "es-MX-DarianNeural", "es-ES-AlvaroNeural"]
LANCZOS = Image.Resampling.LANCZOS
BILINEAR = Image.Resampling.BILINEAR
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}

# Zonas seguras: el panel de gameplay queda libre; textos arriba (gancho/etiquetas) y abajo (subtítulos)
PANEL_W, PANEL_X = 672, 24
ALTO_GOLDHEN, ALTO_JUEGO = 504, 560
PANEL_CENTRO_Y = 590
SUBS_CENTRO_Y = 955
WA_Y = 1058

TEMAS = {  # caja = fondo de la palabra activa, activa = color de esa palabra
    "noticiero": {"caja": (215, 20, 45), "activa": (255, 230, 0), "borde": (255, 230, 0)},
    "top3": {"caja": (115, 35, 215), "activa": (0, 240, 255), "borde": (0, 240, 255)},
    "mitos": {"caja": (215, 20, 125), "activa": (255, 235, 40), "borde": (255, 235, 40)},
}

ETIQUETAS_CATEGORIA = {
    "rendimiento_60fps": "MÁS FLUIDEZ • 60 FPS",
    "cuidado_consola": "CUIDA TU CONSOLA",
    "cooperativo": "PARA JUGAR DE A DOS",
    "joyas_ps4": "JOYAS DE PS4",
    "clasicos_ps3": "CLÁSICOS DE PS3",
    "retas_locales": "RETAS EN CASA",
    "coop_4_mandos": "TOP 3 • HASTA 4 MANDOS",
    "terror": "TOP 3 • TERROR",
    "historias_largas": "TOP 3 • CAMPAÑAS LARGAS",
    "joyas_ocultas": "TOP 3 • JOYAS OCULTAS",
    "parejas": "TOP 3 • EN PAREJA",
}

REACCIONES = {
    "noticiero": ["Ojo con esto", "Apunta el dato"],
    "top3": ["¿Cuál jugaste?", "Guarda el video"],
    "mitos": ["Te lo aclaro", "Pregunta sin roche"],
}

CONSULTAS_GOLDHEN = [
    "PS4 GoldHEN menu",
    "GoldHEN cheat menu PS4 gameplay",
    "PS4 GoldHEN loaded notification",
    "GoldHEN Package Installer PS4",
    "PS4 GoldHEN game running",
    "PS4 homebrew store GoldHEN",
]
CONSULTAS_HEN = ["PS3 HEN multiman menu", "PS3 HEN XMB games"]
CONSULTAS_REDDIT = ["goldhen", "goldhen cheats", "ps4 jailbreak goldhen menu"]
EXIGIR_GOLDHEN = r"hen\b|goldhen|homebrew|package installer|multiman|jailbreak"

# Para todo clip: nada de online/tráilers/otras consolas ni números de versión
TITULOS_PROHIBIDOS = re.compile(
    r"online|trailer|teaser|reaction|warzone|fortnite|gta|switch|nintendo|firmware|\b\d{1,2}\.\d{2}\b|psn|"
    r"ranked|nsfw",
    re.IGNORECASE)
# Solo para gameplay: los tutoriales traen cámara, menús con versiones y charla
TITULOS_TUTORIAL = re.compile(r"how to|tutorial|c[oó]mo |guide|review|an[aá]lisis", re.IGNORECASE)


# ---------------------------------------------------------------- informe de clips
class Informe:
    def __init__(self):
        self.lineas = []
        self.yt = {"busquedas": 0, "ok": 0, "bloqueos": 0, "vacias": 0}
        self.reddit = "sin intentar"
        self.ddg = "sin intentar"
        self.error_yt = ""
        self.sync = []
        self.goldhen = []
        self.juegos = []
        self.locales = []

    def log(self, msg):
        print(msg)

    def texto(self):
        yt = self.yt
        estado = "BLOQUEADO por YouTube (bot check)" if yt["bloqueos"] else (
            "sin resultados" if yt["busquedas"] and not yt["ok"] else "OK" if yt["ok"] else "sin intentar")
        origen = lambda rs: ", ".join(f"{r['origen']}" + (f" ({r['juego']})" if r.get("juego") else "")
                                      for r in rs) or "ninguno"
        n_gh = len(self.goldhen)
        lineas = [
            "=== INFORME DE CLIPS ===",
            f"YouTube: {estado} | búsquedas {yt['busquedas']}, clips bajados {yt['ok']}, bloqueos {yt['bloqueos']}",
        ]
        if self.error_yt:
            lineas.append(f"  último error yt-dlp: {self.error_yt}")
        lineas += [
            f"Reddit: {self.reddit}",
            f"Fotos DuckDuckGo: {self.ddg}",
            f"GoldHEN/HEN en pantalla: {n_gh} clip(s) -> {origen(self.goldhen)}"
            + ("" if n_gh >= 2 else "  ⚠ MENOS DE 2"),
            f"Gameplay por juego: {origen(self.juegos)}",
            f"Clips propios usados (rotación): {', '.join(os.path.basename(x) for x in self.locales) or 'ninguno'}",
        ]
        lineas += ["Sincronía voz-clip:"] + [f"  {s}" for s in self.sync] if self.sync else []
        return "\n".join(lineas)

    def guardar(self):
        txt = self.texto()
        print("\n" + txt + "\n")
        with open(INFORME_FILE, "w", encoding="utf-8") as f:
            f.write(txt + "\n")
        resumen = os.environ.get("GITHUB_STEP_SUMMARY")
        if resumen:
            with open(resumen, "a", encoding="utf-8") as f:
                f.write("### Informe de clips\n```\n" + txt + "\n```\n")


INFORME = Informe()


# ---------------------------------------------------------------- utilidades
def leer_historial():
    try:
        with open(HISTORIAL_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def actualizar_historial(**cambios):
    data = leer_historial()
    data.update(cambios)
    with open(HISTORIAL_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def ids_usados():
    h = leer_historial()
    return set(h.get("youtube_ids", [])) | set(h.get("clips_usados", []))


def registrar_clip(clip_id):
    h = leer_historial()
    ids = [i for i in h.get("youtube_ids", []) if i != clip_id] + [clip_id]
    todos = [i for i in h.get("clips_usados", []) if i != clip_id] + [clip_id]
    # "clips_usados" guarda memoria larga aunque otros módulos recorten "youtube_ids"
    actualizar_historial(youtube_ids=ids[-80:], clips_usados=todos[-500:])


def fuente(tam):
    propias = sorted(glob.glob("fonts/*.ttf"))
    for ruta in propias + ["DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        try:
            return ImageFont.truetype(ruta, tam)
        except OSError:
            continue
    return ImageFont.load_default(tam)


def dibujar_texto_ajustado(draw, centro, texto, tam, ancho_max, fill, borde=0, color_borde=(0, 0, 0)):
    """Reduce la fuente hasta que el texto (con su contorno) quepa en ancho_max."""
    f = fuente(tam)
    while tam > 12 and draw.textlength(texto, font=f) + 2 * borde > ancho_max:
        tam -= 2
        f = fuente(tam)
    draw.text(centro, texto, font=f, fill=fill, anchor="mm", stroke_width=borde, stroke_fill=color_borde)


def partir_lineas(draw, texto, f, ancho):
    lineas, actual = [], ""
    for p in texto.split():
        prueba = f"{actual} {p}".strip()
        if draw.textlength(prueba, font=f) <= ancho or not actual:
            actual = prueba
        else:
            lineas.append(actual)
            actual = p
    return lineas + [actual]


def duracion_media(ruta):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", ruta],
        capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def dimensiones(ruta):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
         "-of", "csv=p=0", ruta], capture_output=True, text=True)
    try:
        ancho, alto = r.stdout.strip().split(",")[:2]
        return int(ancho), int(alto)
    except ValueError:
        return 0, 0


def clip_utilizable(ruta, foto=False):
    """Rechaza clips rotos, muy cortos o mayormente negros/lisos."""
    if dimensiones(ruta)[0] == 0:
        return False
    dur = 5.0 if foto else duracion_media(ruta)
    if dur < 2.0:
        return False
    malos = 0
    for frac in (0.15, 0.5, 0.85):
        cmd = ["ffmpeg", "-v", "error"] + ([] if foto else ["-ss", str(dur * frac)]) + [
            "-i", ruta, "-frames:v", "1", "-vf", "scale=64:64", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
        px = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.uint8)
        if px.size == 0 or px.mean() < 18 or px.std() < 9:
            malos += 1
    return malos < 2


# ---------------------------------------------------------------- voz
def limpiar_texto(texto):
    return re.sub(r"[^\w\s.,:;¡!¿?\-]", "", texto).strip()


async def generar_audio_con_tiempos(texto, archivo_salida):
    import edge_tts
    rate = random.choice(["+4%", "+6%", "+8%"])
    for voz in random.sample(VOCES, len(VOCES)):
        try:
            try:
                com = edge_tts.Communicate(texto, voz, rate=rate, boundary="WordBoundary")
            except TypeError:  # versiones antiguas de edge-tts
                com = edge_tts.Communicate(texto, voz, rate=rate)
            tiempos = []
            with open(archivo_salida, "wb") as f:
                async for chunk in com.stream():
                    if chunk["type"] == "audio":
                        f.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        ini = chunk["offset"] / 1e7
                        tiempos.append({"palabra": chunk["text"], "inicio": ini,
                                        "fin": ini + chunk["duration"] / 1e7})
            if os.path.getsize(archivo_salida) > 1000:
                print(f"Voz: {voz} ({rate}) | palabras sincronizadas: {len(tiempos)}")
                return tiempos
        except Exception as e:
            print(f"Advertencia con voz {voz}: {e}")
    raise RuntimeError("No se pudo generar la locución.")


def tiempos_estimados(texto, duracion):
    palabras = texto.split()
    pesos = [len(p) + 2 for p in palabras]
    t, salida = 0.0, []
    for p, peso in zip(palabras, pesos):
        d = duracion * peso / sum(pesos)
        salida.append({"palabra": p.strip(".,:;¡!¿?"), "inicio": t, "fin": t + d})
        t += d
    return salida


# ---------------------------------------------------------------- descarga de clips
class Descargador:
    def __init__(self, carpeta):
        self.carpeta = carpeta
        self.bloqueos = 0
        self.limite = time.time() + 420  # máximo 7 min descargando
        self.usados = ids_usados()
        self.base = ["yt-dlp", "--force-ipv4", "--no-playlist", "--socket-timeout", "20"]
        cookies = os.environ.get("YT_COOKIES", "").strip()
        if cookies:
            ruta = os.path.join(carpeta, "cookies.txt")
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(cookies + "\n")
            self.base += ["--cookies", ruta]
            print("yt-dlp: usando cookies de YT_COOKIES")

    def activo(self):
        return self.bloqueos < 3 and time.time() < self.limite and shutil.which("yt-dlp") is not None

    def ejecutar(self, args, timeout):
        try:
            r = subprocess.run(self.base + args, capture_output=True, text=True, timeout=timeout)
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            INFORME.error_yt = type(e).__name__
            print(f"[yt-dlp] {type(e).__name__}")
            return None
        if r.returncode != 0:
            errores = [l for l in r.stderr.splitlines() if l.startswith("ERROR")]
            INFORME.error_yt = (errores[-1] if errores else r.stderr[-200:]).strip()[:220]
            print(f"[yt-dlp] {INFORME.error_yt}")
            if "not a bot" in r.stderr or "Sign in" in r.stderr:
                self.bloqueos += 1
                INFORME.yt["bloqueos"] += 1
            return None
        self.bloqueos = 0
        return r.stdout

    def buscar(self, consulta, exigir=None, gameplay=True):
        """Descarga 9 s del primer resultado nuevo y válido. Devuelve la ruta o None."""
        if not self.activo():
            return None
        INFORME.yt["busquedas"] += 1
        salida = self.ejecutar(["--flat-playlist", "-J", f"ytsearch15:{consulta}"], 45)
        if not salida:
            return None
        candidatos = []
        for e in json.loads(salida).get("entries", []):
            titulo, dur = e.get("title") or "", e.get("duration") or 0
            if (not e.get("id") or e["id"] in self.usados or TITULOS_PROHIBIDOS.search(titulo)
                    or (gameplay and TITULOS_TUTORIAL.search(titulo))
                    or not 30 <= dur <= 3600 or (exigir and not re.search(exigir, titulo, re.I))):
                continue
            candidatos.append(e)
        if not candidatos:
            INFORME.yt["vacias"] += 1
            print(f"[yt-dlp] sin candidatos nuevos para: {consulta}")
            return None
        random.shuffle(candidatos)

        for e in candidatos[:3]:
            if not self.activo():
                break
            vid, dur = e["id"], e["duration"]
            inicio = int(dur * random.uniform(0.2, 0.7))
            base = os.path.join(self.carpeta, f"yt_{vid}")
            ok = self.ejecutar(
                ["--download-sections", f"*{inicio}-{inicio + 9}",
                 "-f", "bv*[height<=720]/b[height<=720]", "-o", base + ".%(ext)s",
                 f"https://www.youtube.com/watch?v={vid}"], 120)
            archivos = [a for a in glob.glob(base + ".*") if not a.endswith((".part", ".ytdl"))]
            if ok is not None and archivos and clip_utilizable(archivos[0]):
                registrar_clip(vid)
                self.usados.add(vid)
                INFORME.yt["ok"] += 1
                print(f"[OK YouTube Nuevo ({vid})] {consulta} | {e.get('title', '')[:70]}")
                return archivos[0]
        return None


def buscar_reddit(carpeta, usados, necesarios):
    """Respaldo: videos de Reddit (descarga directa, sin yt-dlp). Suele fallar desde IPs de servidores."""
    salida = []
    for q in random.sample(CONSULTAS_REDDIT, len(CONSULTAS_REDDIT)):
        if len(salida) >= necesarios:
            break
        try:
            r = requests.get("https://www.reddit.com/search.json", headers=UA, timeout=15,
                             params={"q": q, "sort": "relevance", "t": "year", "limit": 25,
                                     "raw_json": 1, "type": "link"})
            if r.status_code != 200:
                INFORME.reddit = f"bloqueado/HTTP {r.status_code}"
                print(f"[Reddit] HTTP {r.status_code}")
                return salida
            posts = [c["data"] for c in r.json()["data"]["children"]]
        except Exception as e:
            INFORME.reddit = f"error: {type(e).__name__}"
            print(f"[Reddit] {e}")
            return salida
        random.shuffle(posts)
        for d in posts:
            media = (d.get("secure_media") or {}).get("reddit_video")
            vid = f"reddit_{d.get('id')}"
            titulo = d.get("title", "")
            if (not media or d.get("over_18") or vid in usados or TITULOS_PROHIBIDOS.search(titulo)
                    or not re.search(EXIGIR_GOLDHEN, titulo, re.I) or media.get("duration", 0) < 4):
                continue
            ruta = os.path.join(carpeta, vid + ".mp4")
            try:
                with requests.get(media["fallback_url"], headers=UA, timeout=30, stream=True) as v:
                    v.raise_for_status()
                    peso = 0
                    with open(ruta, "wb") as f:
                        for bloque in v.iter_content(1 << 16):
                            peso += len(bloque)
                            if peso > 60_000_000:
                                raise RuntimeError("archivo demasiado grande")
                            f.write(bloque)
            except Exception as e:
                print(f"[Reddit] descarga fallida: {e}")
                continue
            if clip_utilizable(ruta):
                registrar_clip(vid)
                usados.add(vid)
                salida.append({"ruta": ruta, "tipo": "video", "goldhen": True, "origen": "reddit"})
                INFORME.reddit = f"OK ({len(salida)} clip)"
                print(f"[OK Reddit ({vid})] {titulo[:70]}")
                if len(salida) >= necesarios:
                    break
    if not salida and INFORME.reddit == "sin intentar":
        INFORME.reddit = "sin resultados útiles"
    return salida


def buscar_fotos_goldhen(carpeta, usados, necesarios):
    """Último respaldo: capturas de GoldHEN vía DuckDuckGo Imágenes (se animan con paneo)."""
    salida = []
    try:
        s = requests.Session()
        s.headers.update(UA)
        q = "GoldHEN PS4 menu screenshot"
        home = s.get("https://duckduckgo.com/", params={"q": q, "iax": "images", "ia": "images"}, timeout=15)
        vqd = re.search(r'vqd=["\']?([\d-]+)', home.text)
        if not vqd:
            INFORME.ddg = f"sin token (HTTP {home.status_code})"
            return salida
        r = s.get("https://duckduckgo.com/i.js", timeout=15, headers={"Referer": "https://duckduckgo.com/"},
                  params={"l": "us-en", "o": "json", "q": q, "vqd": vqd.group(1), "f": ",,,,,", "p": "1"})
        if r.status_code != 200:
            INFORME.ddg = f"HTTP {r.status_code}"
            return salida
        items = r.json().get("results", [])
    except Exception as e:
        INFORME.ddg = f"error: {type(e).__name__}"
        print(f"[DDG] {e}")
        return salida
    random.shuffle(items)
    for it in items:
        if len(salida) >= necesarios:
            break
        url, titulo = it.get("image", ""), it.get("title", "")
        clave = "img_" + hashlib.md5(url.encode()).hexdigest()[:12]
        if (not url or clave in usados or TITULOS_PROHIBIDOS.search(titulo)
                or it.get("width", 0) < 800 or not re.search(r"hen|ps4|ps3", titulo, re.I)):
            continue
        try:
            datos = requests.get(url, headers=UA, timeout=15).content
            img = Image.open(io.BytesIO(datos)).convert("RGB")
            if not 1.2 <= img.width / img.height <= 2.1 or img.height < 450:
                continue
            ruta = os.path.join(carpeta, clave + ".jpg")
            img.save(ruta, quality=92)
        except Exception:
            continue
        if clip_utilizable(ruta, foto=True):
            registrar_clip(clave)
            usados.add(clave)
            salida.append({"ruta": ruta, "tipo": "foto", "goldhen": True, "origen": "ddg"})
    INFORME.ddg = f"OK ({len(salida)} imagen)" if salida else "sin imágenes útiles"
    return salida


def capturas_steam(juego, carpeta, maximo=2):
    """Respaldo de gameplay sin tráilers: capturas reales del juego, animadas con paneo."""
    salida = []
    try:
        r = requests.get("https://store.steampowered.com/api/storesearch/",
                         params={"term": juego, "l": "english", "cc": "US"}, timeout=10)
        items = r.json().get("items", [])
        item = next((i for i in items if juego.lower().split(":")[0] in i["name"].lower()
                     or SequenceMatcher(None, juego.lower(), i["name"].lower()).ratio() > 0.6), None)
        if not item:
            return salida
        app = str(item["id"])
        d = requests.get("https://store.steampowered.com/api/appdetails",
                         params={"appids": app, "l": "english"}, timeout=10).json()
        tomas = d[app]["data"].get("screenshots", [])
        for n, toma in enumerate(random.sample(tomas, min(maximo, len(tomas)))):
            img = requests.get(toma["path_full"], timeout=15).content
            ruta = os.path.join(carpeta, f"steam_{app}_{n}.jpg")
            Image.open(io.BytesIO(img)).convert("RGB").save(ruta)
            salida.append({"ruta": ruta, "tipo": "foto", "goldhen": False, "origen": "steam", "juego": juego})
    except Exception as e:
        print(f"[Steam] {juego}: {e}")
    return salida


def clips_locales_rotados(cantidad):
    """Tus clips reales de .github/clips, rotados: primero los que más tiempo llevan sin salir."""
    rutas = []
    for patron in (".github/clips/*", "clips/*"):
        rutas += [r for r in glob.glob(patron) if r.lower().endswith((".mp4", ".mov", ".mkv", ".webm"))]
    rutas = [r for r in sorted(set(rutas)) if clip_utilizable(r)]
    usados = leer_historial().get("locales_usados", [])
    rutas.sort(key=lambda r: (usados.index(r) if r in usados else -1, random.random()))
    elegidos = rutas[:cantidad]
    if elegidos:
        nuevo = [u for u in usados if u not in elegidos and os.path.exists(u)] + elegidos
        actualizar_historial(locales_usados=nuevo[-60:])
    return elegidos


def obtener_recursos_visuales(datos, carpeta, tiempos=None):
    juegos = [j for j in datos.get("juegos_visuales", []) if "gta" not in j.lower()]
    if tiempos:  # solo se descargan los juegos que la voz nombra (en ese orden); el resto, si faltan clips
        nombrados = menciones([t["palabra"] for t in tiempos], juegos)
        orden = sorted(nombrados, key=nombrados.get)
        juegos = orden + [j for j in juegos if j not in orden] if len(orden) < 3 else orden
    es_ps3 = "ps3" in f"{datos.get('categoria', '')} {datos.get('tema_novedad', '')}".lower()
    consola = "PS3" if es_ps3 else "PS4"
    dl = Descargador(carpeta)
    usados = dl.usados

    # 1) GoldHEN/HEN reales de internet (YouTube) -> 2) Reddit -> 3) tus clips -> 4) capturas
    goldhen = []
    consultas = random.sample(CONSULTAS_GOLDHEN, len(CONSULTAS_GOLDHEN))
    for q in (CONSULTAS_HEN if es_ps3 else []) + consultas:
        if len(goldhen) >= 2 or not dl.activo():
            break
        ruta = dl.buscar(q, exigir=EXIGIR_GOLDHEN, gameplay=False)
        if ruta:
            goldhen.append({"ruta": ruta, "tipo": "video", "goldhen": True, "origen": "youtube"})
    if len(goldhen) < 2:
        goldhen += buscar_reddit(carpeta, usados, 2 - len(goldhen))

    # Gameplay: un clip por juego, en el orden en que la voz los nombra
    gameplay = {}
    for juego in juegos[:4]:
        ruta = dl.buscar(f"{juego} {consola} gameplay no commentary")
        if ruta:
            gameplay[juego] = {"ruta": ruta, "tipo": "video", "goldhen": False, "origen": "youtube", "juego": juego}
        else:
            fotos = capturas_steam(juego, carpeta)
            if fotos:
                gameplay[juego] = fotos[0]
    for q in datos.get("busquedas_youtube", []):
        if len(gameplay) >= 3 or not dl.activo():
            break
        ruta = dl.buscar(q)
        if ruta:
            gameplay[f"extra {len(gameplay)}"] = {"ruta": ruta, "tipo": "video", "goldhen": False,
                                                 "origen": "youtube", "juego": None}

    # Tus clips: rotación inteligente. Si faltan GoldHEN de internet, cuentan como GoldHEN reales.
    propios = clips_locales_rotados(2)
    locales = []
    for r in propios:
        es_gh = re.search(r"goldhen|(^|[^a-z])hen([^a-z]|$)", os.path.basename(r).lower()) is not None
        locales.append({"ruta": r, "tipo": "video", "goldhen": es_gh, "origen": "local"})
    if len(goldhen) + sum(l["goldhen"] for l in locales) < 2:
        for l in locales:
            l["goldhen"] = True
    goldhen += [l for l in locales if l["goldhen"]]
    if len(goldhen) < 2:
        goldhen += buscar_fotos_goldhen(carpeta, usados, 2 - len(goldhen))

    INFORME.goldhen = goldhen
    INFORME.juegos = [g for g in gameplay.values()]
    INFORME.locales = propios
    if dl.bloqueos >= 3:
        print("AVISO: YouTube bloqueó la IP del servidor (bot check). Considera el secreto YT_COOKIES.")
    return {"goldhen": goldhen, "juegos": gameplay, "locales": locales}


# ---------------------------------------------------------------- plan de cortes sincronizado
def unicos(recs):
    vistos, salida = set(), []
    for r in recs:
        if r["ruta"] not in vistos:
            vistos.add(r["ruta"])
            salida.append(r)
    return salida


def dividir(largo):
    """Reparte 'largo' segundos en cortes de 1.5 a 2.3 s con ritmo irregular."""
    if largo < 1.8:
        return [largo]
    n = max(1, round(largo / 1.9))
    for candidato in (n, n + 1, n - 1):
        if candidato < 1:
            continue
        for _ in range(12):
            pesos = [random.uniform(0.9, 1.1) for _ in range(candidato)]
            partes = [largo * p / sum(pesos) for p in pesos]
            if all(1.5 <= x <= 2.3 for x in partes):
                return partes
    n = max(1, math.ceil(largo / 2.3))
    return [largo / n] * n


def planificar_cortes(principal, tiempos, recursos, formato, juegos):
    palabras = [t["palabra"] for t in tiempos]
    con_clip = {j: r for j, r in recursos["juegos"].items() if j in juegos}

    anclas = []  # (segundo, juego): desde ahí se muestra el clip de ESE juego
    if formato == "top3":
        for idx, n, j in juegos_por_bloque(palabras, list(con_clip)):
            if j:
                anclas.append((tiempos[idx]["inicio"], j, f"Número {n}"))
    if not anclas:
        for j, idx in sorted(menciones(palabras, list(con_clip)).items(), key=lambda x: x[1]):
            anclas.append((max(0.0, tiempos[idx]["inicio"] - 0.3), j, "mención"))
    depurado = []
    for a in sorted(anclas):
        if not depurado or a[0] - depurado[-1][0] >= 0.75:
            depurado.append(a)
    anclas = depurado

    todos_juegos = unicos(list(con_clip.values()))
    pool_apertura = unicos(recursos["goldhen"] + todos_juegos + recursos["locales"]) or []
    pool_cortes = unicos(
        [x for par in zip(recursos["goldhen"], recursos["locales"]) for x in par]
        + recursos["goldhen"] + recursos["locales"]) or pool_apertura

    segmentos = []
    if not anclas:
        segmentos.append((0.0, principal, None, "general"))
    else:
        if anclas[0][0] > 1.2:
            segmentos.append((0.0, anclas[0][0], None, "apertura"))
        else:
            anclas[0] = (0.0,) + anclas[0][1:]
        for i, (t, j, motivo) in enumerate(anclas):
            fin = anclas[i + 1][0] if i + 1 < len(anclas) else principal
            segmentos.append((t, fin, j, motivo))

    cortes, usos, giro = [], {}, 0
    for ini, fin, juego, motivo in segmentos:
        t = ini
        for k, dur in enumerate(dividir(fin - ini)):
            if juego:
                if k < 2 or not pool_cortes:
                    rec = con_clip[juego]            # primero, el juego nombrado (2 cortes)
                elif (k - 2) % 2 == 0:
                    rec = pool_cortes[giro % len(pool_cortes)]  # luego un cameo GoldHEN/propio...
                    giro += 1
                else:
                    rec = con_clip[juego]            # ...y vuelve al juego
            else:
                pool = pool_apertura if motivo in ("apertura", "general") else pool_cortes
                rec = pool[(k + giro) % len(pool)] if pool else None
            nombre = juego if (juego and rec is con_clip.get(juego)) else None
            cortes.append({"ini": t, "fin": t + dur, "rec": rec, "juego": nombre,
                           "uso": usos.get(rec["ruta"] if rec else "", 0),
                           "efecto": ["punch", "paneo_der", "punch", "paneo_izq"][len(cortes) % 4]})
            usos[rec["ruta"] if rec else ""] = cortes[-1]["uso"] + 1
            t += dur
        cortes[-1]["fin"] = fin
    cortes[-1]["fin"] = principal
    for i, c in enumerate(cortes):  # momento en que cambia la etiqueta de arriba (para animarla)
        c["chip_ini"] = c["ini"] if i == 0 or c["juego"] != cortes[i - 1]["juego"] else cortes[i - 1]["chip_ini"]

    for ini, fin, juego, motivo in segmentos:
        if juego:
            INFORME.sync.append(f"{ini:5.1f}s-{fin:5.1f}s  {motivo:9s} -> {juego} "
                                f"[{con_clip[juego]['origen']}]")
    faltan = [j for j in juegos[:3] if j not in con_clip]
    if faltan:
        INFORME.sync.append("sin clip de ese juego (usa GoldHEN/propio en su lugar): " + ", ".join(faltan))
    return cortes


def leer_segmento(corte, n_frames):
    """Devuelve (frames ampliados 12%, tamaño de salida, es_vertical)."""
    rec = corte["rec"]
    if rec is None:
        return [Image.new("RGB", (W, H), (12, 16, 32))], (W, H), True
    ancho, alto = dimensiones(rec["ruta"])
    vertical = alto > ancho
    salida = (W, H) if vertical else (PANEL_W, ALTO_GOLDHEN if rec.get("goldhen") else ALTO_JUEGO)
    gw, gh = int(salida[0] * 1.12) // 2 * 2, int(salida[1] * 1.12) // 2 * 2
    vf = f"scale={gw}:{gh}:force_original_aspect_ratio=increase,crop={gw}:{gh}"
    entrada = ["-i", rec["ruta"]]
    if rec["tipo"] != "foto":
        dur, largo = duracion_media(rec["ruta"]), n_frames / FPS
        margen = max(0.0, dur - largo - 0.1)
        inicio = (corte["uso"] * 2.6 + random.uniform(0, 0.8)) % margen if margen > 0 else 0.0
        entrada = ["-stream_loop", "-1", "-ss", f"{inicio:.2f}"] + entrada
        vf = f"fps={FPS},{vf}"
    limite = 1 if rec["tipo"] == "foto" else n_frames
    r = subprocess.run(["ffmpeg", "-v", "error", *entrada, "-an", "-vf", vf, "-frames:v", str(limite),
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    paso = gw * gh * 3
    frames = [Image.frombuffer("RGB", (gw, gh), r.stdout[k:k + paso], "raw", "RGB", 0, 1)
              for k in range(0, len(r.stdout) - paso + 1, paso)]
    if not frames:
        print(f"Advertencia: no se pudo leer {rec['ruta']}")
        return [Image.new("RGB", (W, H), (12, 16, 32))], (W, H), True
    return frames, salida, vertical


def componer_fondo(img, salida, vertical, t_local, dur, efecto, borde):
    gw, gh = img.size
    p = min(1.0, t_local / max(dur, 0.1))
    zoom, dx = 1.04 + 0.04 * p, 0.0
    if efecto == "punch":
        zoom = 1.02 + 0.09 * math.exp(-t_local * 12) + 0.03 * p
    else:
        dx = (p - 0.5) * (1 if efecto == "paneo_der" else -1)
    cw, ch = min(gw, gw * 1.02 / zoom), min(gh, gh * 1.02 / zoom)
    x = (gw - cw) * (0.5 + dx)
    y = (gh - ch) / 2
    panel = img.resize(salida, BILINEAR, box=(x, y, x + cw, y + ch))
    if vertical:
        return panel
    pw, ph = panel.size
    franja = ph * W / H
    fondo = panel.resize((27, 48), BILINEAR, box=((pw - franja) / 2, 0, (pw + franja) / 2, ph))
    fondo = ImageEnhance.Brightness(fondo.resize((W, H), Image.Resampling.BICUBIC)).enhance(0.38)
    arriba = PANEL_CENTRO_Y - ph // 2
    d = ImageDraw.Draw(fondo)
    d.rounded_rectangle([PANEL_X - 5, arriba - 5, PANEL_X + pw + 4, arriba + ph + 4], radius=30, fill=borde)
    mascara = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mascara).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=26, fill=255)
    fondo.paste(panel, (PANEL_X, arriba), mascara)
    return fondo


_ACABADO = {}


def acabado(img, n):
    """Viñeta suave + grano de película: quita el aspecto 'plano' de render digital."""
    if not _ACABADO:
        yy, xx = np.mgrid[0:H, 0:W]
        r2 = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
        _ACABADO["vig"] = (256 * (1 - 0.20 * np.clip(r2 / 2, 0, 1))).astype(np.int16)[..., None]
        rng = np.random.default_rng(7)
        _ACABADO["grano"] = [rng.integers(-3, 4, (H, W, 1)).astype(np.int16) for _ in range(6)]
    a = np.asarray(img, dtype=np.int16)
    a = ((a * _ACABADO["vig"]) >> 8) + _ACABADO["grano"][n % 6]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- capas gráficas
def capa(ancho, alto):
    img = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def pegar(base, img, cx, cy, escala=1.0):
    if abs(escala - 1.0) > 0.01:
        img = img.resize((max(1, int(img.width * escala)), max(1, int(img.height * escala))), BILINEAR)
    base.paste(img, (int(cx - img.width / 2), int(cy - img.height / 2)), img)


def rebote(t):
    return max(0.4, 1.0 - 0.45 * math.exp(-9 * t) * math.cos(17 * t))


def avatar_circular(tam):
    for ruta in ("walfedw.jpg", "walfedw.png"):
        if os.path.exists(ruta):
            foto = Image.open(ruta).convert("RGB")
            lado = min(foto.size)
            x, y = (foto.width - lado) // 2, int((foto.height - lado) * 0.25)
            foto = foto.crop((x, y, x + lado, y + lado)).resize((tam, tam), LANCZOS).convert("RGBA")
            mascara = Image.new("L", (tam, tam), 0)
            ImageDraw.Draw(mascara).ellipse([0, 0, tam - 1, tam - 1], fill=255)
            foto.putalpha(mascara)
            return foto
    return None


def capa_marca(tema):
    img, d = capa(W, H)
    d.rounded_rectangle([60, 52, 660, 116], radius=32, fill=(8, 12, 26, 225), outline=tema["borde"], width=3)
    av = avatar_circular(52)
    if av:
        img.alpha_composite(av, (68, 58))
    dibujar_texto_ajustado(d, (388, 84), "@WALFEDW • WALFEDW SERVICES", 27, 500, (255, 255, 255))
    d.rounded_rectangle([105, WA_Y, 615, WA_Y + 50], radius=25, fill=(18, 140, 70, 240))
    dibujar_texto_ajustado(d, (360, WA_Y + 25), "WHATSAPP 914 899 697", 27, 470, (255, 255, 255))
    return img


def tarjeta_gancho(texto, tema):
    img, d = capa(680, 168)
    d.rounded_rectangle([0, 0, 679, 167], radius=26, fill=(8, 12, 26, 240), outline=tema["borde"], width=5)
    tam = 50
    while True:
        f = fuente(tam)
        lineas = partir_lineas(d, texto.upper(), f, 630)
        if (len(lineas) * tam * 1.15 <= 144 and all(d.textlength(l, font=f) <= 630 for l in lineas)) or tam <= 18:
            break
        tam -= 2
    y = 84 - (len(lineas) - 1) * tam * 1.15 / 2
    for i, linea in enumerate(lineas):
        color = tema["activa"] if i == len(lineas) - 1 else (255, 255, 255)
        d.text((340, y + i * tam * 1.15), linea, font=f, fill=color, anchor="mm")
    return img


def pastilla(texto, tema, ancho, alto, tam):
    img, d = capa(ancho, alto)
    d.rounded_rectangle([0, 0, ancho - 1, alto - 1], radius=alto // 2, fill=tema["caja"] + (245,),
                        outline=tema["borde"], width=3)
    dibujar_texto_ajustado(d, (ancho / 2, alto / 2), texto, tam, ancho - 36, (255, 255, 255))
    return img


def tarjeta_reaccion(texto, tema):
    img, d = capa(410, 84)
    d.rounded_rectangle([30, 8, 409, 76], radius=34, fill=(255, 255, 255, 250))
    dibujar_texto_ajustado(d, (246, 42), texto, 29, 300, (12, 16, 32))
    av = avatar_circular(76)
    if av:
        d.ellipse([0, 2, 83, 85], fill=tema["borde"])
        img.alpha_composite(av, (4, 4))
    return img


def capa_subtitulo(palabras, activa, tema):
    img, d = capa(W, 130)
    textos = [p.upper() for p in palabras]
    tam, hueco = 52, 24
    while True:
        f = fuente(tam)
        anchos = [d.textlength(t, font=f) for t in textos]
        total = sum(anchos) + hueco * (len(textos) - 1)
        if total <= 630 or tam <= 20:
            break
        tam -= 2
    x = (W - total) / 2
    for i, (t, a) in enumerate(zip(textos, anchos)):
        if i == activa:
            d.rounded_rectangle([x - 11, 65 - tam * 0.72, x + a + 11, 65 + tam * 0.72], radius=14, fill=tema["caja"])
        d.text((x + 3, 70), t, font=f, anchor="lm", fill=(0, 0, 0, 150), stroke_width=4, stroke_fill=(0, 0, 0, 150))
        d.text((x, 65), t, font=f, anchor="lm", fill=tema["activa"] if i == activa else (255, 255, 255),
               stroke_width=4, stroke_fill=(0, 0, 0))
        x += a + hueco
    return img


def tarjeta_cierre():
    img = Image.new("RGB", (W, H), (8, 12, 26))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = 1 - abs(y - 640) / 640
        d.line([(0, y), (W, y)], fill=(int(12 + 18 * k), int(16 + 24 * k), int(38 + 45 * k)))
    dibujar_texto_ajustado(d, (360, 105), "WALFEDW SERVICES", 54, 640, (255, 255, 255))
    d.rounded_rectangle([60, 148, 660, 200], radius=16, fill=(0, 210, 255))
    dibujar_texto_ajustado(d, (360, 174), "FLASHEO E INSTALACIÓN DE JUEGOS", 27, 570, (5, 10, 20))

    fin_foto = 640
    # Si subes flyer_tiktok.png, tiene prioridad sobre flyer.png
    for ruta in ("flyer_tiktok.png", "flyer.png", "flyer.jpg", "walfedw.jpg"):
        if os.path.exists(ruta):
            foto = Image.open(ruta).convert("RGB")
            foto.thumbnail((640, 520), LANCZOS)
            x, y = (W - foto.width) // 2, 232
            d.rounded_rectangle([x - 6, y - 6, x + foto.width + 6, y + foto.height + 6], radius=20,
                                outline=(0, 210, 255), width=6)
            img.paste(foto, (x, y))
            fin_foto = y + foto.height + 34
            break

    y = fin_foto
    d.rounded_rectangle([45, y, 675, y + 135], radius=22, fill=(15, 25, 48), outline=(255, 230, 0), width=3)
    dibujar_texto_ajustado(d, (360, y + 34), "• CONSULTA LA VERSIÓN DE TU CONSOLA", 27, 590, (255, 230, 0))
    dibujar_texto_ajustado(d, (360, y + 73), "• DIME QUÉ JUEGOS TE GUSTAN", 27, 590, (255, 255, 255))
    dibujar_texto_ajustado(d, (360, y + 110), "ESPECIALISTAS EN PS4 Y PS3", 25, 590, (0, 220, 255))
    y += 158
    d.rounded_rectangle([45, y, 675, y + 180], radius=24, fill=(255, 255, 255))
    dibujar_texto_ajustado(d, (360, y + 33), "ESCRÍBENOS AL WHATSAPP", 29, 590, (22, 130, 60))
    dibujar_texto_ajustado(d, (360, y + 92), "914 899 697", 62, 590, (5, 8, 17))
    dibujar_texto_ajustado(d, (360, y + 148), "INSTAGRAM: @walfedw23", 28, 590, (210, 25, 70))
    return img


# ---------------------------------------------------------------- audio
def generar_sfx(ruta, duracion, cortes, pops):
    audio = np.zeros(int(duracion * SR) + SR)
    rng = np.random.default_rng()

    def poner(t, onda):
        i = max(0, int(t * SR))
        n = min(len(onda), len(audio) - i)
        audio[i:i + n] += onda[:n]

    def barrido(dur, f0, f1, vol, caida):
        t = np.linspace(0, dur, int(dur * SR), endpoint=False)
        fase = 2 * np.pi * (f0 * t + (f1 - f0) * t ** 2 / (2 * dur))
        return vol * np.exp(-caida * t) * np.sin(fase)

    poner(0.0, barrido(0.45, 160, 45, 0.5, 7))  # golpe inicial
    for c in cortes[1:]:
        n = int(0.18 * SR)
        ruido = np.convolve(rng.standard_normal(n), np.ones(12) / 12, mode="same")
        poner(c - 0.09, 0.16 * ruido * np.sin(np.linspace(0, np.pi, n)) ** 2)
    for t in pops:
        poner(t, barrido(0.14, 320, 1000, 0.22, 18))
    pcm = (np.clip(audio[:int(duracion * SR)], -0.9, 0.9) * 32767).astype("<i2")
    with wave.open(ruta, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def elegir_musica():
    pistas = sorted(glob.glob("music/*.mp3")) or (["bgm.mp3"] if os.path.exists("bgm.mp3") else [])
    pistas = [p for p in pistas if duracion_media(p) > 3]
    if not pistas:
        print("Sin música: agrega .mp3 en la carpeta music/")
        return None
    ultima = leer_historial().get("ultima_musica")
    elegida = random.choice([p for p in pistas if p != ultima] or pistas)
    actualizar_historial(ultima_musica=elegida)
    print(f"Música: {elegida}")
    return elegida


def filtro_audio(total, hay_musica):
    voz = f"[1:a]loudnorm=I=-15:TP=-1.5:LRA=11,aresample={SR},apad,atrim=0:{total:.3f}"
    sfx = f"[2:a]aresample={SR},volume=0.7[sfx]"
    cierre = f"loudnorm=I=-14:TP=-1.5:LRA=9,aresample={SR},alimiter=limit=0.95[a]"
    if not hay_musica:
        return f"{voz}[v];{sfx};[v][sfx]amix=inputs=2:normalize=0,{cierre}"
    return (f"{voz},asplit=2[v][guia];{sfx};"
            f"[3:a]aresample={SR},loudnorm=I=-27:TP=-3,aresample={SR},atrim=0:{total:.3f},"
            f"afade=t=out:st={total - 1.2:.3f}:d=1.2[m];"
            f"[m][guia]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=300[md];"
            f"[v][md][sfx]amix=inputs=3:normalize=0:duration=first,{cierre}")


# ---------------------------------------------------------------- video final
def crear_video(datos_guion, archivo_salida="noticia_tiktok.mp4"):
    formato = datos_guion.get("formato_dia", "noticiero")
    tema = TEMAS.get(formato, TEMAS["noticiero"])
    locucion = limpiar_texto(datos_guion["locucion_completa"])
    gancho = datos_guion.get("gancho") or re.split(r"(?<=[.?!])\s", locucion)[0]
    etiqueta = ETIQUETAS_CATEGORIA.get(datos_guion.get("categoria")) or (
        "MITO VS REALIDAD" if formato == "mitos" else datos_guion.get("etiqueta_formato", "PS4 Y PS3"))

    with tempfile.TemporaryDirectory() as tmp:
        print(f"1. Voz [{formato.upper()}]...")
        ruta_voz = os.path.join(tmp, "voz.mp3")
        tiempos = asyncio.run(generar_audio_con_tiempos(locucion, ruta_voz))
        dur_voz = duracion_media(ruta_voz)
        if not tiempos:
            print("Aviso: sin marcas de palabra; se estiman los tiempos (la sincronía será aproximada).")
            tiempos = tiempos_estimados(locucion, dur_voz)
        principal = dur_voz + 0.4
        total = principal + DUR_CIERRE

        print("2. Buscando clips (GoldHEN reales + gameplay por juego)...")
        recursos = obtener_recursos_visuales(datos_guion, tmp, tiempos)
        juegos = [j for j in datos_guion.get("juegos_visuales", [])]
        cortes = planificar_cortes(principal, tiempos, recursos, formato, juegos)
        INFORME.guardar()

        print("3. Preparando gráficos y audio...")
        marca = capa_marca(tema)
        hook = tarjeta_gancho(gancho, tema)
        chips = {None: pastilla(etiqueta.upper(), tema, 600, 64, 31)}
        for c in cortes:
            if c["juego"] and c["juego"] not in chips:
                chips[c["juego"]] = pastilla(c["juego"].split(":")[0].upper(), tema, 600, 64, 31)
        marcas_top = []
        if formato == "top3":
            palabras = [t["palabra"] for t in tiempos]
            marcas_top = [(tiempos[i]["inicio"], n) for i, n in bloques_top(palabras)]
        tops = {n: pastilla(f"TOP #{n}", tema, 220, 80, 46) for _, n in marcas_top}
        textos_pop = REACCIONES.get(formato, REACCIONES["noticiero"])
        t_pops = [t for t in (4.0, max(9.0, principal * 0.68)) if t + 2.2 < principal]
        pops = [(t, tarjeta_reaccion(textos_pop[i], tema)) for i, t in enumerate(t_pops)]

        subs = []  # (inicio, fin, imagen)
        for i in range(0, len(tiempos), 3):
            grupo = tiempos[i:i + 3]
            siguiente = tiempos[i + 3]["inicio"] if i + 3 < len(tiempos) else principal
            for j, p in enumerate(grupo):
                fin = grupo[j + 1]["inicio"] if j + 1 < len(grupo) else siguiente
                subs.append((p["inicio"] if i + j else 0.0, fin,
                             capa_subtitulo([g["palabra"] for g in grupo], j, tema)))

        ruta_sfx = os.path.join(tmp, "sfx.wav")
        generar_sfx(ruta_sfx, total, [c["ini"] for c in cortes] + [principal],
                    [t for t, _ in pops] + [t for t, _ in marcas_top])
        musica = elegir_musica()
        cierre = tarjeta_cierre()

        print(f"4. Renderizando {total:.1f} s...")
        cmd = ["ffmpeg", "-y", "-v", "error",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
               "-i", ruta_voz, "-i", ruta_sfx]
        if musica:
            cmd += ["-stream_loop", "-1", "-i", musica]
        cmd += ["-filter_complex", filtro_audio(total, bool(musica)), "-map", "0:v", "-map", "[a]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "5M", "-bufsize", "10M",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
                "-t", f"{total:.3f}", "-movflags", "+faststart", archivo_salida]
        proceso = subprocess.Popen(cmd, stdin=subprocess.PIPE)

        n_principal = int(round(principal * FPS))
        indice_corte, frames, primero = -1, None, 0
        for n in range(int(round(total * FPS))):
            t = n / FPS
            if n < n_principal:
                if indice_corte < 0 or (t >= cortes[indice_corte]["fin"] - 1e-6 and indice_corte + 1 < len(cortes)):
                    indice_corte += 1
                    corte = cortes[indice_corte]
                    primero = n
                    largo = int(math.ceil((corte["fin"] - corte["ini"]) * FPS)) + 1
                    frames, salida, vertical = leer_segmento(corte, largo)
                t_local = (n - primero) / FPS
                img = componer_fondo(frames[min(n - primero, len(frames) - 1)], salida, vertical, t_local,
                                     corte["fin"] - corte["ini"], corte["efecto"], tema["borde"])
                if indice_corte and t_local < 0.1:  # flash corto
                    img = Image.blend(img, Image.new("RGB", img.size, (235, 248, 255)), 0.45 * (1 - t_local / 0.1))
                img = acabado(img, n)
                img.paste(marca, (0, 0), marca)

                if t < 3.2:
                    pegar(img, hook, 360, 216, 1.0 + 0.07 * math.exp(-t * 10) * math.cos(t * 18))
                else:
                    pegar(img, chips[corte["juego"]], 360, 164, rebote(t - max(3.2, corte["chip_ini"])))
                for t_pop, tarjeta in pops:
                    if t_pop <= t < t_pop + 2.2:
                        # En Top 3 el pop-up va a la izquierda y el número a la derecha
                        pegar(img, tarjeta, 235 if marcas_top else 260, 255, rebote(t - t_pop))
                for k, (ini, numero) in enumerate(marcas_top):
                    fin = marcas_top[k + 1][0] if k + 1 < len(marcas_top) else ini + 6
                    if max(3.2, ini) <= t < fin:
                        pegar(img, tops[numero], 562, 255, rebote(t - max(3.2, ini)))
                for ini, fin, sub in subs:
                    if ini <= t < fin:
                        pegar(img, sub, 360, SUBS_CENTRO_Y, 1.0 + 0.06 * max(0.0, 1 - (t - ini) / 0.1))
                        break
            else:
                t_local = t - principal
                z = 1.0 + 0.04 * max(0.0, 1 - t_local / 1.2)
                mx, my = W * (1 - 1 / z) / 2, H * (1 - 1 / z) / 2
                img = cierre.resize((W, H), BILINEAR, box=(mx, my, W - mx, H - my))
            proceso.stdin.write(img.tobytes())

        proceso.stdin.close()
        if proceso.wait() != 0:
            raise RuntimeError("ffmpeg no pudo exportar el video.")

    print(f"Video listo: {archivo_salida} ({os.path.getsize(archivo_salida) / 1e6:.1f} MB)")
    return archivo_salida
