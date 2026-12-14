"""Testes do módulo de tokens do Mercado Livre (arquivo temporário, sem rede)."""

import pytest

from src.config import settings
from src.scraper import ml_auth
from src.scraper.base_scraper import ScraperError
from src.scraper.ml_auth import MercadoLivreAuthError


@pytest.fixture(autouse=True)
def ambiente(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "ML_TOKEN_PATH", tmp_path / "tokens.json")
    monkeypatch.setattr(settings, "ML_CLIENT_ID", "app123")
    monkeypatch.setattr(settings, "ML_CLIENT_SECRET", "segredo-super-secreto")


def _registro(expires_at: float = 10_000.0) -> dict:
    return {
        "access_token": "acesso-antigo",
        "refresh_token": "refresh-antigo",
        "expires_at": expires_at,
        "user_id": 1,
        "scope": "read offline_access",
    }


class _Resposta:
    def __init__(self, status: int, corpo: dict):
        self.status_code = status
        self._corpo = corpo

    def json(self):
        return self._corpo


def test_salvar_e_carregar_devolve_o_mesmo_registro():
    ml_auth.save_tokens(_registro())

    assert ml_auth.load_tokens() == _registro()
    assert not settings.ML_TOKEN_PATH.with_suffix(".tmp").exists()


def test_carregar_sem_arquivo_explica_o_que_fazer():
    with pytest.raises(MercadoLivreAuthError, match="get_ml_tokens"):
        ml_auth.load_tokens()


def test_arquivo_corrompido_vira_erro_claro():
    settings.ML_TOKEN_PATH.write_text("isto não é json", encoding="utf-8")

    with pytest.raises(MercadoLivreAuthError, match="ilegível"):
        ml_auth.load_tokens()


@pytest.mark.parametrize(
    "expires_at, esperado",
    [
        (5000.0, False),  # faltam 4000 s: de sobra
        (1200.0, True),   # faltam 200 s: dentro da margem de 300 s
        (900.0, True),    # já expirou
    ],
)
def test_precisa_renovar_perto_da_expiracao(expires_at, esperado):
    assert ml_auth.needs_refresh(_registro(expires_at), now=1000.0) is esperado


def test_token_valido_nao_usa_a_rede(monkeypatch):
    def nao_deveria_chamar(*args, **kwargs):
        raise AssertionError("não deveria usar a rede")

    monkeypatch.setattr(ml_auth.requests, "post", nao_deveria_chamar)
    ml_auth.save_tokens(_registro(expires_at=10_000.0))

    assert ml_auth.get_access_token(now=1000.0) == "acesso-antigo"


def test_token_expirado_e_renovado_e_o_novo_refresh_token_e_salvo(monkeypatch):
    ml_auth.save_tokens(_registro(expires_at=900.0))
    enviados = {}

    def post_falso(url, data, **kwargs):
        enviados.update(data)
        return _Resposta(
            200,
            {
                "access_token": "acesso-novo",
                "refresh_token": "refresh-novo",
                "expires_in": 21600,
                "user_id": 1,
                "scope": "read offline_access",
            },
        )

    monkeypatch.setattr(ml_auth.requests, "post", post_falso)

    token = ml_auth.get_access_token(now=1000.0)

    assert token == "acesso-novo"
    assert enviados["grant_type"] == "refresh_token"
    assert enviados["refresh_token"] == "refresh-antigo"
    salvo = ml_auth.load_tokens()
    assert salvo["refresh_token"] == "refresh-novo"
    assert salvo["expires_at"] == 22600.0


def test_invalid_grant_pede_nova_autorizacao_e_preserva_o_arquivo(monkeypatch):
    ml_auth.save_tokens(_registro(expires_at=900.0))
    monkeypatch.setattr(
        ml_auth.requests, "post", lambda *a, **k: _Resposta(400, {"error": "invalid_grant"})
    )

    with pytest.raises(MercadoLivreAuthError, match="get_ml_tokens"):
        ml_auth.get_access_token(now=1000.0)

    assert ml_auth.load_tokens()["refresh_token"] == "refresh-antigo"


def test_falha_de_conexao_preserva_o_arquivo(monkeypatch):
    ml_auth.save_tokens(_registro(expires_at=900.0))

    def sem_rede(*args, **kwargs):
        raise ml_auth.requests.ConnectionError("sem rede")

    monkeypatch.setattr(ml_auth.requests, "post", sem_rede)

    with pytest.raises(MercadoLivreAuthError, match="conexão"):
        ml_auth.get_access_token(now=1000.0)

    assert ml_auth.load_tokens()["refresh_token"] == "refresh-antigo"


def test_erro_nao_vaza_segredos(monkeypatch):
    ml_auth.save_tokens(_registro(expires_at=900.0))
    corpo = {"error": "invalid_grant", "message": "refresh-antigo segredo-super-secreto"}
    monkeypatch.setattr(ml_auth.requests, "post", lambda *a, **k: _Resposta(400, corpo))

    with pytest.raises(MercadoLivreAuthError) as erro:
        ml_auth.get_access_token(now=1000.0)

    assert "refresh-antigo" not in str(erro.value)
    assert "segredo-super-secreto" not in str(erro.value)


def test_erro_de_autenticacao_e_um_scraper_error():
    # O price_monitor captura ScraperError: uma falha de token não derruba o ciclo
    assert issubclass(MercadoLivreAuthError, ScraperError)