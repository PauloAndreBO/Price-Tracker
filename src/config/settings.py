"""Configurações centrais do projeto, carregadas do arquivo .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Raiz do projeto: settings.py -> config -> src -> price-tracker
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Lê o arquivo .env e coloca seus valores nas variáveis de ambiente
load_dotenv(BASE_DIR / ".env")

DATABASE_PATH = BASE_DIR / os.getenv("DATABASE_PATH", "data/price_tracker.db")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
CHECK_INTERVAL_MINUTES = int(os.getenv("CHECK_INTERVAL_MINUTES", "60"))
LOG_PATH = BASE_DIR / os.getenv("LOG_PATH", "data/logs/price_tracker.log")