"""Escolhe qual scraper usar a partir do domínio da URL."""

from urllib.parse import urlparse

from src.scraper.base_scraper import BaseScraper, ScraperError
from src.scraper.mercado_livre_scraper import MercadoLivreScraper
from src.scraper.practice_scraper import PracticeScraper


class UnsupportedStoreError(ScraperError):
    """Não existe scraper para a loja da URL informada."""


# domínio -> classe do scraper. Novas lojas entram aqui.
SCRAPERS: dict[str, type[BaseScraper]] = {
    "books.toscrape.com": PracticeScraper,
    "produto.mercadolivre.com.br": MercadoLivreScraper,
    "mercadolivre.com.br": MercadoLivreScraper,  # cobre também o www.
}


def get_scraper(url: str) -> BaseScraper:
    """Devolve uma instância do scraper adequado para a URL."""
    host = urlparse(url).netloc.lower().removeprefix("www.")
    scraper_class = SCRAPERS.get(host)
    if scraper_class is None:
        raise UnsupportedStoreError(f"Loja não suportada: {host or url}")
    return scraper_class()