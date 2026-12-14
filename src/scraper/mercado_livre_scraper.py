"""Scraper do Mercado Livre (API oficial)."""

import re
from urllib.parse import urlparse

from src.scraper.base_scraper import ScraperError


class InvalidItemUrlError(ScraperError):
    """A URL não aponta para um anúncio do Mercado Livre que possamos consultar."""


# Links de catálogo (/p/MLB123...) usam outro tipo de código: não são anúncios
_CATALOGO = re.compile(r"/p/MLB\d+")
# Anúncio: MLB-1828680414 (com hífen) ou MLB1828680414 (sem hífen)
_ANUNCIO = re.compile(r"(?<![A-Z0-9])MLB-?(\d{6,})")


def extract_item_id(url: str) -> str:
    """Devolve o código do anúncio (ex.: 'MLB1828680414') a partir da URL."""
    path = urlparse(url).path

    if _CATALOGO.search(path):
        raise InvalidItemUrlError(
            "Este é um link de catálogo (/p/...). Use o link de um anúncio "
            "específico, que contém MLB-números."
        )
    match = _ANUNCIO.search(path)
    if not match:
        raise InvalidItemUrlError("Não encontrei o código do anúncio (MLB...) na URL.")
    return f"MLB{match.group(1)}"