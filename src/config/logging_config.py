
"""Configuração central do logging."""

import logging

LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(level: int = logging.INFO) -> None:
    """Configura o logging para o terminal. Chamar uma vez, na entrada do programa."""
    logging.basicConfig(level=level, format=LOG_FORMAT, datefmt=DATE_FORMAT)