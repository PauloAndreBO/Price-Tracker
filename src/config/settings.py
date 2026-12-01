"""Configurações centrais do projeto, carregadas do arquivo .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Raiz do projeto: settings.py -> config -> src -> price-tracker
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Lê o arquivo .env e coloca seus valores nas variáveis de ambiente
load_dotenv(BASE_DIR / ".env")

DATABASE_PATH = BASE_DIR / os.getenv("DATABASE_PATH", "data/price_tracker.db")