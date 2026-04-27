import os
import json
import urllib.request
from datetime import datetime
from flask import Flask, render_template, jsonify, send_from_directory, request

app = Flask(__name__)

BASE_DIR = os.path.dirname(__file__)
CARDS_DIR = os.path.join(BASE_DIR, "cards")
SESSIONS_DIR = os.path.join(BASE_DIR, "sessions")
os.makedirs(SESSIONS_DIR, exist_ok=True)

# Telegram — из env-переменных (Render) или из config.py (локально)
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

if not TELEGRAM_BOT_TOKEN:
    try:
        from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
    except Exception:
        pass


def send_telegram(text):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return False, "Telegram не настроен"
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = json.dumps({
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML"
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return True, "OK"
    except Exception as e:
        return False, str(e)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/cards")
def get_cards():
    files = sorted([f for f in os.listdir(CARDS_DIR) if f.lower().endswith((".jpg", ".jpeg", ".png"))])
    return jsonify(files)


@app.route("/cards/<path:filename>")
def serve_card(filename):
    return send_from_directory(CARDS_DIR, filename)


@app.route("/api/session/save", methods=["POST"])
def save_session():
    data = request.get_json()
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    name_safe = data.get("name", "session").replace(" ", "_")
    filename = f"{ts}_{name_safe}.json"
    try:
        with open(os.path.join(SESSIONS_DIR, filename), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    a = data.get("answers", {})
    lines = [
        "🃏 <b>МАК-Сессия</b>", "",
        f"👤 Клиент: {data.get('name', '—')}",
        f"📅 Дата: {data.get('date', '—')}",
        f"🎯 Запрос: {data.get('goal', '—')}",
        f"🖼 Карта: {data.get('card', '—')}",
        "", "━━━━━━━━━━━━━━━━━━", "",
        "📝 <b>Первые впечатления:</b>", a.get("observation", "—"), "",
        "❓ <b>Что заметил(а) первым:</b>", a.get("q1", "—"), "",
        "💭 <b>Эмоции от карты:</b>", a.get("q2", "—"), "",
        "👤 <b>Персонаж на карте:</b>", a.get("q3", "—"), "",
        "🔗 <b>Связь с ситуацией:</b>", a.get("q4", "—"), "",
        "📍 <b>Я на карте:</b>", a.get("q5", "—"), "",
        "❌ <b>Чего не хватает:</b>", a.get("q6", "—"), "",
        "✏️ <b>Что изменил(а) бы:</b>", a.get("q7", "—"), "",
        "💡 <b>Главное осознание:</b>", a.get("q8", "—"), "",
        "━━━━━━━━━━━━━━━━━━",
        f"✅ Нашёл(а) ответ: <b>{a.get('final', '—')}</b>",
    ]
    ok, err = send_telegram("\n".join(lines))
    return jsonify({"ok": True, "file": filename, "telegram": ok, "telegram_error": err})


@app.route("/setup")
def setup():
    if not TELEGRAM_BOT_TOKEN:
        return "<meta charset='utf-8'><p>Токен не задан.</p>", 400
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates"
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            data = json.loads(r.read())
        msgs = data.get("result", [])
        if not msgs:
            return "<meta charset='utf-8'><h2>Нет сообщений</h2><p>@anjela_tsoy должна написать боту <b>@Mackcards_Bot</b>, затем обновите эту страницу.</p>"
        chat_id = msgs[-1]["message"]["chat"]["id"]
        return f"<meta charset='utf-8'><h2>Chat ID: {chat_id}</h2>"
    except Exception as e:
        return f"Ошибка: {e}", 500


if __name__ == "__main__":
    os.environ["FLASK_SKIP_DOTENV"] = "1"
    import webbrowser, threading
    threading.Timer(1.2, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    app.run(debug=False, port=int(os.environ.get("PORT", 5000)))
