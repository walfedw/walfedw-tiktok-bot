import os
import re
import json
import time
import random
from difflib import SequenceMatcher
from datetime import datetime, timezone, timedelta
import requests

from banco_guiones import BANCO
from menciones import juegos_por_bloque, ordenar_por_mencion

HISTORIAL_FILE = "historial.json"

PALABRAS_BLOQUEADAS_FEED = (
    "do not", "request", "fpkgs", "links", "megathread", "rule", "rules",
    "ban", "question", "help", "support", "weekly", "daily", "faq",
    "buy", "sell", "switch", "nintendo", "firmware", "ps5"
)

# Se revisa en TODO lo que se publica (locución, gancho, título, hashtags y búsquedas)
PATRON_PROHIBIDO = re.compile(
    r"en l[ií]nea|online|\bpsn\b|playstation (network|plus)|ps ?plus|servidor|firmware|"
    r"\b\d{1,2}\.\d{1,2}\b|switch|nintendo|spider-?man 2|wukong|bote la noche|gratis|pirat|fpkg",
    re.IGNORECASE
)

# Frases típicas de texto escrito por IA: se rechazan para que suene a persona
PATRON_IA = re.compile(
    r"sum[ée]rgete|en el mundo de|descubre|incre[ií]ble|revolucionari|no te pierdas|desbloquea|"
    r"el futuro de|sin duda alguna|en conclusi[oó]n|aventura [eé]pica|experiencia (inmersiva|[uú]nica)|"
    r"en este video|hoy te traigo|te presento|eleva tu",
    re.IGNORECASE
)

ESTILOS_GANCHO = (
    "pregunta que pique la curiosidad",
    "advertencia o error común",
    "reto directo al que mira",
    "dato que pocos conocen",
    "situación cotidiana de gamer en casa",
    "opinión atrevida pero defendible",
)

FORMATOS = {
    "noticiero": ("ÚLTIMA HORA • NOVEDADES PS4 Y PS3",
                  "NOTICIERO GAMER: tono de reporte. Solo presenta algo como noticia nueva si aparece en las NOTICIAS DE REFERENCIA; si no, preséntalo como recomendación."),
    "top3": ("TOP 3 • TRUCOS Y JUEGOS PS4/PS3",
             "TOP 3: lista con 'Número tres... Número dos... Número uno...', dejando lo mejor al final."),
    "mitos": ("MITO VS REALIDAD • FINDE GAMER",
              "MITO VS REALIDAD: responde una sola duda, con honestidad y mencionando sus límites."),
}

def obtener_formato_dia(ahora=None):
    ahora = ahora or datetime.now(timezone(timedelta(hours=-5)))
    dia = ahora.weekday()
    clave = "noticiero" if dia in (0, 1) else "top3" if dia in (2, 3) else "mitos"
    etiqueta, instruccion = FORMATOS[clave]
    return {"clave": clave, "etiqueta": etiqueta, "instruccion": instruccion}

def obtener_novedades_limpias(noticias_rss):
    bloqueadas = re.compile(r"\b(" + "|".join(map(re.escape, PALABRAS_BLOQUEADAS_FEED)) + r")\b", re.IGNORECASE)
    limpios = []
    for n in (noticias_rss or []):
        t = n.get("titulo", "").strip()
        if len(t) > 15 and not bloqueadas.search(t) and not PATRON_PROHIBIDO.search(t):
            limpios.append(t)
    return limpios[:10]

