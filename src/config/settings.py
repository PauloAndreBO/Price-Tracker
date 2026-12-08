"""Configurações centrais do projeto, carregadas do arquivo .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Raiz do projeto: settings.py -> config -> src -> price-tracker
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Lê o arquivo .env e coloca seus valores nas variáveis de ambiente
load_dotenv(BASE_DIR / ".env")


def _get_int(name: str, default: int) -> int:
    """Lê uma variável de ambiente inteira, com mensagem clara se estiver malformada."""
    raw = os.getenv(name, str(default))
    try:
        return int(raw)
    except ValueError:
        raise ValueError(
            f"{name} deve ser um número inteiro, mas o .env tem '{raw}'."
        ) from None


DATABASE_PATH = BASE_DIR / os.getenv("DATABASE_PATH", "data/price_tracker.db")
LOG_PATH = BASE_DIR / os.getenv("LOG_PATH", "data/logs/price_tracker.log")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
CHECK_INTERVAL_MINUTES = _get_int("CHECK_INTERVAL_MINUTES", 60)
ML_CLIENT_ID = os.getenv("ML_CLIENT_ID", "")
ML_CLIENT_SECRET = os.getenv("ML_CLIENT_SECRET", "")
ML_REDIRECT_URI = os.getenv("ML_REDIRECT_URI", "")
ML_TOKEN_PATH = BASE_DIR / os.getenv("ML_TOKEN_PATH", "data/ml_tokens.json")