"""Editor automático PRO 720x1280 para TikTok:
prioriza videos reales (GoldHEN/HEN/trailers/gameplay), deja imágenes solo de respaldo,
corrige la pronunciación de TTS (GoldHEN/HEN/Walfedw), corta rápido ante bloqueos de
YouTube y usa animaciones fluidas + SFX mejorados.
"""
import os
import re
import io
import glob
import json
import math
import wave
import random
import shutil
import asyncio
import tempfile
import subprocess
from difflib import SequenceMatcher

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

W, H, FPS, SR = 720, 1280, 30, 44100
DUR_CIERRE = 4.2
HISTORIAL_FILE = "historial.json"
VOCES = ["es-MX-JorgeNeural", "es-MX-DarianNeural", "es-ES-AlvaroNeural"]
LANCZOS = Image.Resampling.LANCZOS
BILINEAR = Image.Resampling.BILINEAR

PANEL_CENTRO_Y = 590
SUBS_CENTRO_Y = 948
WA_Y = 1052
BARRA_Y = 1132

TEMAS = {
    "noticiero": {
        "caja": (220, 20, 50),
        "activa": (255, 230, 0),
        "borde": (255, 230, 0),
        "acento": (0, 220, 255),
    },
    "top3": {
        "caja": (120, 35, 225),
        "activa": (0, 240, 255),
        "borde": (0, 240, 255),
        "acento": (255, 215, 0),
    },
    "mitos": {
        "caja": (220, 20, 130),
        "activa": (255, 235, 40),
        "borde": (255, 235, 40),
        "acento": (0, 240, 255),
    },
}

ETIQUETAS_CATEGORIA = {
    "que_significa_flashear": "FLASHEO • PS4 Y PS3",
    "rendimiento_60fps": "MÁS FLUIDEZ • 60 FPS",
    "dlcs_y_ediciones": "CON TODOS SUS DLCs",
    "espacio_disco": "MÁS JUEGOS • TU CONSOLA",
    "catalogo_personal": "TU CATÁLOGO A MEDIDA",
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
    "PS4 GoldHEN game running",
    "PS4 GoldHEN FPS counter gameplay",
    "PS4 GoldHEN home screen",
]
CONSULTAS_HEN = [
    "PS3 HEN multiman menu",
    "PS3 HEN XMB games",
    "PS3 HEN game launch",
]

TITULOS_PROHIBIDOS = re.compile(
    r"online|reaction|shorts compilation|warzone|fortnite|gta|switch|nintendo|"
    r"how to|tutorial|c[oó]mo |firmware|\b\d{1,2}\.\d{2}\b|psn|multiplayer ranked",
    re.IGNORECASE,
)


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


def registrar_clip(video_id):
    h = leer_historial()
    ids = [i for i in h.get("youtube_ids", []) if i != video_id] + [video_id]
    todos = [i for i in h.get("clips_usados", []) if i != video_id] + [video_id]
    actualizar_historial(youtube_ids=ids[-80:], clips_usados=todos[-500:])


def fuente(tam):
    propias = sorted(glob.glob("fonts/*.ttf"))
    for ruta in propias + [
        "DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]:
        try:
            return ImageFont.truetype(ruta, tam)
        except OSError:
            continue
    return ImageFont.load_default(tam)


def dibujar_texto_ajustado(draw, centro, texto, tam, ancho_max, fill, borde=0, color_borde=(0, 0, 0)):
    f = fuente(tam)
    while tam > 12 and draw.textlength(texto, font=f) + 2 * borde > ancho_max:
        tam -= 2
        f = fuente(tam)
    draw.text(
        centro,
        texto,
        font=f,
        fill=fill,
        anchor="mm",
        stroke_width=borde,
        stroke_fill=color_borde,
    )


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
        capture_output=True,
        text=True,
    )
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def dimensiones(ruta):
    r = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "csv=p=0",
            ruta,
        ],
        capture_output=True,
        text=True,
    )
    try:
        ancho, alto = r.stdout.strip().split(",")[:2]
        return int(ancho), int(alto)
    except ValueError:
        return 0, 0


def clip_utilizable(ruta):
    dur = duracion_media(ruta)
    if dur < 2.0 or dimensiones(ruta)[0] == 0:
        return False
    malos = 0
    for frac in (0.15, 0.5, 0.85):
        r = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                str(dur * frac),
                "-i",
                ruta,
                "-frames:v",
                "1",
                "-vf",
                "scale=64:64",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "gray",
                "-",
            ],
            capture_output=True,
        )
        px = np.frombuffer(r.stdout, np.uint8)
        if px.size == 0 or px.mean() < 18 or px.std() < 9:
            malos += 1
    return malos < 2


