import os
import html
import requests
import xml.etree.ElementTree as ET
from rss_reader import obtener_noticias
from script_gen import generar_guion
from video_maker import crear_video


FEEDS_ESCENA = [
    ("Wololo", "https://wololo.net/feed/"),
    ("Gematsu", "https://www.gematsu.com/feed"),
    ("PSX-Place", "https://www.psx-place.com/forums/-/index.rss"),
    ("PlayStation Blog", "https://blog.playstation.com/feed/"),
]


def obtener_novedades_extra(max_items=6):
    """Lee titulares recientes de la escena PlayStation y gaming vía RSS (sin API de X/Twitter)."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; WalfedwBot/1.0)"}
    extra = []
    for fuente, url in FEEDS_ESCENA:
        try:
            r = requests.get(url, headers=headers, timeout=8)
            if r.status_code != 200:
                continue
            root = ET.fromstring(r.content)
            for item in root.findall(".//item")[:3]:
                titulo = item.findtext("title") or ""
                titulo = html.unescape(titulo).strip()
                if titulo:
                    extra.append(f"[{fuente}] {titulo}")
        except Exception as e:
            print(f"[RSS {fuente}] omitido: {e}")
    return extra[:max_items]


def enviar_a_telegram(video_path, titulo, guion_completo, hashtags):
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        raise ValueError("Error: Faltan las credenciales de Telegram.")

    url_video = f"https://api.telegram.org/bot{token}/sendVideo"
    mensaje_caption = (
        f"🔥 ¡NUEVO TIKTOK VIRAL (WALFEDW SERVICES)!\n\n"
        f"📌 Enfoque: {titulo}\n\n"
        f"🎙️ Guion:\n{guion_completo}\n\n"
        f"🏷️ Hashtags:\n{hashtags}"
    )
    if len(mensaje_caption) > 1000:
        mensaje_caption = mensaje_caption[:997] + "..."

    with open(video_path, "rb") as video_file:
        payload = {
            "chat_id": chat_id,
            "caption": mensaje_caption,
        }
        files = {"video": video_file}
        response = requests.post(url_video, data=payload, files=files, timeout=120)

    if response.status_code == 200:
        print("Video enviado exitosamente a Telegram.")
    else:
        raise RuntimeError(f"Error al enviar a Telegram ({response.status_code}): {response.text}")


def main():
    print("1. Consultando novedades de la Scene (RSS + fuentes extra)...")
    noticias = list(obtener_noticias() or [])
    extra = obtener_novedades_extra(max_items=6)
    if extra:
        print(f"   +{len(extra)} titulares recientes agregados (Wololo/Gematsu/PSX-Place/PS Blog).")
        noticias = extra + noticias

    print("2. Generando guion viral corto para Walfedw Services...")
    datos = generar_guion(noticias)

    print("3. Renderizando video con cortes rápidos, subtítulos dinámicos, SFX y flyer...")
    archivo_video = crear_video(datos)

    print("4. Enviando a Telegram...")
    enviar_a_telegram(
        archivo_video,
        datos.get("titulo_general", "Flasheo PS3 • PS4 • PS5"),
        datos.get("locucion_completa", ""),
        datos.get("hashtags", "#PS4Flasheada #GoldHEN #Walfedw"),
    )
    print("¡Listo!")


if __name__ == "__main__":
    main()
