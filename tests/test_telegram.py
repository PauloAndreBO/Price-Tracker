"""Testes do envio ao Telegram (sem internet)."""

import pytest
import requests

from src.notifications import telegram
from src.notifications.telegram import NotificationError

TOKEN_FALSO = "123456:TOKEN-SECRETO"


class FakeResponse:
    def __init__(self, status_code=200, body=None):
        self.status_code = status_code
        self._body = body or {}

    def json(self):
        return self._body


@pytest.fixture
def configurado(monkeypatch):
    monkeypatch.setattr("src.config.settings.TELEGRAM_BOT_TOKEN", TOKEN_FALSO)
    monkeypatch.setattr("src.config.settings.TELEGRAM_CHAT_ID", "999")


def test_sem_configuracao_levanta_erro(monkeypatch):
    monkeypatch.setattr("src.config.settings.TELEGRAM_BOT_TOKEN", "")
    monkeypatch.setattr("src.config.settings.TELEGRAM_CHAT_ID", "")
    with pytest.raises(NotificationError, match="não configurado"):
        telegram.send_message("oi")


def test_envio_com_sucesso_monta_requisicao_correta(configurado, monkeypatch):
    chamadas = []

    def fake_post(url, json, timeout):
        chamadas.append((url, json))
        return FakeResponse(200)

    monkeypatch.setattr(telegram.requests, "post", fake_post)
    telegram.send_message("olá")

    url, payload = chamadas[0]
    assert url == f"https://api.telegram.org/bot{TOKEN_FALSO}/sendMessage"
    assert payload == {"chat_id": "999", "text": "olá"}


def test_resposta_de_erro_vira_notification_error(configurado, monkeypatch):
    resposta = FakeResponse(400, {"description": "chat not found"})
    monkeypatch.setattr(telegram.requests, "post", lambda *a, **k: resposta)
    with pytest.raises(NotificationError, match="chat not found"):
        telegram.send_message("oi")


def test_erro_de_conexao_nao_vaza_o_token(configurado, monkeypatch):
    def fake_post(*args, **kwargs):
        raise requests.exceptions.ConnectionError(
            f"falha em https://api.telegram.org/bot{TOKEN_FALSO}/sendMessage"
        )

    monkeypatch.setattr(telegram.requests, "post", fake_post)
    with pytest.raises(NotificationError) as info:
        telegram.send_message("oi")
    assert TOKEN_FALSO not in str(info.value)