"""Testes da configuração de logging (usa arquivo temporário)."""

import logging

import pytest

from src.config.logging_config import setup_logging


@pytest.fixture(autouse=True)
def restaura_logging():
    """Devolve o logger raiz ao estado original depois de cada teste."""
    root = logging.getLogger()
    nivel = root.level
    yield
    for handler in list(root.handlers):
        if getattr(handler, "_price_tracker", False):
            root.removeHandler(handler)
            handler.close()
    root.setLevel(nivel)


def _flush():
    for handler in logging.getLogger().handlers:
        handler.flush()


def test_mensagem_chega_ao_arquivo(tmp_path):
    arquivo = tmp_path / "logs" / "teste.log"  # a subpasta ainda não existe

    setup_logging(log_path=arquivo)
    logging.getLogger("teste").info("mensagem de teste")
    _flush()

    assert "mensagem de teste" in arquivo.read_text(encoding="utf-8")


def test_chamar_duas_vezes_nao_duplica_linhas(tmp_path):
    arquivo = tmp_path / "teste.log"

    setup_logging(log_path=arquivo)
    setup_logging(log_path=arquivo)
    logging.getLogger("teste").info("so uma vez")
    _flush()

    assert arquivo.read_text(encoding="utf-8").count("so uma vez") == 1