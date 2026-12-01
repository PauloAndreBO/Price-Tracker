"""Definição da estrutura (schema) do banco de dados."""

from src.database.connection import get_db

CREATE_PRODUCTS_TABLE = """
CREATE TABLE IF NOT EXISTS products (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    name                TEXT    NOT NULL,
    url                 TEXT    NOT NULL UNIQUE,
    target_price        REAL    NOT NULL CHECK (target_price > 0),
    active              INTEGER NOT NULL DEFAULT 1,
    last_notified_price REAL,
    created_at          TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

CREATE_PRICE_HISTORY_TABLE = """
CREATE TABLE IF NOT EXISTS price_history (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    price      REAL    NOT NULL,
    checked_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE
);
"""

CREATE_HISTORY_INDEX = """
CREATE INDEX IF NOT EXISTS idx_price_history_product
ON price_history (product_id, checked_at);
"""


def init_db() -> None:
    """Cria as tabelas caso ainda não existam."""
    with get_db() as conn:
        conn.execute(CREATE_PRODUCTS_TABLE)
        conn.execute(CREATE_PRICE_HISTORY_TABLE)
        conn.execute(CREATE_HISTORY_INDEX)