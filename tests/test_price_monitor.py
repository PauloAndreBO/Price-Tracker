"""Testes do monitoramento (sem internet e com banco temporário)."""

import pytest

from src.database.models import init_db
from src.scraper.base_scraper import PriceNotFoundError
from src.services import price_monitor, product_service


class FakeScraper:
    """Scraper de mentira: devolve um preço fixo ou levanta um erro."""

    def __init__(self, price=None, error=None):
        self.price = price
        self.error = error

    def get_price(self, url):
        if self.error:
            raise self.error
        return self.price


@pytest.fixture(autouse=True)
def banco_temporario(tmp_path, monkeypatch):
    """Cada teste usa um banco novo e vazio, descartado ao final."""
    monkeypatch.setattr("src.database.connection.DATABASE_PATH", tmp_path / "teste.db")
    init_db()


@pytest.mark.parametrize(
    "atual, alvo, esperado",
    [(50, 50, True), (49.99, 50, True), (50.01, 50, False), (80, 50, False)],
)
def test_is_target_reached(atual, alvo, esperado):
    assert price_monitor.is_target_reached(atual, alvo) is esperado


def test_alvo_atingido_grava_historico(monkeypatch):
    monkeypatch.setattr(price_monitor, "get_scraper", lambda url: FakeScraper(price=45.0))
    pid = product_service.add_product("Item", "https://loja.test/a", 50.0)

    result = price_monitor.check_product(product_service.get_product(pid))

    assert result.ok and result.target_reached
    assert result.current_price == 45.0
    assert [h["price"] for h in product_service.get_price_history(pid)] == [45.0]


def test_acima_do_alvo_grava_historico(monkeypatch):
    monkeypatch.setattr(price_monitor, "get_scraper", lambda url: FakeScraper(price=60.0))
    pid = product_service.add_product("Item", "https://loja.test/a", 50.0)

    result = price_monitor.check_product(product_service.get_product(pid))

    assert result.ok and not result.target_reached
    assert len(product_service.get_price_history(pid)) == 1


def test_falha_do_scraper_nao_grava_historico(monkeypatch):
    erro = PriceNotFoundError("sem preço")
    monkeypatch.setattr(price_monitor, "get_scraper", lambda url: FakeScraper(error=erro))
    pid = product_service.add_product("Item", "https://loja.test/a", 50.0)

    result = price_monitor.check_product(product_service.get_product(pid))

    assert not result.ok
    assert "sem preço" in result.error
    assert product_service.get_price_history(pid) == []


def test_falha_em_um_produto_nao_interrompe_os_outros(monkeypatch):
    scrapers = {
        "https://loja.test/quebrado": FakeScraper(error=RuntimeError("boom")),
        "https://loja.test/ok": FakeScraper(price=30.0),
    }
    monkeypatch.setattr(price_monitor, "get_scraper", lambda url: scrapers[url])
    product_service.add_product("Quebrado", "https://loja.test/quebrado", 50.0)
    product_service.add_product("Saudável", "https://loja.test/ok", 50.0)

    results = price_monitor.check_all_products()

    assert len(results) == 2
    assert not results[0].ok
    assert results[1].ok and results[1].target_reached