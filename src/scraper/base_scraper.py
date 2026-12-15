"""Estrutura base para scrapers de lojas e utilitários de extração de preço."""

import logging
import re
from abc import ABC, abstractmethod

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 15  # segundos
DEFAULT_HEADERS = {
    "User-Agent": "PriceTrackerBot/0.1 (projeto pessoal de estudo)",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}

# Símbolo de moeda seguido de número, ex.: "R$ 1.299,90", "£51.77", "$ 10"
CURRENCY_PATTERN = re.compile(r"(?:R\$|£|\$|€)\s?\d[\d.,]*")


class ScraperError(Exception):
    """Erro genérico de coleta de preço."""


class PageUnavailableError(ScraperError):
    """A página não pôde ser acessada (rede, timeout, 404, 403, 5xx...)."""


class PriceNotFoundError(ScraperError):
    """A página foi baixada, mas não foi possível identificar o preço."""


def parse_price_text(text: str) -> float:
    """Converte um texto de preço em float.

    Aceita formatos brasileiros e internacionais:
        "R$ 1.299,90" -> 1299.90
        "£51.77"      -> 51.77
        "1,299.90"    -> 1299.90
        "R$ 1.299"    -> 1299.0

    Levanta ValueError se não houver um preço válido no texto.
    """
    # Mantém só dígitos, pontos e vírgulas; remove separadores soltos nas pontas
    cleaned = re.sub(r"[^\d.,]", "", text).strip(".,")
    if not cleaned:
        raise ValueError(f"Nenhum número encontrado em: {text!r}")

    last_dot = cleaned.rfind(".")
    last_comma = cleaned.rfind(",")

    decimal_sep = None
    if last_dot != -1 and last_comma != -1:
        # Os dois aparecem: o que vem por último é o separador decimal
        decimal_sep = "." if last_dot > last_comma else ","
    elif last_dot != -1 or last_comma != -1:
        sep = "." if last_dot != -1 else ","
        digits_after = len(cleaned) - cleaned.rfind(sep) - 1
        # Um único separador seguido de 3 dígitos é separador de milhar ("1.299")
        if cleaned.count(sep) == 1 and digits_after != 3:
            decimal_sep = sep

    if decimal_sep:
        int_part, dec_part = cleaned.rsplit(decimal_sep, 1)
        normalized = f"{re.sub(r'[.,]', '', int_part)}.{dec_part}"
    else:
        normalized = re.sub(r"[.,]", "", cleaned)

    price = float(normalized)
    if price <= 0:
        raise ValueError(f"Preço inválido: {price}")
    return price


class BaseScraper(ABC):
    """Classe-mãe de todos os scrapers.

    Cada loja cria uma subclasse e implementa apenas extract_price().
    """

    def fetch_html(self, url: str) -> BeautifulSoup:
        """Baixa a página e devolve o HTML analisado."""
        try:
            response = requests.get(
                url, headers=DEFAULT_HEADERS, timeout=REQUEST_TIMEOUT
            )
        except requests.exceptions.Timeout:
            raise PageUnavailableError(f"Tempo esgotado ao acessar {url}")
        except requests.exceptions.RequestException as erro:
            raise PageUnavailableError(f"Falha de conexão em {url}: {erro}")

        if response.status_code != 200:
            raise PageUnavailableError(
                f"Resposta HTTP {response.status_code} para {url}"
            )

        # Passamos os bytes (content) para o BeautifulSoup detectar a codificação
        # sozinho; com response.text, acentos e símbolos como "£" podem quebrar.
        return BeautifulSoup(response.content, "html.parser")

    @abstractmethod
    def extract_price(self, soup: BeautifulSoup) -> float:
        """Extrai o preço do HTML. Cada loja implementa a sua versão."""

    def validate_url(self, url: str) -> None:
        """Confere se a URL serve a este scraper (usado ao cadastrar um produto).

        O padrão aceita qualquer URL da loja. Scrapers mais exigentes sobrescrevem
        e levantam ScraperError se a URL não puder ser consultada.
        """

    def get_price(self, url: str) -> float:
        """Fluxo completo: baixar a página e extrair o preço."""
        logger.info("Consultando preço em %s", url)
        soup = self.fetch_html(url)
        price = self.extract_price(soup)
        logger.info("Preço encontrado: %.2f", price)
        return price

    # ----- Ferramentas reutilizáveis pelas subclasses -----

    @staticmethod
    def find_price_by_selectors(soup: BeautifulSoup, selectors: list[str]) -> float:
        """Tenta cada seletor CSS em ordem e devolve o primeiro preço válido."""
        for selector in selectors:
            element = soup.select_one(selector)
            if element is None:
                continue
            # Alguns sites guardam o preço no atributo "content" em vez do texto
            text = element.get("content") or element.get_text(strip=True)
            try:
                return parse_price_text(text)
            except ValueError:
                logger.debug("Seletor %r achou %r, mas não é preço", selector, text)
        raise PriceNotFoundError("Nenhum seletor encontrou um preço válido.")

    @staticmethod
    def find_price_by_regex(soup: BeautifulSoup) -> float:
        """Último recurso: procura um padrão de moeda no texto da página.

        Menos confiável (pode pegar o preço errado), por isso só é usado
        quando os seletores falham, e sempre registra um aviso.
        """
        match = CURRENCY_PATTERN.search(soup.get_text(" ", strip=True))
        if match is None:
            raise PriceNotFoundError("Nenhum padrão de preço encontrado na página.")
        logger.warning("Preço obtido por regex (menos confiável): %s", match.group())
        return parse_price_text(match.group())