# ---------------------------------------------------------------- animaciones fluidas
def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - pow(1.0 - x, 3)


def ease_out_expo(x):
    x = max(0.0, min(1.0, x))
    return 1.0 if x >= 1.0 else 1.0 - pow(2.0, -10.0 * x)


def entrada_suave(t, dur=0.28):
    if t < 0:
        return 0.01
    p = ease_out_cubic(t / dur)
    return 0.88 + 0.12 * p


def pulso_suave(t, amp=0.018, freq=3.2):
    return 1.0 + amp * math.sin(t * freq)


def color_borde_vivo(base, acento, t):
    k = 0.5 + 0.5 * math.sin(t * 2.6)
    return tuple(int(base[i] * (1.0 - 0.35 * k) + acento[i] * (0.35 * k)) for i in range(3))


class ParticulasFondo:
    def __init__(self, cantidad=24, color=(0, 220, 255)):
        rng = random.Random(42)
        self.color = color
        self.items = [
            {
                "x": rng.uniform(0, W),
                "y": rng.uniform(0, H),
                "vy": rng.uniform(14, 38),
                "vx": rng.uniform(-7, 7),
                "r": rng.uniform(1.8, 4.5),
                "alpha": rng.randint(28, 85),
                "fase": rng.uniform(0, math.pi * 2),
            }
            for _ in range(cantidad)
        ]

    def dibujar(self, base, t):
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        for p in self.items:
            px = (p["x"] + p["vx"] * t + 9 * math.sin(t * 0.9 + p["fase"])) % W
            py = (p["y"] - p["vy"] * t) % H
            r = p["r"] * (0.9 + 0.18 * math.sin(t * 2.0 + p["fase"]))
            col = self.color + (p["alpha"],)
            d.ellipse([px - r, py - r, px + r, py + r], fill=col)
        base.paste(overlay, (0, 0), overlay)


# ---------------------------------------------------------------- voz y pronunciación
def limpiar_texto(texto):
    return re.sub(r"[^\w\s.,:;¡!¿?\-]", "", texto).strip()


def pronunciar_tts(texto):
    """Corrige cómo la voz lee siglas técnicas sin alterar el texto visual."""
    reemplazos = [
        (r"\bGoldHEN\b", "Gold jen"),
        (r"\bgoldhen\b", "gold jen"),
        (r"\bHEN\b", "jen"),
        (r"\bWalfedw\b", "Wálfed"),
        (r"\bDLCs\b", "de ele ces"),
        (r"\bDLC\b", "de ele ce"),
        (r"\bFPS\b", "efe pe ese"),
        (r"\bUSB\b", "u ese be"),
        (r"\bPS4\b", "Play cuatro"),
        (r"\bPS3\b", "Play tres"),
        (r"\bPS5\b", "Play cinco"),
    ]
    out = texto
    for patron, rep in reemplazos:
        out = re.sub(patron, rep, out, flags=re.IGNORECASE if patron == r"\bHEN\b" else 0)
    return out


async def generar_audio_con_tiempos(texto_visual, archivo_salida):
    import edge_tts

    texto_voz = pronunciar_tts(texto_visual)
    voces = random.sample(VOCES, len(VOCES))
    for voz in voces:
        try:
            try:
                com = edge_tts.Communicate(texto_voz, voz, rate="+5%", boundary="WordBoundary")
            except TypeError:
                com = edge_tts.Communicate(texto_voz, voz, rate="+5%")
            with open(archivo_salida, "wb") as f:
                async for chunk in com.stream():
                    if chunk["type"] == "audio":
                        f.write(chunk["data"])
            if os.path.getsize(archivo_salida) > 1000:
                print(f"Voz: {voz} (pronunciación corregida para GoldHEN/HEN/Walfedw)")
                return []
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


