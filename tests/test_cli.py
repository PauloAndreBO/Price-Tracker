"""Testes da linha de comando (sem banco e sem rede)."""

import pytest

from src import main
from src.scraper.registry import UnsupportedStoreError


def _parse(*argv):
    return main.build_parser().parse_args(list(argv))


def test_cadastrar_aceita_virgula_decimal():
    args = _parse("cadastrar", "Livro A", "https://books.toscrape.com/x", "50,5")

    assert args.name == "Livro A"
    assert args.target == 50.5
    assert args.func is main.cmd_add


def test_preco_zero_e_rejeitado():
    with pytest.raises(SystemExit):
        _parse("alvo", "1", "0")


def test_comando_e_obrigatorio():
    with pytest.raises(SystemExit):
        _parse()


def test_pausar_e_ativar_usam_a_mesma_funcao():
    assert _parse("pausar", "3").active is False
    assert _parse("ativar", "3").active is True
    assert _parse("pausar", "3").func is main.cmd_set_active


def test_cadastrar_recusa_loja_nao_suportada(monkeypatch, capsys):
    def loja_invalida(url):
        raise UnsupportedStoreError("Loja não suportada: exemplo.com")

    def nao_deveria_gravar(*args, **kwargs):
        raise AssertionError("não deveria gravar no banco")

    monkeypatch.setattr(main, "get_scraper", loja_invalida)
    monkeypatch.setattr(main.product_service, "add_product", nao_deveria_gravar)

    codigo = main.cmd_add(_parse("cadastrar", "X", "https://exemplo.com/p", "10"))

    assert codigo == 1
    assert "Loja não suportada" in capsys.readouterr().out


def test_historico_de_produto_inexistente(monkeypatch, capsys):
    monkeypatch.setattr(main.product_service, "get_product", lambda _id: None)

    codigo = main.cmd_history(_parse("historico", "99"))

    assert codigo == 1
    assert "não existe produto" in capsys.readouterr().out

def test_cadastrar_recusa_link_de_catalogo_do_mercado_livre(monkeypatch, capsys):
    def nao_deveria_gravar(*args, **kwargs):
        raise AssertionError("não deveria gravar no banco")

    monkeypatch.setattr(main.product_service, "add_product", nao_deveria_gravar)
    url = "https://www.mercadolivre.com.br/controle-xbox/p/MLB16268158"

    codigo = main.cmd_add(_parse("cadastrar", "Controle", url, "300"))

    assert codigo == 1
    assert "catálogo" in capsys.readouterr().out


def test_cadastrar_aceita_anuncio_do_mercado_livre(monkeypatch, capsys):
    monkeypatch.setattr(main.product_service, "add_product", lambda name, url, target: 7)
    url = "https://produto.mercadolivre.com.br/MLB-1828680414-controle-_JM"

    codigo = main.cmd_add(_parse("cadastrar", "Controle", url, "300"))

    assert codigo == 0
    assert "id 7" in capsys.readouterr().out