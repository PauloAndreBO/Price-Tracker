"""Envio de mensagens pela Telegram Bot API."""

import logging

import requests

from src.config import settings

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 15  # segundos


class NotificationError(Exception):
    """Não foi possível enviar a notificação."""


def is_configured() -> bool:
    """Confere se token e chat id foram preenchidos com valores reais."""
    token = settings.TELEGRAM_BOT_TOKEN
    chat_id = settings.TELEGRAM_CHAT_ID
    if not token or not chat_id:
        return False
    # Valores de exemplo do .env.example não contam como configurados
    return not (token.startswith("seu_") or chat_id.startswith("seu_"))


def send_message(text: str) -> None:
    """Envia um texto para o chat configurado.

    Levanta NotificationError em qualquer falha. As mensagens de erro
    NUNCA incluem a URL da requisição, pois ela contém o token do bot.
    """
    if not is_configured():
        raise NotificationError(
            "Telegram não configurado: preencha TELEGRAM_BOT_TOKEN e "
            "TELEGRAM_CHAT_ID no arquivo .env"
        )

    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": settings.TELEGRAM_CHAT_ID, "text": text}

    try:
        response = requests.post(url, json=payload, timeout=REQUEST_TIMEOUT)
    except requests.exceptions.RequestException as erro:
        # Só o TIPO do erro: str(erro) conteria a URL com o token
        raise NotificationError(
            f"Falha de conexão com o Telegram ({type(erro).__name__})"
        )

    if response.status_code != 200:
        try:
            detalhe = response.json().get("description", "")
        except ValueError:
            detalhe = ""
        raise NotificationError(
            f"Telegram recusou a mensagem (HTTP {response.status_code}): {detalhe}"
        )

    logger.info("Notificação enviada ao Telegram.")