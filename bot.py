
import os
import json
import hashlib
import html
import requests

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

API_URL = "https://fortnite-api.com/v2/news"
STATE_FILE = "seen_news.json"

HEADERS = {"User-Agent": "FortniteAlert/1.0"}

MODES = {
    "br": "Battle Royale",
    "stw": "Salva il mondo",
    "creative": "Creativa"
}


def load_state():
    if not os.path.exists(STATE_FILE):
        return None

    with open(STATE_FILE, "r", encoding="utf-8") as f:
        return set(json.load(f))


def save_state(seen):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f, ensure_ascii=False, indent=2)


def get_news():
    news = []

    for mode, label in MODES.items():
        try:
            response = requests.get(
                f"{API_URL}/{mode}",
                params={"language": "it"},
                headers=HEADERS,
                timeout=30
            )
            response.raise_for_status()

            data = response.json().get("data", {})

            articles = data.get("motds") or data.get("messages") or []

            for article in articles:
                title = article.get("title", "Novità Fortnite")
                body = article.get("body", "")
                article_id = article.get("id", title)

                fingerprint = hashlib.sha256(
                    f"{mode}|{article_id}|{title}|{body}".encode()
                ).hexdigest()

                news.append({
                    "id": fingerprint,
                    "mode": label,
                    "title": title,
                    "body": body
                })

            print(f"Controllato: {label}")

        except requests.RequestException as error:
            print(f"Errore API {label}: {error}")

    if not news:
        raise RuntimeError("Nessuna notizia recuperata dalle API")

    return news


def send_telegram(article):
    title = html.escape(article["title"])
    body = html.escape(article["body"])
    mode = html.escape(article["mode"])

    message = (
        f"🎮 <b>FORTNITE ALERT</b>\n\n"
        f"📢 <b>{title}</b>\n"
        f"🎯 Modalità: {mode}\n\n"
        f"{body}\n\n"
        f'🔗 <a href="https://www.fortnite.com/news?lang=it">'
        f"Notizie Fortnite ufficiali</a>"
    )

    response = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        json={
            "chat_id": CHAT_ID,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        },
        timeout=30
    )

    response.raise_for_status()

    if not response.json().get("ok"):
        raise RuntimeError("Telegram non ha accettato il messaggio")


def main():
    seen = load_state()
    news = get_news()

    # Prima esecuzione: registra le notizie esistenti
    # senza inviare decine di messaggi arretrati.
    if seen is None:
        save_state({item["id"] for item in news})
        print("Prima scansione completata: archivio inizializzato.")
        return

    updated = set(seen)

    for article in news:
        if article["id"] not in seen:
            send_telegram(article)
            updated.add(article["id"])
            print("Nuova notizia inviata:", article["title"])

    save_state(updated)
    print("Controllo completato!")


if __name__ == "__main__":
    main()
