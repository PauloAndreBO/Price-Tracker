"""Testes do scraper do Mercado Livre (sem rede e sem token real)."""

import pytest

from src.scraper import mercado_livre_scraper as ml
from src.scraper.base_scraper import PageUnavailableError, PriceNotFoundError, ScraperError
from src.scraper.mercado_livre_scraper import InvalidItemUrlError, extract_item_id
from src.scraper.ml_auth import MercadoLivreAuthError

URL = "https://produto.mercadolivre.com.br/MLB-1828680414-controle-xbox-series-s-lacrado-_JM"


class _Resposta:
    def __init__(self, status, corpo):
        self.status_code = status
        self._corpo = corpo

    def json(self):
        if self._corpo is None:
            raise ValueError("sem JSON")
        return self._corpo


@pytest.fixture
def token_falso(monkeypatch):
    monkeypatch.setattr(ml, "get_access_token", lambda: "token-falso")


# ----- extract_item_id -----

def test_extrai_o_codigo_do_link_com_hifen():
    assert extract_item_id(URL) == "MLB1828680414"


def test_extrai_o_codigo_sem_hifen():
    url = "https://produto.mercadolivre.com.br/MLB1828680414-controle-xbox-_JM"

    assert extract_item_id(url) == "MLB1828680414"


def test_ignora_a_query_string():
    url = "https://produto.mercadolivre.com.br/MLB-1828680414-controle-_JM?matt_tool=123#origem"

    assert extract_item_id(url) == "MLB1828680414"


def test_link_de_catalogo_e_recusado_com_explicacao():
    url = "https://www.mercadolivre.com.br/controle-xbox/p/MLB16268158"

    with pytest.raises(InvalidItemUrlError, match="catálogo"):
        extract_item_id(url)


def test_url_sem_codigo_de_anuncio():
    with pytest.raises(InvalidItemUrlError, match="MLB"):
        extract_item_id("https://www.mercadolivre.com.br/ofertas")


def test_codigo_na_query_string_nao_conta():
    with pytest.raises(InvalidItemUrlError):
        extract_item_id("https://exemplo.com/pagina?ref=MLB-1234567890")


def test_erro_de_url_e_um_scraper_error():
    # O price_monitor captura ScraperError: um link ruim não derruba o ciclo
    assert issubclass(InvalidItemUrlError, ScraperError)


# ----- MercadoLivreScraper.get_price -----

def test_get_price_devolve_o_amount_e_envia_o_token_no_header(monkeypatch, token_falso):
    chamada = {}

    def get_falso(url, **kwargs):
        chamada["url"] = url
        chamada["kwargs"] = kwargs
        return _Resposta(200, {"amount": 599.9, "regular_amount": 699.9, "currency_id": "BRL"})

    monkeypatch.setattr(ml.requests, "get", get_falso)

    preco = ml.MercadoLivreScraper().get_price(URL)

    assert preco == 599.9
    assert chamada["url"].endswith("/items/MLB1828680414/sale_price")
    assert chamada["kwargs"]["params"] == {"context": "channel_marketplace"}
    assert chamada["kwargs"]["headers"]["Authorization"] == "Bearer token-falso"
    assert "token-falso" not in chamada["url"]  # nunca na URL


def test_anuncio_inexistente_vira_page_unavailable(monkeypatch, token_falso):
    monkeypatch.setattr(ml.requests, "get", lambda *a, **k: _Resposta(404, {}))

    with pytest.raises(PageUnavailableError, match="404"):
        ml.MercadoLivreScraper().get_price(URL)


def test_token_recusado_pede_nova_autorizacao(monkeypatch, token_falso):
    monkeypatch.setattr(ml.requests, "get", lambda *a, **k: _Resposta(401, {}))

    with pytest.raises(MercadoLivreAuthError, match="get_ml_tokens"):
        ml.MercadoLivreScraper().get_price(URL)


def test_timeout_vira_page_unavailable(monkeypatch, token_falso):
    def demora(*args, **kwargs):
        raise ml.requests.exceptions.Timeout()

    monkeypatch.setattr(ml.requests, "get", demora)

    with pytest.raises(PageUnavailableError, match="Tempo esgotado"):
        ml.MercadoLivreScraper().get_price(URL)


def test_falha_de_conexao_vira_page_unavailable(monkeypatch, token_falso):
    def sem_rede(*args, **kwargs):
        raise ml.requests.exceptions.ConnectionError("sem rede")

    monkeypatch.setattr(ml.requests, "get", sem_rede)

    with pytest.raises(PageUnavailableError, match="conexão"):
        ml.MercadoLivreScraper().get_price(URL)


@pytest.mark.parametrize(
    "corpo",
    [{}, {"amount": 0}, {"amount": None}, {"amount": "abc"}],
)
def test_resposta_sem_preco_valido(monkeypatch, token_falso, corpo):
    monkeypatch.setattr(ml.requests, "get", lambda *a, **k: _Resposta(200, corpo))

    with pytest.raises(PriceNotFoundError):
        ml.MercadoLivreScraper().get_price(URL)


def test_resposta_que_nao_e_json(monkeypatch, token_falso):
    monkeypatch.setattr(ml.requests, "get", lambda *a, **k: _Resposta(200, None))

    with pytest.raises(PriceNotFoundError, match="JSON"):
        ml.MercadoLivreScraper().get_price(URL)


def test_link_de_catalogo_falha_antes_de_usar_token_ou_rede(monkeypatch):
    def nao_deveria_chamar(*args, **kwargs):
        raise AssertionError("não deveria usar token nem rede")

    monkeypatch.setattr(ml, "get_access_token", nao_deveria_chamar)
    monkeypatch.setattr(ml.requests, "get", nao_deveria_chamar)

    with pytest.raises(InvalidItemUrlError):
        ml.MercadoLivreScraper().get_price("https://www.mercadolivre.com.br/x/p/MLB16268158")


def test_falha_do_token_e_propagada(monkeypatch):
    def sem_token():
        raise MercadoLivreAuthError("Tokens não encontrados.")

    monkeypatch.setattr(ml, "get_access_token", sem_token)

    with pytest.raises(MercadoLivreAuthError):
        ml.MercadoLivreScraper().get_price(URL)

def test_validate_url_aceita_anuncio_e_recusa_catalogo():
    scraper = ml.MercadoLivreScraper()

    assert scraper.validate_url(URL) is None
    with pytest.raises(InvalidItemUrlError):
        scraper.validate_url("https://www.mercadolivre.com.br/x/p/MLB16268158")