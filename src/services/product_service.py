"""Operações de negócio sobre produtos e histórico de preços."""

import sqlite3

from src.database.connection import get_db


def add_product(name: str, url: str, target_price: float) -> int:
    """Cadastra um produto e devolve o id criado.

    Levanta ValueError se os dados forem inválidos ou a URL já existir.
    """
    name = name.strip()
    url = url.strip()

    if not name:
        raise ValueError("O nome do produto não pode ser vazio.")
    if not url.startswith(("http://", "https://")):
        raise ValueError("A URL deve começar com http:// ou https://")
    if target_price <= 0:
        raise ValueError("O preço-alvo deve ser maior que zero.")

    try:
        with get_db() as conn:
            cursor = conn.execute(
                "INSERT INTO products (name, url, target_price) VALUES (?, ?, ?)",
                (name, url, target_price),
            )
            return cursor.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError("Já existe um produto cadastrado com essa URL.")


def list_products(only_active: bool = False) -> list[dict]:
    """Lista os produtos cadastrados."""
    query = "SELECT * FROM products"
    if only_active:
        query += " WHERE active = 1"
    query += " ORDER BY id"

    with get_db() as conn:
        rows = conn.execute(query).fetchall()
    return [dict(row) for row in rows]


def get_product(product_id: int) -> dict | None:
    """Busca um produto pelo id. Devolve None se não existir."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ).fetchone()
    return dict(row) if row else None


def update_target_price(product_id: int, new_target_price: float) -> bool:
    """Altera o preço-alvo. Devolve True se o produto existia."""
    if new_target_price <= 0:
        raise ValueError("O preço-alvo deve ser maior que zero.")

    with get_db() as conn:
        cursor = conn.execute(
            "UPDATE products SET target_price = ? WHERE id = ?",
            (new_target_price, product_id),
        )
        return cursor.rowcount > 0


def set_product_active(product_id: int, active: bool) -> bool:
    """Ativa ou pausa o monitoramento de um produto."""
    with get_db() as conn:
        cursor = conn.execute(
            "UPDATE products SET active = ? WHERE id = ?",
            (1 if active else 0, product_id),
        )
        return cursor.rowcount > 0


def add_price_record(product_id: int, price: float) -> None:
    """Registra um preço encontrado no histórico."""
    with get_db() as conn:
        conn.execute(
            "INSERT INTO price_history (product_id, price) VALUES (?, ?)",
            (product_id, price),
        )


def get_price_history(product_id: int, limit: int = 50) -> list[dict]:
    """Devolve o histórico de preços, do mais recente para o mais antigo."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT price, checked_at FROM price_history "
            "WHERE product_id = ? ORDER BY checked_at DESC, id DESC LIMIT ?",
            (product_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]

def set_last_notified_price(product_id: int, price: float | None) -> None:
    """Guarda o último preço notificado. Use None para zerar o registro."""
    with get_db() as conn:
        conn.execute(
            "UPDATE products SET last_notified_price = ? WHERE id = ?",
            (price, product_id),
        )