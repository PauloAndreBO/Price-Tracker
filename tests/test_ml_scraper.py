"""Testes do scraper do Mercado Livre (sem rede, sem token)."""

import pytest

from src.scraper.base_scraper import ScraperError
from src.scraper.mercado_livre_scraper import InvalidItemUrlError, extract_item_id


def test_extrai_o_codigo_do_link_com_hifen():
    url = "https://produto.mercadolivre.com.br/MLB-1828680414-controle-xbox-series-s-lacrado-_JM"

    assert extract_item_id(url) == "MLB1828680414"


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