"""Bot Telegram minimal qui relaie les messages à Ollama (bibliothèque standard uniquement)."""

import json
import os
import sys
import time
import urllib.error
import urllib.request

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
ALLOWED = {u.strip() for u in os.environ.get("TELEGRAM_ALLOWED_USERS", "").split(",") if u.strip()}
TELEGRAM_API = os.environ.get("TELEGRAM_API", "https://api.telegram.org")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://ollama:11434")
MODEL = os.environ.get("OLLAMA_MODEL", "ministral-hermes")
NUM_CTX = int(os.environ.get("OLLAMA_NUM_CTX", "8192"))
MAX_HISTORY = int(os.environ.get("MAX_HISTORY", "10"))
SYSTEM_PROMPT = os.environ.get(
    "SYSTEM_PROMPT", "Tu es un assistant utile. Réponds en français, de façon concise."
)
EDIT_INTERVAL = float(os.environ.get("EDIT_INTERVAL", "3"))
MAX_LEN = 4000  # Telegram limite un message à 4096 caractères

histories = {}


def log(message):
    print(message, flush=True)


def post(url, payload, timeout):
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
    )
    return urllib.request.urlopen(request, timeout=timeout)


def telegram(method, timeout=30, **payload):
    # Ne jamais journaliser l'URL : elle contient le token
    with post(f"{TELEGRAM_API}/bot{TOKEN}/{method}", payload, timeout) as response:
        return json.load(response)["result"]


def try_telegram(method, **payload):
    """Appel non critique : un échec (ex. limite de débit) ne coupe pas la réponse."""
    try:
        return telegram(method, **payload)
    except (OSError, ValueError, KeyError) as error:
        log(f"Telegram {method} : {type(error).__name__} {error}")
        return None


def poll(offset):
    """Long polling : Telegram garde la requête ouverte jusqu'à 50 s."""
    payload = {"offset": offset, "timeout": 50, "allowed_updates": ["message"]}
    with post(f"{TELEGRAM_API}/bot{TOKEN}/getUpdates", payload, 60) as response:
        return json.load(response)["result"]


def stream_chat(messages):
    payload = {
        "model": MODEL,
        "messages": messages,
        "stream": True,
        "options": {"num_ctx": NUM_CTX},
    }
    with post(f"{OLLAMA_URL}/api/chat", payload, 600) as response:
        for line in response:
            chunk = json.loads(line)
            if "error" in chunk:
                raise ValueError(chunk["error"])
            yield chunk.get("message", {}).get("content", "")


def answer(chat_id, text):
    history = histories.get(chat_id, [])
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history,
                {"role": "user", "content": text}]
    try_telegram("sendChatAction", chat_id=chat_id, action="typing")
    placeholder = telegram("sendMessage", chat_id=chat_id, text="…")
    message_id = placeholder["message_id"]

    reply, shown, last_edit, started = "", "", 0.0, time.monotonic()
    try:
        for piece in stream_chat(messages):
            reply += piece
            visible = reply[:MAX_LEN].strip()
            if visible and visible != shown and time.monotonic() - last_edit >= EDIT_INTERVAL:
                if try_telegram("editMessageText", chat_id=chat_id, message_id=message_id,
                                text=visible):
                    shown = visible
                last_edit = time.monotonic()
    except (OSError, ValueError) as error:
        log(f"Ollama : {type(error).__name__} {error}")
        try_telegram("editMessageText", chat_id=chat_id, message_id=message_id,
                     text="Erreur du modèle, voir les logs du bot.")
        return

    reply = reply.strip() or "(réponse vide)"
    if reply[:MAX_LEN].strip() != shown:
        try_telegram("editMessageText", chat_id=chat_id, message_id=message_id,
                     text=reply[:MAX_LEN].strip())
    for start in range(MAX_LEN, len(reply), MAX_LEN):
        try_telegram("sendMessage", chat_id=chat_id, text=reply[start:start + MAX_LEN])

    history += [{"role": "user", "content": text}, {"role": "assistant", "content": reply}]
    histories[chat_id] = history[-MAX_HISTORY:] if MAX_HISTORY > 0 else []
    log(f"Réponse envoyée en {time.monotonic() - started:.1f} s")


def handle(update):
    message = update.get("message") or {}
    text = message.get("text")
    user = str(message.get("from", {}).get("id", ""))
    chat = message.get("chat", {})
    if not text or chat.get("type") != "private":
        return
    if user not in ALLOWED:
        log(f"Utilisateur non autorisé ignoré : {user}")
        return
    if text.split()[0] in ("/start", "/reset", "/new"):
        histories.pop(chat["id"], None)
        telegram("sendMessage", chat_id=chat["id"], text="Nouvelle conversation.")
        return
    answer(chat["id"], text)


def main():
    if not TOKEN or not ALLOWED:
        sys.exit("TELEGRAM_BOT_TOKEN et TELEGRAM_ALLOWED_USERS sont obligatoires.")
    log(f"Bot démarré (modèle {MODEL}, contexte {NUM_CTX})")
    offset = 0
    while True:
        try:
            updates = poll(offset)
        except (OSError, ValueError, KeyError) as error:
            log(f"Telegram getUpdates : {type(error).__name__} {error}")
            time.sleep(5)
            continue
        for update in updates:
            offset = update["update_id"] + 1
            try:
                handle(update)
            except Exception as error:  # un message en échec ne doit pas arrêter le bot
                log(f"Échec du traitement : {type(error).__name__} {error}")


if __name__ == "__main__":
    main()
