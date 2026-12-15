"""Scraper do Mercado Livre: consulta o preço pela API oficial."""

import logging
import re
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from src.scraper.base_scraper import (
    DEFAULT_HEADERS,
    REQUEST_TIMEOUT,
    BaseScraper,
    PageUnavailableError,
    PriceNotFoundError,
    ScraperError,
)
from src.scraper.ml_auth import MercadoLivreAuthError, get_access_token

logger = logging.getLogger(__name__)

API_BASE = "https://api.mercadolibre.com"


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


def parse_sale_price(data: dict) -> float:
    """Lê o preço atual ('amount') da resposta do endpoint sale_price."""
    amount = data.get("amount") if isinstance(data, dict) else None
    if isinstance(amount, bool) or not isinstance(amount, (int, float)) or amount <= 0:
        raise PriceNotFoundError("A API não devolveu um preço válido (campo 'amount').")
    return float(amount)


class MercadoLivreScraper(BaseScraper):
    """Consulta o preço de um anúncio na API oficial do Mercado Livre.

    Não usa HTML: sobrescreve get_price() em vez de extract_price().
    """

    def extract_price(self, soup: BeautifulSoup) -> float:
        raise NotImplementedError("O Mercado Livre é consultado pela API, não por HTML.")

    def validate_url(self, url: str) -> None:
        extract_item_id(url)  # levanta InvalidItemUrlError se não for um anúncio
    
    def get_price(self, url: str) -> float:
        item_id = extract_item_id(url)
        logger.info("Consultando preço do anúncio %s na API do Mercado Livre", item_id)
        token = get_access_token()
        price = parse_sale_price(self._fetch_sale_price(item_id, token))
        logger.info("Preço encontrado: %.2f", price)
        return price

    @staticmethod
    def _fetch_sale_price(item_id: str, token: str) -> dict:
        try:
            response = requests.get(
                f"{API_BASE}/items/{item_id}/sale_price",
                params={"context": "channel_marketplace"},
                headers={
                    **DEFAULT_HEADERS,
                    "Accept": "application/json",
                    "Authorization": f"Bearer {token}",  # sempre no header
                },
                timeout=REQUEST_TIMEOUT,
            )
        except requests.exceptions.Timeout:
            raise PageUnavailableError(
                f"Tempo esgotado ao consultar o anúncio {item_id}"
            ) from None
        except requests.exceptions.RequestException:
            raise PageUnavailableError(
                f"Falha de conexão com a API do Mercado Livre (anúncio {item_id})"
            ) from None

        if response.status_code == 401:
            raise MercadoLivreAuthError(
                "A API recusou o token (401). "
                "Execute 'python -m scripts.get_ml_tokens' para autorizar de novo."
            )
        if response.status_code != 200:
            raise PageUnavailableError(
                f"Resposta HTTP {response.status_code} da API para o anúncio {item_id}"
            )
        try:
            return response.json()
        except ValueError:
            raise PriceNotFoundError(
                "A resposta da API do Mercado Livre não é um JSON válido."
            ) from None