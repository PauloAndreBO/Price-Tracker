"""Testes do monitoramento (sem internet, sem Telegram e com banco temporário)."""

import pytest

from src.database.models import init_db
from src.notifications.telegram import NotificationError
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


@pytest.fixture(autouse=True)
def mensagens(monkeypatch):
    """Troca o envio ao Telegram por uma lista que guarda as mensagens."""
    enviadas = []
    monkeypatch.setattr(price_monitor, "send_message", enviadas.append)
    return enviadas


def verificar(monkeypatch, product_id, preco):
    """Simula uma verificação em que a loja devolve o preço informado."""
    monkeypatch.setattr(price_monitor, "get_scraper", lambda url: FakeScraper(price=preco))
    return price_monitor.check_product(product_service.get_product(product_id))


@pytest.mark.parametrize(
    "atual, alvo, esperado",
    [(50, 50, True), (49.99, 50, True), (50.01, 50, False), (80, 50, False)],
)
def test_is_target_reached(atual, alvo, esperado):
    assert price_monitor.is_target_reached(atual, alvo) is esperado


@pytest.mark.parametrize(
    "atual, alvo, ultimo, esperado",
    [
        (45, 50, None, True),   # primeira vez abaixo do alvo
        (45, 50, 45, False),    # mesmo preço já notificado
        (44, 50, 45, True),     # caiu ainda mais
        (46, 50, 45, False),    # subiu um pouco, ainda abaixo do alvo
        (60, 50, None, False),  # acima do alvo
        (60, 50, 45, False),    # acima do alvo, mesmo com histórico
    ],
)
def test_should_notify(atual, alvo, ultimo, esperado):
    assert price_monitor.should_notify(atual, alvo, ultimo) is esperado


def test_alvo_atingido_grava_historico(monkeypatch):
    pid = product_service.add_product("Item", "https://loja.test/a", 50.0)

    result = verificar(monkeypatch, pid, 45.0)

    assert result.ok and result.target_reached
    assert result.current_price == 45.0
    assert [h["price"] for h in product_service.get_price_history(pid)] == [45.0]


def test_acima_do_alvo_grava_historico(monkeypatch):
    pid = product_service.add_product("Item", "https://loja.test/a", 50.0)

    result = verificar(monkeypatch, pid, 60.0)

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


# ----- Notificações -----

def test_notifica_quando_alvo_atingido(monkeypatch, mensagens):
    pid = product_service.add_product("Fone", "https://loja.test/a", 50.0)

    result = verificar(monkeypatch, pid, 45.0)

    assert result.notified
    assert len(mensagens) == 1
    assert "Fone" in mensagens[0] and "45.00" in mensagens[0]
    assert product_service.get_product(pid)["last_notified_price"] == 45.0


def test_nao_repete_notificacao_com_mesmo_preco(monkeypatch, mensagens):
    pid = product_service.add_product("Fone", "https://loja.test/a", 50.0)

    verificar(monkeypatch, pid, 45.0)
    segundo = verificar(monkeypatch, pid, 45.0)

    assert len(mensagens) == 1
    assert not segundo.notified


def test_notifica_novamente_se_preco_cair_mais(monkeypatch, mensagens):
    pid = product_service.add_product("Fone", "https://loja.test/a", 50.0)

    verificar(monkeypatch, pid, 45.0)
    verificar(monkeypatch, pid, 40.0)

    assert len(mensagens) == 2


def test_reseta_e_notifica_apos_voltar_acima_do_alvo(monkeypatch, mensagens):
    pid = product_service.add_product("Fone", "https://loja.test/a", 50.0)

    verificar(monkeypatch, pid, 45.0)   # notifica
    verificar(monkeypatch, pid, 60.0)   # sobe: zera o registro
    assert product_service.get_product(pid)["last_notified_price"] is None
    verificar(monkeypatch, pid, 45.0)   # cai de novo: notifica outra vez

    assert len(mensagens) == 2


def test_falha_no_envio_nao_marca_como_notificado(monkeypatch, mensagens):
    pid = product_service.add_product("Fone", "https://loja.test/a", 50.0)

    def envio_que_falha(texto):
        raise NotificationError("Telegram fora do ar")

    monkeypatch.setattr(price_monitor, "send_message", envio_que_falha)
    primeiro = verificar(monkeypatch, pid, 45.0)

    assert primeiro.ok and not primeiro.notified
    assert product_service.get_product(pid)["last_notified_price"] is None
    assert len(product_service.get_price_history(pid)) == 1  # histórico preservado

    # Telegram voltou: a próxima verificação consegue avisar
    monkeypatch.setattr(price_monitor, "send_message", mensagens.append)
    segundo = verificar(monkeypatch, pid, 45.0)
    assert segundo.notified