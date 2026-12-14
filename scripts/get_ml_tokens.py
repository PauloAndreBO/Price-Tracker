"""Obtém os primeiros tokens do Mercado Livre. Executar uma única vez:

    python -m scripts.get_ml_tokens
"""

import json
import secrets
import sys
import time
from urllib.parse import parse_qs, urlencode, urlparse

import requests

from src.config import settings

AUTH_URL = "https://auth.mercadolivre.com.br/authorization"
TOKEN_URL = "https://api.mercadolibre.com/oauth/token"
TIMEOUT = 15


def build_auth_url(state: str) -> str:
    """Monta o endereço que você abre no navegador para autorizar o app."""
    params = {
        "response_type": "code",
        "client_id": settings.ML_CLIENT_ID,
        "redirect_uri": settings.ML_REDIRECT_URI,
        "state": state,
    }
    return f"{AUTH_URL}?{urlencode(params)}"


def extract_code(redirected_url: str, expected_state: str) -> str:
    """Tira o 'code' da URL colada, conferindo o 'state' e possíveis erros."""
    query = parse_qs(urlparse(redirected_url.strip()).query)

    if "error" in query:
        raise ValueError(f"O Mercado Livre devolveu um erro: {query['error'][0]}")
    if query.get("state", [""])[0] != expected_state:
        raise ValueError("O 'state' não confere. Gere uma nova URL e tente de novo.")
    code = query.get("code", [""])[0]
    if not code:
        raise ValueError("Não encontrei o parâmetro 'code' na URL colada.")
    return code


def exchange_code(code: str) -> dict:
    """Troca o código de autorização pelos tokens."""
    response = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "client_id": settings.ML_CLIENT_ID,
            "client_secret": settings.ML_CLIENT_SECRET,
            "code": code,
            "redirect_uri": settings.ML_REDIRECT_URI,
        },
        headers={"accept": "application/json"},
        timeout=TIMEOUT,
    )
    if response.status_code != 200:
        # Só mostramos a mensagem da API, nunca os dados que enviamos
        try:
            detail = response.json().get("message", "")
        except ValueError:
            detail = ""
        raise RuntimeError(
            f"Falha ao trocar o código (HTTP {response.status_code}). {detail}".strip()
        )
    return response.json()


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
    path = settings.ML_TOKEN_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")


def main() -> int:
    faltando = [
        nome
        for nome in ("ML_CLIENT_ID", "ML_CLIENT_SECRET", "ML_REDIRECT_URI")
        if not getattr(settings, nome) or getattr(settings, nome).startswith("seu_")
    ]
    if faltando:    
        print(f"Erro: preencha com valores reais no .env: {', '.join(faltando)}")
        return 1

    state = secrets.token_urlsafe(16)
    print("1. Abra este endereço no navegador, logado na conta que criou o app:\n")
    print(build_auth_url(state))
    print("\n2. Autorize o aplicativo.")
    print("3. O navegador vai tentar abrir 'localhost' e mostrar uma página de erro.")
    print("   Isso é esperado. Copie a URL COMPLETA da barra de endereço.\n")
    redirected = input("Cole aqui a URL completa: ")

    try:
        code = extract_code(redirected, state)
        record = build_token_record(exchange_code(code))
    except (ValueError, RuntimeError) as erro:
        print(f"Erro: {erro}")
        return 1
    except requests.RequestException:
        print("Erro: falha de conexão com o Mercado Livre.")
        return 1

    save_tokens(record)
    horas = (record["expires_at"] - time.time()) / 3600
    print(f"\nTokens salvos em {settings.ML_TOKEN_PATH}")
    print(f"Usuário: {record['user_id']} | escopos: {record['scope']}")
    print(f"O access token vale por cerca de {horas:.1f} h (a renovação é a 9.3).")
    return 0


if __name__ == "__main__":
    sys.exit(main())