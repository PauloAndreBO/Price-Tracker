"""Testes da conversão de texto em preço."""

import pytest

from src.scraper.base_scraper import parse_price_text


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("R$ 1.299,90", 1299.90),
        ("R$1.299,90", 1299.90),
        ("£51.77", 51.77),
        ("1,299.90", 1299.90),
        ("R$ 1.299", 1299.0),
        ("R$ 99,90", 99.90),
        ("$ 10", 10.0),
        ("  R$ 2.500.000,00 ", 2500000.0),
    ],
)
def test_converte_precos_validos(texto, esperado):
    assert parse_price_text(texto) == esperado


@pytest.mark.parametrize("texto", ["", "sem preço", "R$", "R$ 0,00"])
def test_rejeita_textos_invalidos(texto):
    with pytest.raises(ValueError):
        parse_price_text(texto)