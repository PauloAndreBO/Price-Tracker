"""Testes do script de tokens do Mercado Livre (sem rede)."""

import pytest

from scripts import get_ml_tokens as ml
from src.config import settings


@pytest.fixture(autouse=True)
def credenciais(monkeypatch):
    monkeypatch.setattr(settings, "ML_CLIENT_ID", "app123")
    monkeypatch.setattr(settings, "ML_CLIENT_SECRET", "segredo-super-secreto")
    monkeypatch.setattr(settings, "ML_REDIRECT_URI", "https://localhost/callback")


def test_url_de_autorizacao_tem_os_parametros():
    url = ml.build_auth_url("abc")

    assert url.startswith("https://auth.mercadolivre.com.br/authorization?")
    assert "response_type=code" in url
    assert "client_id=app123" in url
    assert "state=abc" in url


def test_extrai_o_code():
    url = "https://localhost/callback?code=TG-123&state=abc"

    assert ml.extract_code(url, "abc") == "TG-123"


def test_state_diferente_e_rejeitado():
    with pytest.raises(ValueError, match="state"):
        ml.extract_code("https://localhost/callback?code=TG-1&state=outro", "abc")


def test_erro_devolvido_pelo_mercado_livre():
    with pytest.raises(ValueError, match="access_denied"):
        ml.extract_code("https://localhost/callback?error=access_denied&state=abc", "abc")


def test_url_sem_code():
    with pytest.raises(ValueError, match="code"):
        ml.extract_code("https://localhost/callback?state=abc", "abc")


def test_registro_calcula_a_expiracao():
    payload = {
        "access_token": "a",
        "refresh_token": "r",
        "expires_in": 21600,
        "user_id": 1,
        "scope": "read offline_access",
    }

    registro = ml.build_token_record(payload, now=1000.0)

    assert registro["expires_at"] == 22600.0
    assert registro["refresh_token"] == "r"


def test_sem_refresh_token_explica_o_motivo():
    with pytest.raises(ValueError, match="Offline"):
        ml.build_token_record({"access_token": "a", "expires_in": 100})


class _RespostaFalsa:
    status_code = 400

    def json(self):
        return {"message": "invalid_grant"}


def test_erro_na_troca_nao_vaza_o_secret(monkeypatch):
    monkeypatch.setattr(ml.requests, "post", lambda *a, **k: _RespostaFalsa())

    with pytest.raises(RuntimeError) as erro:
        ml.exchange_code("TG-1")

    assert "400" in str(erro.value)
    assert "segredo-super-secreto" not in str(erro.value)

def test_recusa_valores_de_exemplo_do_env(monkeypatch, capsys):
    monkeypatch.setattr(settings, "ML_CLIENT_ID", "seu_app_id_aqui")

    assert ml.main() == 1
    assert "ML_CLIENT_ID" in capsys.readouterr().out