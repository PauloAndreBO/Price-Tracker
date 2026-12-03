"""Testes da leitura de configurações numéricas."""

import pytest

from src.config.settings import _get_int


def test_usa_o_valor_da_variavel(monkeypatch):
    monkeypatch.setenv("TESTE_INTERVALO", "15")

    assert _get_int("TESTE_INTERVALO", 60) == 15


def test_usa_o_padrao_quando_a_variavel_nao_existe(monkeypatch):
    monkeypatch.delenv("TESTE_INTERVALO", raising=False)

    assert _get_int("TESTE_INTERVALO", 60) == 60


def test_valor_malformado_da_mensagem_clara(monkeypatch):
    monkeypatch.setenv("TESTE_INTERVALO", "abc")

    with pytest.raises(ValueError, match="TESTE_INTERVALO.*'abc'"):
        _get_int("TESTE_INTERVALO", 60)