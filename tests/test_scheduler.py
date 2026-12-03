"""Testes do agendador (sem rede, sem banco, sem esperar tempo real)."""

import pytest

from src import scheduler
from src.services.price_monitor import CheckResult


def _result(**campos) -> CheckResult:
    base = {"product_id": 1, "product_name": "Livro", "target_price": 50.0}
    base.update(campos)
    return CheckResult(**base)


def test_summarize_cycle_counts_everything():
    results = [
        _result(current_price=40.0, target_reached=True, notified=True),
        _result(current_price=40.0, target_reached=True, notified=False),
        _result(current_price=60.0),
        _result(error="Página indisponível"),
    ]

    summary = scheduler.summarize_cycle(results)

    assert summary.checked == 4
    assert summary.targets_reached == 2
    assert summary.notified == 1
    assert summary.errors == 1


def test_summarize_cycle_with_no_products():
    summary = scheduler.summarize_cycle([])

    assert summary == scheduler.CycleSummary(0, 0, 0, 0)


def test_run_cycle_returns_summary(monkeypatch):
    monkeypatch.setattr(
        scheduler, "check_all_products", lambda: [_result(current_price=10.0)]
    )

    summary = scheduler.run_cycle()

    assert summary is not None
    assert summary.checked == 1


def test_run_cycle_survives_unexpected_error(monkeypatch):
    def quebra():
        raise RuntimeError("banco travou")

    monkeypatch.setattr(scheduler, "check_all_products", quebra)

    assert scheduler.run_cycle() is None  # não propagou a exceção


def test_start_rejects_invalid_interval():
    with pytest.raises(ValueError):
        scheduler.start(0)


def test_summarize_cycle_conta_falhas_de_notificacao():
    results = [
        _result(current_price=40.0, target_reached=True, notify_error="Telegram fora do ar"),
        _result(current_price=60.0),
    ]

    summary = scheduler.summarize_cycle(results)

    assert summary.notify_failures == 1
    assert summary.errors == 0  # o preço foi consultado: não é erro de consulta