# ---------------------------------------------------------------- clips
class Descargador:
    def __init__(self, carpeta):
        self.carpeta = carpeta
        self.bloqueos = 0
        self.usados = ids_usados()
        self.base = ["yt-dlp", "--force-ipv4", "--no-playlist", "--socket-timeout", "15"]
        cookies = os.environ.get("YT_COOKIES", "").strip()
        if cookies:
            ruta = os.path.join(carpeta, "cookies.txt")
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(cookies + "\n")
            self.base += ["--cookies", ruta]

    def ejecutar(self, args, timeout):
        try:
            r = subprocess.run(self.base + args, capture_output=True, text=True, timeout=timeout)
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            print(f"[yt-dlp] {type(e).__name__}")
            self.bloqueos += 1
            return None
        if r.returncode != 0:
            errores = [l for l in r.stderr.splitlines() if l.startswith("ERROR")]
            print(f"[yt-dlp] {errores[-1][:220] if errores else r.stderr[-220:]}")
            if (
                "not a bot" in r.stderr
                or "Failed to extract any player response" in r.stderr
                or "player response" in r.stderr
            ):
                self.bloqueos += 1
            return None
        self.bloqueos = 0
        return r.stdout

    def buscar(self, consulta, exigir=None):
        if self.bloqueos >= 2 or not shutil.which("yt-dlp"):
            return None
        salida = self.ejecutar(["--flat-playlist", "-J", f"ytsearch12:{consulta}"], 30)
        if not salida:
            return None
        candidatos = []
        for e in json.loads(salida).get("entries", []):
            titulo, dur = e.get("title") or "", e.get("duration") or 0
            if (
                not e.get("id")
                or e["id"] in self.usados
                or TITULOS_PROHIBIDOS.search(titulo)
                or not 25 <= dur <= 3600
                or (exigir and not re.search(exigir, titulo, re.I))
            ):
                continue
            candidatos.append(e)
        random.shuffle(candidatos)

        for e in candidatos[:2]:
            if self.bloqueos >= 2:
                break
            vid, dur = e["id"], e["duration"]
            inicio = int(dur * random.uniform(0.18, 0.65))
            base = os.path.join(self.carpeta, f"yt_{vid}")
            ok = self.ejecutar(
                [
                    "--download-sections",
                    f"*{inicio}-{inicio + 10}",
                    "-f",
                    "bv*[height<=720]/b[height<=720]",
                    "-o",
                    base + ".%(ext)s",
                    f"https://www.youtube.com/watch?v={vid}",
                ],
                40,
            )
            archivos = [a for a in glob.glob(base + ".*") if not a.endswith((".part", ".ytdl"))]
            if ok is not None and archivos and clip_utilizable(archivos[0]):
                registrar_clip(vid)
                self.usados.add(vid)
                print(f"[OK Video YouTube ({vid})] {consulta} | {e.get('title', '')[:70]}")
                return archivos[0]
        return None


def clips_locales():
    rutas = []
    for patron in (".github/clips/*", "clips/*", "clip*"):
        rutas += [r for r in glob.glob(patron) if r.lower().endswith((".mp4", ".mov", ".mkv", ".webm"))]
    return [r for r in sorted(set(rutas)) if clip_utilizable(r)]


def capturas_steam(juegos, carpeta, maximo):
    """Solo respaldo si YouTube y clips locales no alcanzan."""
    salida = []
    for juego in juegos:
        if len(salida) >= maximo:
            break
        try:
            r = requests.get(
                "https://store.steampowered.com/api/storesearch/",
                params={"term": juego, "l": "english", "cc": "US"},
                timeout=10,
            )
            items = r.json().get("items", [])
            item = next(
                (
                    i
                    for i in items
                    if juego.lower().split(":")[0] in i["name"].lower()
                    or SequenceMatcher(None, juego.lower(), i["name"].lower()).ratio() > 0.6
                ),
                None,
            )
            if not item:
                continue
            app = str(item["id"])
            d = requests.get(
                "https://store.steampowered.com/api/appdetails",
                params={"appids": app, "l": "english"},
                timeout=10,
            ).json()
            tomas = d[app]["data"].get("screenshots", [])
            for n, toma in enumerate(random.sample(tomas, min(2, len(tomas)))):
                img = requests.get(toma["path_full"], timeout=15).content
                ruta = os.path.join(carpeta, f"steam_{app}_{n}.jpg")
                Image.open(io.BytesIO(img)).convert("RGB").save(ruta)
                salida.append({"ruta": ruta, "tipo": "foto"})
        except Exception as e:
            print(f"[Steam] {juego}: {e}")
    return salida[:maximo]