def cargar_historial():
    if os.path.exists(HISTORIAL_FILE):
        try:
            with open(HISTORIAL_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return {"temas": data, "ganchos": data, "juegos": [], "youtube_ids": []}
                if isinstance(data, dict):
                    data.setdefault("temas", [])
                    data.setdefault("ganchos", [])
                    data.setdefault("juegos", [])
                    data.setdefault("youtube_ids", [])
                    return data
        except Exception:
            pass
    return {"temas": [], "ganchos": [], "juegos": [], "youtube_ids": []}

def guardar_historial(tema, gancho, juegos, categoria, estilo=None):
    historial = cargar_historial()
    nuevos = {"temas": [tema], "ganchos": [gancho], "juegos": juegos,
              "categorias": [categoria], "estilos": [estilo]}
    limites = {"temas": 50, "ganchos": 50, "juegos": 40, "categorias": 30, "estilos": 10}
    for clave, valores in nuevos.items():
        lista = historial.get(clave, [])
        for v in valores:
            if v:
                # Se mueve al final para que la lista refleje el orden real de uso
                lista = [x for x in lista if x != v] + [v]
        historial[clave] = lista[-limites[clave]:]
    historial["youtube_ids"] = historial.get("youtube_ids", [])[-80:]
    try:
        with open(HISTORIAL_FILE, "w", encoding="utf-8") as f:
            json.dump(historial, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Error guardando historial: {e}")

def menos_reciente(opciones, usados):
    """Devuelve la opción nunca usada o la usada hace más tiempo."""
    return min(opciones, key=lambda o: (usados.index(o) if o in usados else -1, random.random()))

def elegir_categoria(formato, historial):
    prefijo = formato + ":"
    usadas = [c[len(prefijo):] for c in historial.get("categorias", []) if c.startswith(prefijo)]
    return menos_reciente(list(BANCO[formato]), usadas)

def validar(datos, historial):
    """Devuelve el motivo de rechazo, o None si el guion se puede publicar."""
    loc, gancho, juegos = datos["locucion_completa"], datos["gancho"], datos["juegos_visuales"]
    todo = " ".join([loc, gancho, datos["tema_novedad"], datos["titulo_general"],
                     datos["hashtags"], *juegos, *datos["busquedas_youtube"]])
    prohibido = PATRON_PROHIBIDO.search(todo)
    if prohibido:
        return f"contiene algo prohibido: '{prohibido.group(0)}'"
    suena_ia = PATRON_IA.search(loc)
    if suena_ia:
        return f"suena a texto de IA: '{suena_ia.group(0)}'"
    if datos.get("formato_dia") == "top3":
        bloques = juegos_por_bloque(loc.split(), juegos)
        nombrados = [j for _, _, j in bloques]
        if len(bloques) != 3 or None in nombrados or len(set(nombrados)) != 3:
            return "en el Top 3 cada 'Número tres/dos/uno' debe nombrar uno de los 4 juegos de la lista, sin repetir"
    palabras = len(loc.split())
    if not 70 <= palabras <= 95:
        return f"tiene {palabras} palabras (deben ser 75 a 90)"
    if not 3 <= len(gancho.split()) <= 14:
        return "el gancho debe tener entre 3 y 14 palabras"
    if len(juegos) != 4:
        return "deben ser exactamente 4 juegos"
    for previo in historial["ganchos"]:
        if SequenceMatcher(None, gancho.lower(), previo.lower()).ratio() > 0.7:
            return "el gancho se parece demasiado a uno ya usado"
    recientes = {j.lower() for j in historial["juegos"][-12:]}
    if sum(j.lower() in recientes for j in juegos) > 2:
        return "repite demasiados juegos recientes"
    return None

def construir_datos(formato, categoria, tema, gancho, locucion, juegos, busquedas=None, hashtags=None):
    etiqueta_cat = "".join(p.capitalize() for p in categoria.split("_"))
    juegos = ordenar_por_mencion(list(juegos), locucion.split())  # el orden de descarga = orden en que se nombran
    return {
        "formato_dia": formato["clave"],
        "etiqueta_formato": formato["etiqueta"],
        "categoria": categoria,
        "tema_novedad": tema,
        "titulo_general": tema,
        "gancho": gancho,
        "locucion_completa": locucion,
        "juegos_visuales": juegos,
        "busquedas_youtube": busquedas or [f"{j} gameplay no commentary" for j in juegos],
        "hashtags": hashtags or f"#{etiqueta_cat} #PS4 #PS3 #GamerPeru #Walfedw",
    }

def pedir_a_ia(prompt):
    r = requests.post(
        "https://text.pollinations.ai/",
        json={"messages": [{"role": "user", "content": prompt}], "jsonMode": True,
              "seed": random.randint(1, 10**6)},
        timeout=35
    )
    if r.status_code != 200:
        raise RuntimeError(f"Pollinations respondió {r.status_code}: {r.text[:200]}")
    texto = r.text
    return json.loads(texto[texto.find("{"):texto.rfind("}") + 1])

def generar_guion(noticias):
    formato = obtener_formato_dia()
    clave = formato["clave"]
    historial = cargar_historial()
    categoria = elegir_categoria(clave, historial)
    enfoque = BANCO[clave][categoria][0]
    estilo = menos_reciente(list(ESTILOS_GANCHO), historial.get("estilos", []))

    titulares = obtener_novedades_limpias(noticias) if clave == "noticiero" else []
    bloque_rss = "\n".join(f"- {t}" for t in titulares) or "- (ninguna)"
    ganchos_usados = "\n".join(f"- {g}" for g in historial["ganchos"][-15:]) or "- (ninguno)"
    juegos_usados = ", ".join(historial["juegos"][-12:]) or "ninguno"

    prompt = f"""
Eres guionista de TikTok en ESPAÑOL LATINO de Perú para Walfedw Services, que flashea PS4 y PS3.
Hablas en primera persona, como un pata que sabe de consolas, no como un comercial ni como una IA:
frases cortas, algún giro oral, una pregunta directa a quien mira, cero adjetivos exagerados y cero frases de anuncio.

FORMATO: {formato['instruccion']}
TEMA OBLIGATORIO DE HOY: {enfoque}
ESTILO DEL GANCHO: {estilo}

NOTICIAS DE REFERENCIA:
{bloque_rss}

GANCHOS YA USADOS (no los repitas ni los parafrasees):
{ganchos_usados}
JUEGOS RECIENTES (elige otros): {juegos_usados}

REGLAS:
1. El gancho es la primera frase de la locución: máximo 12 palabras, concreto, sin saludar y sin nombrar la marca. No prometas algo que el video no cumpla.
2. Entrega primero información o entretenimiento; el servicio aparece solo en la última frase, con invitación al WhatsApp de Walfedw.
3. Consola flasheada: solo campañas offline con DLC y multijugador local de 2 a 4 mandos. Prohibido mencionar online, PSN, servidores, firmware, versiones, Switch o juegos exclusivos de PS5.
4. No inventes noticias, parches, juegos ni funciones. No digas que algo es gratis.
5. Jerga peruana suave y natural (pata, piola), máximo una vez.
6. En el Top 3, cada bloque empieza con "Número tres", "Número dos" y "Número uno" y nombra, justo después, UNO de los 4 juegos (el cuarto es de reserva), con su nombre tal cual aparece en la lista.
7. Locución de 75 a 90 palabras. Exactamente 4 juegos reales de PS4 o PS3 (mayoría PS4).

DEVUELVE SOLO ESTE JSON:
{{"tema_novedad": "...", "gancho": "...", "locucion_completa": "...",
  "juegos_visuales": ["...", "...", "...", "..."],
  "busquedas_youtube": ["4 búsquedas en inglés de gameplay sin comentarios"],
  "hashtags": "#... (5 hashtags)"}}
"""

    motivo = None
    for intento in range(1, 4):
        try:
            print(f"Intento {intento}: [{clave.upper()} / {categoria}]...")
            aviso = f"\nTu intento anterior fue rechazado porque {motivo}. Corrígelo." if motivo else ""
            r = pedir_a_ia(prompt + aviso)
            loc = r["locucion_completa"].replace("%", " por ciento").strip()
            gancho = r.get("gancho", "").strip()
            if not gancho or not loc.lower().startswith(gancho.lower()[:20]):
                gancho = re.split(r"(?<=[.?!])\s", loc)[0]
            datos = construir_datos(formato, categoria, r.get("tema_novedad", enfoque), gancho, loc,
                                    r["juegos_visuales"], r.get("busquedas_youtube"), r.get("hashtags"))
            motivo = validar(datos, historial)
            if not motivo:
                guardar_historial(datos["tema_novedad"], gancho, datos["juegos_visuales"],
                                  f"{clave}:{categoria}", estilo)
                print(f"Guion IA aprobado: {datos['tema_novedad']}")
                return datos
            print(f"Guion rechazado: {motivo}")
        except Exception as e:
            print(f"Advertencia intento {intento}: {e}")
            time.sleep(2)

    print(f"Usando banco local: {clave}/{categoria}")
    _, tema, gancho, cuerpo, juegos = BANCO[clave][categoria]
    datos = construir_datos(formato, categoria, tema, gancho, f"{gancho} {cuerpo}", juegos)
    guardar_historial(tema, gancho, juegos, f"{clave}:{categoria}")
    return datos
