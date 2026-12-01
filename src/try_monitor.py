"""Script temporário para testar a Etapa 4 (monitoramento)."""

import logging

from src.database.models import init_db
from src.services import price_monitor, product_service

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")

PRODUTOS = [
    ("Livro A (alvo alto)", "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html", 60.0),
    ("Livro B (alvo baixo)", "https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html", 40.0),
    ("Página quebrada", "https://books.toscrape.com/catalogue/nao-existe_1/index.html", 50.0),
]


def main() -> None:
    init_db()

    for nome, url, alvo in PRODUTOS:
        try:
            product_service.add_product(nome, url, alvo)
        except ValueError:
            pass  # já cadastrado em uma execução anterior

    print("\n=== Verificando produtos ativos ===")
    for r in price_monitor.check_all_products():
        if not r.ok:
            print(f"[{r.product_id}] {r.product_name}: ERRO -> {r.error}")
        elif r.target_reached:
            aviso = "NOTIFICADO no Telegram" if r.notified else "já notificado antes"
            print(f"[{r.product_id}] {r.product_name}: {r.current_price:.2f} (alvo {r.target_price:.2f}) -> ALVO ATINGIDO, {aviso}")
        else:
            print(f"[{r.product_id}] {r.product_name}: {r.current_price:.2f} (alvo {r.target_price:.2f}) -> acima do alvo")

    print("\n=== Últimos registros do histórico ===")
    for p in product_service.list_products():
        historico = product_service.get_price_history(p["id"], limit=3)
        print(f"[{p['id']}] {p['name']}: {len(historico)} registro(s) recentes")
        for h in historico:
            print(f"      {h['price']:.2f} em {h['checked_at']}")


if __name__ == "__main__":
    main()