"""Verificação de preços: consulta, histórico, comparação e alertas."""

import logging
from dataclasses import dataclass

from src.notifications.telegram import NotificationError, send_message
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
    notified: bool = False
    error: str | None = None
    notify_error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def is_target_reached(current_price: float, target_price: float) -> bool:
    """O alvo é atingido quando o preço atual é menor ou igual ao desejado."""
    return current_price <= target_price


def should_notify(
    current_price: float, target_price: float, last_notified_price: float | None
) -> bool:
    """Decide se vale enviar um alerta, evitando repetições.

    Notifica se o alvo foi atingido E (nunca houve aviso OU o preço
    caiu abaixo do último preço avisado).
    """
    if not is_target_reached(current_price, target_price):
        return False
    if last_notified_price is None:
        return True
    return current_price < last_notified_price


def build_message(product: dict, price: float) -> str:
    """Monta o texto do alerta."""
    return (
        "🔔 Alvo atingido!\n\n"
        f"{product['name']}\n"
        f"Preço atual: {price:.2f}\n"
        f"Seu alvo: {product['target_price']:.2f}\n\n"
        f"{product['url']}"
    )


def _notify_if_needed(product: dict, result: CheckResult) -> None:
    """Envia o alerta se a regra permitir e atualiza o registro anti-repetição."""
    price = result.current_price
    last_notified = product["last_notified_price"]

    if should_notify(price, product["target_price"], last_notified):
        try:
            send_message(build_message(product, price))
        except NotificationError as erro:
            # Não marcamos como notificado: a próxima verificação tenta de novo
            logger.error("Falha ao notificar '%s': %s", product["name"], erro)
            result.notify_error = str(erro)
            return
        product_service.set_last_notified_price(product["id"], price)
        result.notified = True
    elif not result.target_reached and last_notified is not None:
        # Preço voltou acima do alvo: zera, para avisar de novo numa próxima queda
        product_service.set_last_notified_price(product["id"], None)


def check_product(product: dict) -> CheckResult:
    """Consulta o preço, grava no histórico, compara com o alvo e notifica."""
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
    _notify_if_needed(product, result)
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