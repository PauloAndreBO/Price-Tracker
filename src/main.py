"""Script temporário para testar a Etapa 2 (banco de dados)."""

from src.database.models import init_db
from src.services import product_service


def main() -> None:
    init_db()
    print("Banco inicializado.")

    # 1. Cadastrar
    try:
        product_id = product_service.add_product(
            "Produto de Teste", "https://exemplo.com/produto-1", 99.90
        )
        print(f"Produto cadastrado com id {product_id}")
    except ValueError as erro:
        print(f"Não foi possível cadastrar: {erro}")

    # 2. Registrar alguns preços no histórico
    product_service.add_price_record(1, 120.00)
    product_service.add_price_record(1, 110.50)
    product_service.add_price_record(1, 99.00)

    # 3. Listar
    print("\nProdutos cadastrados:")
    for p in product_service.list_products():
        print(f"  [{p['id']}] {p['name']} | alvo: R$ {p['target_price']:.2f}")

    # 4. Atualizar preço-alvo
    product_service.update_target_price(1, 95.00)
    print("\nNovo preço-alvo:", product_service.get_product(1)["target_price"])

    # 5. Histórico
    print("\nHistórico:")
    for registro in product_service.get_price_history(1):
        print(f"  R$ {registro['price']:.2f} em {registro['checked_at']}")

    # 6. Testar a proteção contra duplicados
    try:
        product_service.add_product(
            "Outro nome", "https://exemplo.com/produto-1", 50
        )
    except ValueError as erro:
        print(f"\nErro esperado: {erro}")


if __name__ == "__main__":
    main()