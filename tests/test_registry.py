"""Testes do registry de scrapers (sem rede: só escolhe a classe)."""

import pytest

from src.scraper.mercado_livre_scraper import MercadoLivreScraper
from src.scraper.base_scraper import ScraperError
from src.scraper.practice_scraper import PracticeScraper
from src.scraper.registry import UnsupportedStoreError, get_scraper


def test_dominio_conhecido_devolve_o_scraper_da_loja():
    scraper = get_scraper("https://books.toscrape.com/catalogue/x_1/index.html")

    assert isinstance(scraper, PracticeScraper)


def test_ignora_www_e_maiusculas():
    scraper = get_scraper("https://WWW.Books.Toscrape.com/catalogue/x_1/index.html")

    assert isinstance(scraper, PracticeScraper)


def test_dominio_desconhecido_levanta_erro_com_o_dominio():
    with pytest.raises(UnsupportedStoreError, match="exemplo.com"):
        get_scraper("https://exemplo.com/produto")


def test_texto_que_nao_e_url_levanta_erro():
    with pytest.raises(UnsupportedStoreError):
        get_scraper("isso nao e uma url")


def test_erro_de_loja_e_um_scraper_error():
    # O price_monitor captura ScraperError: a loja não suportada não pode derrubar o ciclo
    assert issubclass(UnsupportedStoreError, ScraperError)


def test_dominio_do_mercado_livre_devolve_o_scraper_dele():
    url = "https://produto.mercadolivre.com.br/MLB-1828680414-controle-_JM"

    assert isinstance(get_scraper(url), MercadoLivreScraper)


def test_mercado_livre_com_www_tambem_funciona():
    assert isinstance(get_scraper("https://www.mercadolivre.com.br/x/MLB-123456789-y"), MercadoLivreScraper)

def test_scraper_de_html_aceita_qualquer_url_da_loja():
    assert PracticeScraper().validate_url("https://books.toscrape.com/qualquer") is None