def obtener_recursos_visuales(datos, carpeta):
    juegos = [j for j in datos.get("juegos_visuales", []) if "gta" not in j.lower()]
    es_ps3 = "ps3" in f"{datos.get('categoria', '')} {datos.get('tema_novedad', '')}".lower()
    consola = "PS3" if es_ps3 else "PS4"
    descargador = Descargador(carpeta)

    # 1. Prioridad máxima: videos reales de GoldHEN (PS4) / HEN (PS3)
    goldhen = []
    consultas = (
        list(CONSULTAS_HEN + random.sample(CONSULTAS_GOLDHEN, len(CONSULTAS_GOLDHEN)))
        if es_ps3
        else random.sample(CONSULTAS_GOLDHEN, len(CONSULTAS_GOLDHEN))
    )
    for q in consultas:
        if len(goldhen) >= 2 or descargador.bloqueos >= 2:
            break
        ruta = descargador.buscar(q, exigir=r"hen\b|goldhen|multiman")
        if ruta:
            goldhen.append({"ruta": ruta, "tipo": "goldhen"})

    # 2. Videos de gameplay / trailers de los juegos
    gameplay = []
    for juego in juegos[:3]:
        if len(gameplay) >= 2 or descargador.bloqueos >= 2:
            break
        ruta = descargador.buscar(f"{juego} {consola} gameplay trailer")
        if ruta:
            gameplay.append({"ruta": ruta, "tipo": "juego"})
    for q in datos.get("busquedas_youtube", []):
        if len(gameplay) >= 2 or descargador.bloqueos >= 2:
            break
        ruta = descargador.buscar(q)
        if ruta:
            gameplay.append({"ruta": ruta, "tipo": "juego"})

    # 3. Clips locales reales del usuario (hasta 5 para priorizar video sobre fotos)
    locales = [{"ruta": r, "tipo": "local"} for r in clips_locales()]
    cameo = random.sample(locales, min(len(locales), 5)) if locales else []

    # 4. Imágenes de Steam SOLO como respaldo si hay pocos videos
    nuevos = len(goldhen) + len(gameplay)
    fotos_respaldo = []
    if nuevos + len(cameo) < 4:
        fotos_respaldo = capturas_steam(juegos, carpeta, 5 - (nuevos + len(cameo)))

    mezcla, pilas = [], [gameplay, goldhen, cameo, fotos_respaldo]
    while any(pilas):
        for pila in pilas:
            if pila:
                mezcla.append(pila.pop(0))
    print(f"Recursos: {nuevos} videos YT/GoldHEN, {len(cameo)} clips propios, {len(fotos_respaldo)} imágenes de respaldo.")
    if descargador.bloqueos >= 2:
        print("AVISO: YouTube falló o bloqueó la IP. Se usaron clips propios e imágenes de respaldo.")
    return mezcla


# ---------------------------------------------------------------- montaje de fondo
def planificar_cortes(duracion, recursos, tiempos):
    cortes, t, i, usos = [], 0.0, 0, {}
    inicios = [p["inicio"] for p in tiempos]
    while t < duracion - 0.01:
        objetivo = t + random.uniform(2.0, 2.8)
        cerca = [x for x in inicios if t + 1.8 <= x <= t + 3.0]
        fin = min(cerca, key=lambda x: abs(x - objetivo)) if cerca else objetivo
        if duracion - fin < 1.2:
            fin = duracion
        rec = recursos[i % len(recursos)] if recursos else None
        cortes.append(
            {
                "ini": t,
                "fin": fin,
                "rec": rec,
                "uso": usos.get(i % max(1, len(recursos)), 0),
                "efecto": ["zoom_in", "paneo_der", "zoom_out", "paneo_izq"][i % 4],
            }
        )
        usos[i % max(1, len(recursos))] = cortes[-1]["uso"] + 1
        t, i = fin, i + 1
    return cortes


