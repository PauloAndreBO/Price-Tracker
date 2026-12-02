"""Utilitário para descobrir o chat id.

Antes de rodar: abra seu bot no Telegram e envie uma mensagem (ex.: /start).
"""

import requests

from src.config import settings


def main() -> None:
    token = settings.TELEGRAM_BOT_TOKEN
    if not token or token.startswith("seu_"):
        print("Preencha TELEGRAM_BOT_TOKEN no arquivo .env primeiro.")
        return

    try:
        response = requests.get(
            f"https://api.telegram.org/bot{token}/getUpdates", timeout=15
        )
    except requests.exceptions.RequestException as erro:
        print(f"Falha de conexão ({type(erro).__name__}).")
        return

    if response.status_code == 401:
        print("Token inválido. Confira o valor no .env.")
        return
    if response.status_code != 200:
        print(f"O Telegram respondeu HTTP {response.status_code}.")
        return

    chats = {}
    for update in response.json().get("result", []):
        chat = (update.get("message") or {}).get("chat")
        if chat:
            chats[chat["id"]] = chat.get("first_name") or chat.get("title") or "?"

    if not chats:
        print("Nenhuma mensagem encontrada. Envie /start ao seu bot e rode de novo.")
        return

    print("Conversas encontradas:")
    for chat_id, nome in chats.items():
        print(f"  chat id: {chat_id}  ({nome})")


if __name__ == "__main__":
    main()