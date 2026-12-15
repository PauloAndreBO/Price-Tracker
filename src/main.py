"""Ponto de entrada do Price Tracker (linha de comando)."""

import argparse
import sys

from src.scraper.base_scraper import ScraperError
from src.scraper.registry import get_scraper
from src import scheduler
from src.config.logging_config import setup_logging
from src.database.models import init_db
from src.scraper.registry import UnsupportedStoreError, get_scraper
from src.services import product_service


def _positive_price(text: str) -> float:
    """Converte o texto em preço positivo. Aceita 99.90 ou 99,90."""
    try:
        value = float(text.replace(",", "."))
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' não é um número válido.")
    if value <= 0:
        raise argparse.ArgumentTypeError("O preço deve ser maior que zero.")
    return value


def _find_product(product_id: int):
    """Busca um produto; se não existir, avisa o usuário e devolve None."""
    product = product_service.get_product(product_id)
    if product is None:
        print(f"Erro: não existe produto com id {product_id}.")
    return product


def cmd_add(args: argparse.Namespace) -> int:
   
    # Recusa lojas sem scraper antes de gravar (evita produtos que nunca serão verificados)
        # Recusa lojas sem scraper e links que a loja não consegue consultar,
    # antes de gravar (evita produtos que nunca serão verificados)
    
    try:
        scraper = get_scraper(args.url)
        scraper.validate_url(args.url)
    except ScraperError as erro:
        print(f"Erro: {erro}")
        return 1
    try:
        product_id = product_service.add_product(args.name, args.url, args.target)
    except ValueError as erro:
        print(f"Erro: {erro}")
        return 1
    print(f"Produto cadastrado com id {product_id}.")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    products = product_service.list_products(only_active=not args.all)
    if not products:
        print("Nenhum produto encontrado.")
        return 0
    for p in products:
        status = "ativo" if p["active"] else "pausado"
        print(f"[{p['id']}] {p['name']} | alvo: {p['target_price']:.2f} | {status}")
    return 0


def cmd_history(args: argparse.Namespace) -> int:
    product = _find_product(args.id)
    if product is None:
        return 1
    records = product_service.get_price_history(args.id)
    print(f"Histórico de '{product['name']}':")
    if not records:
        print("  (sem registros ainda)")
    for r in records:
        print(f"  {r['price']:.2f} em {r['checked_at']} (UTC)")
    return 0


def cmd_set_active(args: argparse.Namespace) -> int:
    product = _find_product(args.id)
    if product is None:
        return 1
    product_service.set_product_active(args.id, args.active)
    estado = "ativado" if args.active else "pausado"
    print(f"Produto '{product['name']}' {estado}.")
    return 0


def cmd_target(args: argparse.Namespace) -> int:
    product = _find_product(args.id)
    if product is None:
        return 1
    product_service.update_target_price(args.id, args.target)
    print(f"Novo alvo de '{product['name']}': {args.target:.2f}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    """Executa um único ciclo de verificação e termina."""
    summary = scheduler.run_cycle()
    return 0 if summary is not None else 1


def cmd_monitor(args: argparse.Namespace) -> int:
    try:
        scheduler.start(args.interval)
    except ValueError as erro:
        print(f"Erro: {erro}")
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m src.main",
        description="Price Tracker: monitora preços e avisa pelo Telegram.",
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="comando")

    p = sub.add_parser("cadastrar", help="cadastra um produto")
    p.add_argument("name", metavar="nome", help='nome do produto (use aspas se tiver espaços)')
    p.add_argument("url", help="endereço da página do produto")
    p.add_argument("target", metavar="alvo", type=_positive_price, help="preço-alvo (ex.: 99.90)")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("listar", help="lista os produtos")
    p.add_argument("--all", action="store_true", help="inclui os produtos pausados")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("historico", help="mostra o histórico de preços de um produto")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_history)

    p = sub.add_parser("pausar", help="pausa o monitoramento de um produto")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_set_active, active=False)

    p = sub.add_parser("ativar", help="reativa um produto pausado")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_set_active, active=True)

    p = sub.add_parser("alvo", help="altera o preço-alvo de um produto")
    p.add_argument("id", type=int)
    p.add_argument("target", metavar="novo_alvo", type=_positive_price)
    p.set_defaults(func=cmd_target)

    p = sub.add_parser("verificar", help="faz uma verificação agora e termina")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("monitorar", help="verifica em intervalos regulares (Ctrl+C encerra)")
    p.add_argument(
        "--interval", type=int, default=None, metavar="minutos",
        help="intervalo em minutos (padrão: CHECK_INTERVAL_MINUTES do .env)",
    )
    p.set_defaults(func=cmd_monitor)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)  # antes do banco: --help não depende dele
    setup_logging()
    init_db()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())