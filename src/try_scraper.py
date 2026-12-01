"""Script temporário para testar a Etapa 3 (scrapers)."""

import logging

from src.scraper.base_scraper import ScraperError
from src.scraper.practice_scraper import PracticeScraper

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")

URLS = {
    "Livro válido": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
    "Página inexistente (404)": "https://books.toscrape.com/catalogue/nao-existe_1/index.html",
    "Página sem preço": "https://example.com",
    "Domínio inválido": "https://dominio-que-nao-existe-123456.com",
}


def main() -> None:
    scraper = PracticeScraper()
    for descricao, url in URLS.items():
        print(f"\n--- {descricao} ---")
        try:
            preco = scraper.get_price(url)
            print(f"Resultado: {preco:.2f}")
        except ScraperError as erro:
            print(f"Erro tratado ({type(erro).__name__}): {erro}")


if __name__ == "__main__":
    main()