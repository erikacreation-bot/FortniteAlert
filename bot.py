
import os
import json
import hashlib
import html
import requests

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

API_URL = "https://fortnite-api.com/v2/news"
STATE_FILE = "seen_news.json"

HEADERS = {"User-Agent": "FortniteAlert/2.2"}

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
    response = requests.get(
        API_URL,
        params={"language": "it"},
        headers=HEADERS,
        timeout=30
    )
    response.raise_for_status()

    data = response.json().get("data", {})
    news = []

    for mode, label in MODES.items():
        section = data.get(mode) or {}
        articles = section.get("motds") or section.get("messages") or []

        for article in articles:
            title = article.get("title") or "Novità Fortnite"
            body = article.get("body") or ""
            article_id = article.get("id") or title

            fingerprint = hashlib.sha256(
                f"{mode}|{article_id}|{title}|{body}".encode()
            ).hexdigest()

            news.append({
                "id": fingerprint,
                "mode": label,
                "title": title,
                "body": body
            })

        print(f"Controllato: {label} ({len(articles)} notizie)")

    if not news:
        raise RuntimeError("Nessuna notizia trovata nella risposta API")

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
        f'<a href="https://www.fortnite.com/news?lang=it">'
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
    print("Fortnite Alert 2.2 avviato!")

    # TEST: invia un messaggio per verificare Telegram
    send_telegram({
        "title": "Test di collegamento",
        "body": "Il tuo Fortnite Alert è collegato correttamente a Telegram!",
        "mode": "TEST"
    })

    print("Messaggio di prova inviato!")

    seen = load_state()
    news = get_news()

    if seen is None:
        save_state({item["id"] for item in news})
        print("Prima scansione completata: archivio inizializzato.")
        return

    updated = set(seen)
    sent = 0

    for article in news:
        if article["id"] not in seen:
            send_telegram(article)
            updated.add(article["id"])
            sent += 1
            print("Nuova notizia inviata:", article["title"])

    save_state(updated)
    print(f"Controllo completato! Nuove notizie inviate: {sent}")


if __name__ == "__main__":
    main()
