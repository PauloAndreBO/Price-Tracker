"""Scraper de treino para o site books.toscrape.com."""

from bs4 import BeautifulSoup

from src.scraper.base_scraper import BaseScraper, PriceNotFoundError


class PracticeScraper(BaseScraper):
    """Extrai o preço de uma página de livro do books.toscrape.com."""

    # Seletores em ordem de confiança: tenta o primeiro, depois o segundo...
    PRICE_SELECTORS = [
        "p.price_color",
        "[itemprop='price']",
        ".product_main .price",
    ]

    def extract_price(self, soup: BeautifulSoup) -> float:
        try:
            return self.find_price_by_selectors(soup, self.PRICE_SELECTORS)
        except PriceNotFoundError:
            # Seletores falharam: tenta o plano B (regex)
            return self.find_price_by_regex(soup)