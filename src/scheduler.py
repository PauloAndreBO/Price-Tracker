
"""Agendamento: executa as verificações de preço em intervalos regulares."""

import logging
import time
from dataclasses import dataclass

import schedule

from src.config import settings
from src.config.logging_config import setup_logging
from src.database.models import init_db
from src.services.price_monitor import CheckResult, check_all_products

logger = logging.getLogger(__name__)


@dataclass
class CycleSummary:
    """Resumo de um ciclo de verificação.

    `checked` é o total de produtos processados (inclui os que deram erro).
    """

    checked: int = 0
    targets_reached: int = 0
    notified: int = 0
    errors: int = 0


def summarize_cycle(results: list[CheckResult]) -> CycleSummary:
    """Conta os resultados de um ciclo. Função pura: sem rede, sem banco."""
    return CycleSummary(
        checked=len(results),
        targets_reached=sum(1 for r in results if r.target_reached),
        notified=sum(1 for r in results if r.notified),
        errors=sum(1 for r in results if not r.ok),
    )


def run_cycle() -> CycleSummary | None:
    """Executa um ciclo completo e registra o resumo no log.

    Nunca propaga exceções comuns: se algo inesperado acontecer (ex.: o banco
    travar), registramos e devolvemos None, e o agendador segue vivo.
    """
    logger.info("Iniciando ciclo de verificação...")
    try:
        results = check_all_products()
    except Exception:
        logger.exception("Falha inesperada no ciclo; o agendador continua ativo")
        return None

    summary = summarize_cycle(results)
    logger.info(
        "Ciclo concluído: %d verificado(s), %d alvo(s) atingido(s), "
        "%d notificado(s), %d erro(s)",
        summary.checked,
        summary.targets_reached,
        summary.notified,
        summary.errors,
    )
    return summary


def start(interval_minutes: int | None = None) -> None:
    """Roda um ciclo imediato e depois repete a cada `interval_minutes`.

    Bloqueia até o usuário pressionar Ctrl+C.
    """
    if interval_minutes is None:
        interval_minutes = settings.CHECK_INTERVAL_MINUTES
    if interval_minutes < 1:
        raise ValueError("O intervalo deve ser de pelo menos 1 minuto.")

    scheduler = schedule.Scheduler()
    scheduler.every(interval_minutes).minutes.do(run_cycle)
    logger.info(
        "Monitoramento iniciado: verificação a cada %d minuto(s). "
        "Pressione Ctrl+C para encerrar.",
        interval_minutes,
    )

    try:
        run_cycle()  # ciclo imediato, sem esperar o primeiro intervalo
        while True:
            scheduler.run_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Monitoramento encerrado pelo usuário (Ctrl+C).")


if __name__ == "__main__":
    # Entrada temporária; na Etapa 7 isso passa a ser um comando do main.py
    setup_logging()
    init_db()
    start()
