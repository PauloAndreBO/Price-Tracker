"""Configuração central do logging (terminal + arquivo com rotação)."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from src.config import settings

LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

MAX_LOG_BYTES = 1_000_000  # ~1 MB por arquivo
BACKUP_COUNT = 3           # mantém até 3 arquivos antigos


def setup_logging(level: int = logging.INFO, log_path: Path | None = None) -> None:
    """Configura o log no terminal e em arquivo. Chamar uma vez, na entrada do programa.

    É seguro chamar mais de uma vez: os handlers anteriores são substituídos.
    """
    if log_path is None:
        log_path = settings.LOG_PATH
    log_path.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(LOG_FORMAT, DATE_FORMAT)
    root = logging.getLogger()
    root.setLevel(level)

    # Remove handlers criados por uma chamada anterior (evita linhas duplicadas)
    for handler in list(root.handlers):
        if getattr(handler, "_price_tracker", False):
            root.removeHandler(handler)
            handler.close()

    handlers = [
        logging.StreamHandler(),
        RotatingFileHandler(
            log_path, maxBytes=MAX_LOG_BYTES, backupCount=BACKUP_COUNT, encoding="utf-8"
        ),
    ]
    for handler in handlers:
        handler.setFormatter(formatter)
        handler._price_tracker = True
        root.addHandler(handler)