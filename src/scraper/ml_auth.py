"""Tokens do Mercado Livre: leitura, renovação e gravação segura."""

import json
import logging
import os
import time

import requests

from src.config import settings
from src.scraper.base_scraper import ScraperError

logger = logging.getLogger(__name__)

TOKEN_URL = "https://api.mercadolibre.com/oauth/token"
TIMEOUT = 15
REFRESH_MARGIN_SECONDS = 300  # renova 5 minutos antes de expirar

_REAUTORIZAR = "Execute 'python -m scripts.get_ml_tokens' para autorizar de novo."


class MercadoLivreAuthError(ScraperError):
    """Não foi possível obter um access token válido do Mercado Livre."""


def build_token_record(payload: dict, now: float | None = None) -> dict:
    """Converte a resposta da API no registro que guardamos em arquivo."""
    if "refresh_token" not in payload:
        raise ValueError(
            "A resposta não trouxe refresh_token. Confira se o app tem "
            "'Acesso offline (Offline Access)' ativado."
        )
    now = time.time() if now is None else now
    return {
        "access_token": payload["access_token"],
        "refresh_token": payload["refresh_token"],
        "expires_at": now + int(payload["expires_in"]),
        "user_id": payload.get("user_id"),
        "scope": payload.get("scope", ""),
    }


def save_tokens(record: dict) -> None:
    """Grava os tokens sem risco de deixar o arquivo pela metade."""
    path = settings.ML_TOKEN_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    temporario = path.with_suffix(".tmp")
    temporario.write_text(json.dumps(record, indent=2), encoding="utf-8")
    os.replace(temporario, path)  # troca de uma só vez


def load_tokens() -> dict:
    """Lê os tokens do arquivo, com mensagem clara se faltarem ou estiverem ruins."""
    try:
        record = json.loads(settings.ML_TOKEN_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise MercadoLivreAuthError(
            f"Tokens do Mercado Livre não encontrados. {_REAUTORIZAR}"
        ) from None
    except (OSError, ValueError):
        raise MercadoLivreAuthError(
            f"Arquivo de tokens do Mercado Livre ilegível. {_REAUTORIZAR}"
        ) from None

    campos = {"access_token", "refresh_token", "expires_at"}
    if not isinstance(record, dict) or not campos <= record.keys():
        raise MercadoLivreAuthError(
            f"Arquivo de tokens do Mercado Livre incompleto. {_REAUTORIZAR}"
        )
    return record


def needs_refresh(record: dict, now: float | None = None) -> bool:
    """True se o access token já expirou ou está para expirar."""
    now = time.time() if now is None else now
    return record["expires_at"] - now < REFRESH_MARGIN_SECONDS


def refresh_tokens(record: dict, now: float | None = None) -> dict:
    """Renova o access token e grava o novo refresh token (de uso único)."""
    try:
        response = requests.post(
            TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "client_id": settings.ML_CLIENT_ID,
                "client_secret": settings.ML_CLIENT_SECRET,
                "refresh_token": record["refresh_token"],
            },
            headers={"accept": "application/json"},
            timeout=TIMEOUT,
        )
    except requests.RequestException:
        # Falha de rede: o refresh token não foi gasto, pode tentar de novo depois
        raise MercadoLivreAuthError(
            "Falha de conexão ao renovar o token do Mercado Livre."
        ) from None

    if response.status_code != 200:
        try:
            erro = str(response.json().get("error", ""))
        except ValueError:
            erro = ""
        if erro == "invalid_client":
            raise MercadoLivreAuthError(
                "O Mercado Livre recusou o app (invalid_client). "
                "Confira ML_CLIENT_ID e ML_CLIENT_SECRET no .env."
            )
        if erro == "invalid_grant":
            raise MercadoLivreAuthError(
                f"O Mercado Livre recusou a renovação (invalid_grant). {_REAUTORIZAR}"
            )
        raise MercadoLivreAuthError(
            f"Falha ao renovar o token (HTTP {response.status_code}). {erro}".strip()
        )

    try:
        novo = build_token_record(response.json(), now)
    except (ValueError, KeyError, TypeError):
        raise MercadoLivreAuthError(
            "Resposta inesperada do Mercado Livre ao renovar o token."
        ) from None

    # Gravar ANTES de usar: o refresh token antigo já não vale mais
    try:
        save_tokens(novo)
    except OSError:
        raise MercadoLivreAuthError(
            "O token foi renovado, mas não consegui gravar o arquivo, e o refresh "
            f"token antigo não vale mais. {_REAUTORIZAR}"
        ) from None

    logger.info("Access token do Mercado Livre renovado.")
    return novo


def get_access_token(now: float | None = None) -> str:
    """Devolve um access token válido, renovando-o se for preciso."""
    record = load_tokens()
    if needs_refresh(record, now):
        record = refresh_tokens(record, now)
    return record["access_token"]