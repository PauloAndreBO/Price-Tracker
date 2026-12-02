"""Testes do product_service (banco SQLite temporário, sem rede)."""

import pytest

from src.config import settings
from src.database import connection
from src.database.connection import get_db
from src.database.models import init_db
from src.services import product_service

URL = "https://books.toscrape.com/catalogue/livro_1/index.html"


@pytest.fixture(autouse=True)
def banco_temporario(tmp_path, monkeypatch):
    """Aponta o programa para um banco novo e vazio em cada teste."""
    caminho = tmp_path / "teste.db"
    monkeypatch.setattr(settings, "DATABASE_PATH", caminho)
    monkeypatch.setattr(connection, "DATABASE_PATH", caminho, raising=False)
    init_db()
    # Trava: se isto falhar, o teste está apontando para o banco real
    assert product_service.list_products() == []


def test_add_product_devolve_id_e_limpa_espacos():
    product_id = product_service.add_product("  Livro A  ", f" {URL} ", 50)

    produto = product_service.get_product(product_id)
    assert produto["name"] == "Livro A"
    assert produto["url"] == URL
    assert produto["target_price"] == 50
    assert produto["active"] == 1
    assert produto["last_notified_price"] is None


@pytest.mark.parametrize(
    "nome, url, alvo",
    [
        ("", URL, 10),                 # nome vazio
        ("   ", URL, 10),              # nome só com espaços
        ("Livro", "ftp://x.com/p", 10),  # URL sem http(s)
        ("Livro", URL, 0),             # alvo zero
        ("Livro", URL, -5),            # alvo negativo
    ],
)
def test_add_product_rejeita_dados_invalidos(nome, url, alvo):
    with pytest.raises(ValueError):
        product_service.add_product(nome, url, alvo)

    assert product_service.list_products() == []  # nada foi gravado


def test_add_product_rejeita_url_duplicada():
    product_service.add_product("Livro A", URL, 50)

    with pytest.raises(ValueError, match="Já existe"):
        product_service.add_product("Outro nome", URL, 30)


def test_list_products_filtra_ativos():
    id_a = product_service.add_product("A", URL + "?a", 10)
    id_b = product_service.add_product("B", URL + "?b", 10)
    product_service.set_product_active(id_b, False)

    todos = product_service.list_products()
    ativos = product_service.list_products(only_active=True)

    assert [p["id"] for p in todos] == [id_a, id_b]
    assert [p["id"] for p in ativos] == [id_a]


def test_get_product_inexistente_devolve_none():
    assert product_service.get_product(999) is None


def test_update_target_price():
    product_id = product_service.add_product("A", URL, 50)

    assert product_service.update_target_price(product_id, 40.5) is True
    assert product_service.get_product(product_id)["target_price"] == 40.5


def test_update_target_price_produto_inexistente_devolve_false():
    assert product_service.update_target_price(999, 10) is False


def test_update_target_price_rejeita_valor_invalido():
    product_id = product_service.add_product("A", URL, 50)

    with pytest.raises(ValueError):
        product_service.update_target_price(product_id, 0)

    assert product_service.get_product(product_id)["target_price"] == 50


def test_set_product_active_pausa_e_reativa():
    product_id = product_service.add_product("A", URL, 50)

    assert product_service.set_product_active(product_id, False) is True
    assert product_service.get_product(product_id)["active"] == 0

    product_service.set_product_active(product_id, True)
    assert product_service.get_product(product_id)["active"] == 1
    assert product_service.set_product_active(999, True) is False


def test_historico_vem_do_mais_recente_para_o_mais_antigo():
    product_id = product_service.add_product("A", URL, 50)
    for preco in (10, 20, 30):
        product_service.add_price_record(product_id, preco)

    precos = [r["price"] for r in product_service.get_price_history(product_id)]

    assert precos == [30, 20, 10]


def test_historico_respeita_o_limite():
    product_id = product_service.add_product("A", URL, 50)
    for preco in (10, 20, 30):
        product_service.add_price_record(product_id, preco)

    historico = product_service.get_price_history(product_id, limit=2)

    assert [r["price"] for r in historico] == [30, 20]


def test_set_last_notified_price_grava_e_zera():
    product_id = product_service.add_product("A", URL, 50)

    product_service.set_last_notified_price(product_id, 45.0)
    assert product_service.get_product(product_id)["last_notified_price"] == 45.0

    product_service.set_last_notified_price(product_id, None)
    assert product_service.get_product(product_id)["last_notified_price"] is None


def test_apagar_produto_apaga_o_historico_em_cascata():
    product_id = product_service.add_product("A", URL, 50)
    product_service.add_price_record(product_id, 10)

    with get_db() as conn:
        conn.execute("DELETE FROM products WHERE id = ?", (product_id,))

    assert product_service.get_price_history(product_id) == []