"""List Telegram groups seen by the dedicated bot, without printing its token."""

import json
from pathlib import Path
from urllib.request import urlopen


token = Path(__file__).resolve().parents[1].joinpath("secrets/telegram_bot_token").read_text().strip()
try:
    with urlopen(f"https://api.telegram.org/bot{token}/getUpdates?timeout=0", timeout=15) as response:
        payload = json.load(response)
except Exception:
    raise SystemExit("No se pudo consultar Telegram. Comprueba el token y la conexión.") from None
if not payload.get("ok"):
    raise SystemExit("No se pudieron consultar los grupos del bot.")
groups = {}
for update in payload.get("result", []):
    for kind in ("my_chat_member", "message"):
        chat = update.get(kind, {}).get("chat", {})
        if chat.get("type") in ("group", "supergroup"):
            groups[chat["id"]] = chat.get("title", "Grupo sin título")
if not groups:
    print("No aparece ningún grupo. Añade el bot como administrador y envía un mensaje al grupo.")
else:
    for group_id, title in groups.items():
        print(f"{group_id}: {title}")
