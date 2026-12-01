"""Verificação de preços: consulta, histórico e comparação com o alvo."""

import logging
from dataclasses import dataclass

from src.scraper.base_scraper import ScraperError
from src.scraper.registry import get_scraper
from src.services import product_service

logger = logging.getLogger(__name__)


@dataclass
class CheckResult:
    """Resultado da verificação de um produto."""

    product_id: int
    product_name: str
    target_price: float
    current_price: float | None = None
    target_reached: bool = False
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def is_target_reached(current_price: float, target_price: float) -> bool:
    """O alvo é atingido quando o preço atual é menor ou igual ao desejado."""
    return current_price <= target_price


def check_product(product: dict) -> CheckResult:
    """Consulta o preço de um produto, grava no histórico e compara com o alvo."""
    result = CheckResult(
        product_id=product["id"],
        product_name=product["name"],
        target_price=product["target_price"],
    )

    try:
        scraper = get_scraper(product["url"])
        price = scraper.get_price(product["url"])
    except ScraperError as erro:
        logger.warning("Falha ao consultar '%s': %s", product["name"], erro)
        result.error = str(erro)
        return result

    product_service.add_price_record(product["id"], price)
    result.current_price = price
    result.target_reached = is_target_reached(price, product["target_price"])

    if result.target_reached:
        logger.info(
            "Alvo atingido: '%s' está a %.2f (alvo %.2f)",
            product["name"], price, product["target_price"],
        )
    return result


def check_all_products() -> list[CheckResult]:
    """Verifica todos os produtos ativos. Um erro não interrompe os demais."""
    results = []
    for product in product_service.list_products(only_active=True):
        try:
            results.append(check_product(product))
        except Exception as erro:  # rede de segurança: isola falhas inesperadas
            logger.exception("Erro inesperado ao verificar '%s'", product["name"])
            results.append(
                CheckResult(
                    product_id=product["id"],
                    product_name=product["name"],
                    target_price=product["target_price"],
                    error=f"Erro inesperado: {erro}",
                )
            )
    return results