def leer_segmento(corte, n_frames):
    rec = corte["rec"]
    if rec is None:
        return [Image.new("RGB", (W, H), (12, 16, 32))], (W, H), True
    ancho, alto = dimensiones(rec["ruta"])
    vertical = alto > ancho
    salida = (W, H) if vertical else (W, 560 if rec["tipo"] == "goldhen" else 620)
    gw, gh = int(salida[0] * 1.12) // 2 * 2, int(salida[1] * 1.12) // 2 * 2
    vf = f"scale={gw}:{gh}:force_original_aspect_ratio=increase,crop={gw}:{gh}"
    entrada = ["-i", rec["ruta"]]
    if rec["tipo"] != "foto":
        dur, largo = duracion_media(rec["ruta"]), n_frames / FPS
        margen = max(0.0, dur - largo - 0.1)
        inicio = (corte["uso"] * 2.4) % margen if margen > 0 else 0.0
        entrada = ["-stream_loop", "-1", "-ss", f"{inicio:.2f}"] + entrada
        vf = f"fps={FPS},{vf}"
    limite = 1 if rec["tipo"] == "foto" else n_frames
    r = subprocess.run(
        ["ffmpeg", "-v", "error", *entrada, "-an", "-vf", vf, "-frames:v", str(limite), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True,
    )
    paso = gw * gh * 3
    frames = [
        Image.frombuffer("RGB", (gw, gh), r.stdout[k : k + paso], "raw", "RGB", 0, 1)
        for k in range(0, len(r.stdout) - paso + 1, paso)
    ]
    if not frames:
        return [Image.new("RGB", (W, H), (12, 16, 32))], (W, H), True
    return frames, salida, vertical


def componer_fondo(img, salida, vertical, t_local, dur, efecto, borde):
    gw, gh = img.size
    p = min(1.0, t_local / max(dur, 0.1))
    e = ease_out_cubic(p)
    zoom, dx = 1.03, 0.0
    if efecto == "zoom_in":
        zoom = 1.0 + 0.065 * e
    elif efecto == "zoom_out":
        zoom = 1.065 - 0.065 * e
    elif efecto == "paneo_der":
        zoom = 1.05
        dx = (e - 0.5) * 0.7
    else:
        zoom = 1.05
        dx = (0.5 - e) * 0.7
    cw, ch = min(gw, gw / zoom), min(gh, gh / zoom)
    x = max(0.0, min(gw - cw, (gw - cw) * (0.5 + dx)))
    y = (gh - ch) / 2
    panel = img.resize(salida, BILINEAR, box=(x, y, x + cw, y + ch))
    if vertical:
        return panel
    pw, ph = panel.size
    franja = ph * W / H
    fondo = panel.resize((27, 48), BILINEAR, box=((pw - franja) / 2, 0, (pw + franja) / 2, ph))
    fondo = ImageEnhance.Brightness(fondo.resize((W, H), Image.Resampling.BICUBIC)).enhance(0.32)
    arriba = PANEL_CENTRO_Y - ph // 2
    ImageDraw.Draw(fondo).rectangle([0, arriba - 5, W, arriba + ph + 4], fill=borde)
    fondo.paste(panel, (0, arriba))
    return fondo


# ---------------------------------------------------------------- capas gráficas
def capa(ancho, alto):
    img = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def pegar(base, img, cx, cy, escala=1.0):
    if abs(escala - 1.0) > 0.008:
        img = img.resize((max(1, int(img.width * escala)), max(1, int(img.height * escala))), BILINEAR)
    base.paste(img, (int(cx - img.width / 2), int(cy - img.height / 2)), img)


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
    d.rounded_rectangle([60, 48, 660, 114], radius=33, fill=(8, 12, 26, 232), outline=tema["borde"], width=3)
    av = avatar_circular(52)
    if av:
        img.alpha_composite(av, (68, 55))
    dibujar_texto_ajustado(d, (388, 81), "@WALFEDW • WALFEDW SERVICES", 27, 500, (255, 255, 255))
    return img


def capa_whatsapp():
    img, d = capa(520, 56)
    d.rounded_rectangle([0, 0, 519, 55], radius=28, fill=(18, 150, 74, 245), outline=(120, 255, 165), width=2)
    dibujar_texto_ajustado(d, (260, 28), "WHATSAPP  914 899 697", 27, 470, (255, 255, 255))
    return img


def dibujar_barra_progreso(base, progreso, tema):
    progreso = max(0.0, min(1.0, progreso))
    overlay = Image.new("RGBA", (W, 18), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    x0, x1 = 60, W - 60
    ancho = x1 - x0
    d.rounded_rectangle([x0, 6, x1, 12], radius=3, fill=(255, 255, 255, 55))
    if progreso > 0.01:
        xf = x0 + int(ancho * progreso)
        d.rounded_rectangle([x0, 6, xf, 12], radius=3, fill=tema["borde"] + (245,))
        d.ellipse([xf - 5, 4, xf + 5, 14], fill=(255, 255, 255, 255))
    base.paste(overlay, (0, BARRA_Y), overlay)


def tarjeta_gancho(texto, tema):
    img, d = capa(680, 172)
    d.rounded_rectangle([0, 0, 679, 171], radius=26, fill=(8, 12, 26, 244), outline=tema["borde"], width=5)
    tam = 50
    while True:
        f = fuente(tam)
        lineas = partir_lineas(d, texto.upper(), f, 628)
        if (len(lineas) * tam * 1.15 <= 146 and all(d.textlength(l, font=f) <= 628 for l in lineas)) or tam <= 18:
            break
        tam -= 2
    y = 86 - (len(lineas) - 1) * tam * 1.15 / 2
    for i, linea in enumerate(lineas):
        color = tema["activa"] if i == len(lineas) - 1 else (255, 255, 255)
        d.text((340, y + i * tam * 1.15), linea, font=f, fill=color, anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0))
    return img


def pastilla(texto, tema, ancho, alto, tam):
    img, d = capa(ancho, alto)
    d.rounded_rectangle([0, 0, ancho - 1, alto - 1], radius=alto // 2, fill=tema["caja"] + (246,), outline=tema["borde"], width=3)
    dibujar_texto_ajustado(d, (ancho / 2, alto / 2), texto, tam, ancho - 36, (255, 255, 255), borde=2)
    return img


def tarjeta_reaccion(texto, tema):
    img, d = capa(414, 86)
    d.rounded_rectangle([30, 8, 412, 78], radius=35, fill=(255, 255, 255, 252), outline=tema["borde"], width=3)
    dibujar_texto_ajustado(d, (246, 43), texto, 29, 300, (12, 16, 32))
    av = avatar_circular(76)
    if av:
        d.ellipse([0, 2, 83, 85], fill=tema["borde"])
        img.alpha_composite(av, (4, 5))
    return img


def capa_subtitulo(palabras, activa, tema):
    img, d = capa(W, 134)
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
            d.rounded_rectangle(
                [x - 13, 67 - tam * 0.74, x + a + 13, 67 + tam * 0.74],
                radius=15,
                fill=tema["caja"],
                outline=tema["borde"],
                width=2,
            )
        d.text((x + 3, 72), t, font=f, anchor="lm", fill=(0, 0, 0, 165), stroke_width=4, stroke_fill=(0, 0, 0, 165))
        d.text(
            (x, 67),
            t,
            font=f,
            anchor="lm",
            fill=tema["activa"] if i == activa else (255, 255, 255),
            stroke_width=4,
            stroke_fill=(0, 0, 0),
        )
        x += a + hueco
    return img


def eventos_top(tiempos):
    numeros = {"tres": 3, "3": 3, "dos": 2, "2": 2, "uno": 1, "1": 1}
    marcas = []
    for a, b in zip(tiempos, tiempos[1:]):
        n = numeros.get(b["palabra"].lower().strip(".,:;"))
        if a["palabra"].lower().startswith("número") and n:
            marcas.append((a["inicio"], n))
    return marcas


def tarjeta_cierre():
    img = Image.new("RGB", (W, H), (8, 12, 26))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = 1 - abs(y - 640) / 640
        d.line([(0, y), (W, y)], fill=(int(10 + 20 * k), int(15 + 26 * k), int(36 + 50 * k)))
    dibujar_texto_ajustado(d, (360, 105), "WALFEDW SERVICES", 54, 640, (255, 255, 255), borde=2)
    d.rounded_rectangle([60, 148, 660, 200], radius=16, fill=(0, 210, 255))
    dibujar_texto_ajustado(d, (360, 174), "FLASHEO E INSTALACIÓN DE JUEGOS", 27, 570, (5, 10, 20))

    fin_foto = 640
    for ruta in ("flyer_tiktok.png", "flyer.png", "flyer.jpg", "walfedw.jpg"):
        if os.path.exists(ruta):
            foto = Image.open(ruta).convert("RGB")
            foto.thumbnail((640, 520), LANCZOS)
            x, y = (W - foto.width) // 2, 232
            d.rounded_rectangle(
                [x - 7, y - 7, x + foto.width + 7, y + foto.height + 7],
                radius=22,
                outline=(0, 210, 255),
                width=6,
            )
            img.paste(foto, (x, y))
            fin_foto = y + foto.height + 34
            break

    y = fin_foto
    d.rounded_rectangle([45, y, 675, y + 135], radius=22, fill=(15, 25, 48), outline=(255, 230, 0), width=3)
    dibujar_texto_ajustado(d, (360, y + 34), "• CONSULTA LA VERSIÓN DE TU CONSOLA", 27, 590, (255, 230, 0))
    dibujar_texto_ajustado(d, (360, y + 73), "• DIME QUÉ JUEGOS TE GUSTAN", 27, 590, (255, 255, 255))
    dibujar_texto_ajustado(d, (360, y + 110), "ESPECIALISTAS EN PS4 • PS3 • PS5", 25, 590, (0, 220, 255))
    y += 158
    d.rounded_rectangle([45, y, 675, y + 180], radius=24, fill=(255, 255, 255))
    dibujar_texto_ajustado(d, (360, y + 33), "ESCRÍBENOS AL WHATSAPP", 29, 590, (22, 130, 60))
    dibujar_texto_ajustado(d, (360, y + 92), "914 899 697", 62, 590, (5, 8, 17))
    dibujar_texto_ajustado(d, (360, y + 148), "INSTAGRAM: @walfedw23", 28, 590, (210, 25, 70))
    return img


# ---------------------------------------------------------------- audio (SFX mejorados)
def generar_sfx(ruta, duracion, cortes, pops):
    audio = np.zeros(int(duracion * SR) + SR)
    rng = np.random.default_rng()

    def poner(t, onda):
        i = max(0, int(t * SR))
        n = min(len(onda), len(audio) - i)
        if n > 0:
            audio[i : i + n] += onda[:n]

    def barrido(dur, f0, f1, vol, caida):
        t = np.linspace(0, dur, int(dur * SR), endpoint=False)
        fase = 2 * np.pi * (f0 * t + (f1 - f0) * t ** 2 / (2 * dur))
        return vol * np.exp(-caida * t) * np.sin(fase)

    # Impacto grave + brillo en el segundo 0 (gancho)
    poner(0.0, barrido(0.55, 170, 38, 0.55, 6.0))
    poner(0.0, barrido(0.18, 600, 1400, 0.14, 16.0))

    # Whoosh en cada cambio de clip + pequeño clic sutil
    for c in cortes[1:]:
        n = int(0.22 * SR)
        ruido = np.convolve(rng.standard_normal(n), np.ones(12) / 12, mode="same")
        env = np.sin(np.linspace(0, np.pi, n)) ** 2
        poner(c - 0.11, 0.16 * ruido * env)
        poner(c, barrido(0.09, 280, 120, 0.18, 22.0))

    # Pop + ding agudo en cada tarjeta/pop-up o TOP #
    for t in pops:
        poner(t, barrido(0.13, 360, 1080, 0.22, 17.0))
        poner(t + 0.03, barrido(0.18, 1200, 1600, 0.08, 20.0))

    # Riser corto antes del cierre (flyer de WhatsApp)
    if len(cortes) > 0:
        t_cierre = cortes[-1]
        n = int(0.65 * SR)
        t = np.linspace(0, 0.65, n, endpoint=False)
        riser = 0.12 * (t / 0.65) ** 2 * np.sin(2 * np.pi * (220 * t + 550 * t ** 2))
        poner(t_cierre - 0.65, riser)

    pcm = (np.clip(audio[: int(duracion * SR)], -0.92, 0.92) * 32767).astype("<i2")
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
    if not hay_musica:
        return f"{voz}[v];{sfx};[v][sfx]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]"
    return (
        f"{voz},asplit=2[v][guia];{sfx};"
        f"[3:a]aresample={SR},loudnorm=I=-27:TP=-3,aresample={SR},atrim=0:{total:.3f},"
        f"afade=t=out:st={total - 1.2:.3f}:d=1.2[m];"
        f"[m][guia]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=300[md];"
        f"[v][md][sfx]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.95[a]"
    )


# ---------------------------------------------------------------- video final
def crear_video(datos_guion, archivo_salida="noticia_tiktok.mp4"):
    formato = datos_guion.get("formato_dia", "noticiero")
    tema = TEMAS.get(formato, TEMAS["noticiero"])
    locucion = limpiar_texto(datos_guion["locucion_completa"])
    gancho = datos_guion.get("gancho") or re.split(r"(?<=[.?!])\s", locucion)[0]
    etiqueta = ETIQUETAS_CATEGORIA.get(datos_guion.get("categoria")) or (
        "MITO VS REALIDAD" if formato == "mitos" else datos_guion.get("etiqueta_formato", "PS4 • PS3 • PS5")
    )

    with tempfile.TemporaryDirectory() as tmp:
        print(f"1. Voz [{formato.upper()}]...")
        ruta_voz = os.path.join(tmp, "voz.mp3")
        asyncio.run(generar_audio_con_tiempos(locucion, ruta_voz))
        dur_voz = duracion_media(ruta_voz)
        tiempos = tiempos_estimados(locucion, dur_voz)
        principal = dur_voz + 0.4
        total = principal + DUR_CIERRE

        print("2. Buscando videos de fondo (GoldHEN/HEN + gameplay + respaldo)...")
        recursos = obtener_recursos_visuales(datos_guion, tmp)
        cortes = planificar_cortes(principal, recursos, tiempos)

        print("3. Preparando gráficos, animaciones y SFX...")
        marca = capa_marca(tema)
        wa_badge = capa_whatsapp()
        hook = tarjeta_gancho(gancho, tema)
        chip = pastilla(etiqueta.upper(), tema, 600, 64, 31)
        particulas = ParticulasFondo(cantidad=24, color=tema["acento"])
        marcas_top = eventos_top(tiempos) if formato == "top3" else []
        tops = {n: pastilla(f"TOP #{n}", tema, 220, 80, 46) for _, n in marcas_top}
        textos_pop = REACCIONES.get(formato, REACCIONES["noticiero"])
        t_pops = [t for t in (4.0, max(9.0, principal * 0.68)) if t + 2.4 < principal]
        pops = [(t, tarjeta_reaccion(textos_pop[i], tema)) for i, t in enumerate(t_pops)]

        subs = []
        for i in range(0, len(tiempos), 3):
            grupo = tiempos[i : i + 3]
            siguiente = tiempos[i + 3]["inicio"] if i + 3 < len(tiempos) else principal
            for j, p in enumerate(grupo):
                fin = grupo[j + 1]["inicio"] if j + 1 < len(grupo) else siguiente
                subs.append(
                    (p["inicio"] if i + j else 0.0, fin, capa_subtitulo([g["palabra"] for g in grupo], j, tema))
                )

        ruta_sfx = os.path.join(tmp, "sfx.wav")
        generar_sfx(
            ruta_sfx,
            total,
            [c["ini"] for c in cortes] + [principal],
            [t for t, _ in pops] + [t for t, _ in marcas_top],
        )
        musica = elegir_musica()
        cierre = tarjeta_cierre()

        print(f"4. Renderizando {total:.1f} s...")
        cmd = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-i",
            ruta_voz,
            "-i",
            ruta_sfx,
        ]
        if musica:
            cmd += ["-stream_loop", "-1", "-i", musica]
        cmd += [
            "-filter_complex",
            filtro_audio(total, bool(musica)),
            "-map",
            "0:v",
            "-map",
            "[a]",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "20",
            "-maxrate",
            "6M",
            "-bufsize",
            "12M",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            str(SR),
            "-t",
            f"{total:.3f}",
            "-movflags",
            "+faststart",
            archivo_salida,
        ]
        proceso = subprocess.Popen(cmd, stdin=subprocess.PIPE)

        n_principal = int(round(principal * FPS))
        indice_corte, frames = -1, None
        ultimo_frame = None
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
                borde_vivo = color_borde_vivo(tema["borde"], tema["acento"], t)
                img = componer_fondo(
                    frames[min(n - primero, len(frames) - 1)],
                    salida,
                    vertical,
                    t_local,
                    corte["fin"] - corte["ini"],
                    corte["efecto"],
                    borde_vivo,
                )
                if ultimo_frame is not None and t_local < 0.22:
                    alpha = ease_out_cubic(t_local / 0.22)
                    img = Image.blend(ultimo_frame, img, alpha)
                ultimo_frame = img.copy()

                particulas.dibujar(img, t)
                img.paste(marca, (0, 0), marca)

                if t < 3.2:
                    dy = int(14 * (1.0 - ease_out_cubic(t / 0.35)))
                    pegar(img, hook, 360, 218 + dy, entrada_suave(t, 0.35))
                else:
                    pegar(img, chip, 360, 166, entrada_suave(t - 3.2, 0.25))

                for t_pop, tarjeta in pops:
                    if t_pop <= t < t_pop + 2.4:
                        dy = int(12 * (1.0 - ease_out_cubic((t - t_pop) / 0.28)))
                        pegar(img, tarjeta, 235 if marcas_top else 260, 258 + dy, entrada_suave(t - t_pop, 0.28))

                for k, (ini, numero) in enumerate(marcas_top):
                    fin = marcas_top[k + 1][0] if k + 1 < len(marcas_top) else ini + 6
                    if max(3.2, ini) <= t < fin:
                        pegar(img, tops[numero], 562, 258, entrada_suave(t - max(3.2, ini), 0.25))

                for ini, fin, sub in subs:
                    if ini <= t < fin:
                        pegar(img, sub, 360, SUBS_CENTRO_Y, 1.0 + 0.04 * max(0.0, 1.0 - (t - ini) / 0.14))
                        break

                pegar(img, wa_badge, 360, WA_Y + 28, pulso_suave(t, amp=0.022, freq=3.6))
                dibujar_barra_progreso(img, t / max(total, 0.1), tema)
            else:
                t_local = t - principal
                z = 1.0 + 0.04 * max(0.0, 1.0 - ease_out_expo(t_local / 1.2))
                mx, my = W * (1 - 1 / z) / 2, H * (1 - 1 / z) / 2
                img = cierre.resize((W, H), BILINEAR, box=(mx, my, W - mx, H - my))
                dibujar_barra_progreso(img, t / max(total, 0.1), tema)
            proceso.stdin.write(img.tobytes())

        proceso.stdin.close()
        if proceso.wait() != 0:
            raise RuntimeError("ffmpeg no pudo exportar el video.")

    print(f"Video listo: {archivo_salida} ({os.path.getsize(archivo_salida) / 1e6:.1f} MB)")
    return archivo_salida
```[cite: 3]

Si quieres que también agregue el lector de noticias frescas por RSS (Wololo / Gematsu / escena PlayStation) para que los guiones hablen de lo último, pégame tu `main.py` actual y te lo devuelvo listo.
