import os
import time
import requests
from rss_reader import obtener_noticias
from script_gen import generar_guion
from video_maker import crear_video

def enviar_a_telegram(video_path, titulo, guion_completo, hashtags):
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        raise ValueError("Error: Faltan las credenciales de Telegram.")

    # Telegram limita el caption a 1024 caracteres. Se envía en texto plano (sin Markdown)
    # porque un solo símbolo raro hacía que Telegram rechazara todo el mensaje.
    cabecera = f"NUEVO TIKTOK (WALFEDW SERVICES)\n\nEnfoque: {titulo}\n\nHashtags:\n{hashtags}"
    caption = cabecera[:1020]
    url = f"https://api.telegram.org/bot{token}"

    for intento in range(1, 4):
        try:
            with open(video_path, "rb") as video_file:
                r = requests.post(f"{url}/sendVideo", data={"chat_id": chat_id, "caption": caption,
                                                            "supports_streaming": True},
                                  files={"video": video_file}, timeout=180)
            if r.status_code == 200:
                print("Video enviado exitosamente a Telegram.")
                break
            print(f"Telegram respondió {r.status_code}: {r.text[:200]} (intento {intento})")
        except requests.RequestException as e:
            print(f"Error de red con Telegram (intento {intento}): {e}")
        time.sleep(5 * intento)
    else:
        raise RuntimeError("No se pudo enviar el video a Telegram (el MP4 queda en los artefactos del workflow).")

    # Guion e informe de clips en mensajes aparte (el guion completo no cabe en el caption)
    informe = ""
    if os.path.exists("informe_clips.txt"):
        with open("informe_clips.txt", encoding="utf-8") as f:
            informe = f.read()
    for texto in (f"Guion:\n{guion_completo}", informe):
        if texto.strip():
            try:
                requests.post(f"{url}/sendMessage", data={"chat_id": chat_id, "text": texto[:4000]}, timeout=30)
            except requests.RequestException as e:
                print(f"No se pudo enviar el mensaje extra: {e}")

def main():
    print("1. Consultando novedades de la Scene...")
    noticias = obtener_noticias() or []

    print("2. Generando guion viral corto para Walfedw Services...")
    datos = generar_guion(noticias)

    print("3. Renderizando video con cortes rápidos, subtítulos CapCut y flyer...")
    archivo_video = crear_video(datos)

    print("4. Enviando a Telegram...")
    enviar_a_telegram(
        archivo_video,
        datos.get("titulo_general", "Flasheo PS3 • PS4 • PS5"),
        datos.get("locucion_completa", ""),
        datos.get("hashtags", "#PS4Flasheada #Walfedw")
    )
    print("¡Listo!")

if __name__ == "__main__":
    main()
