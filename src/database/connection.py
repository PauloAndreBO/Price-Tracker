"""Gerenciamento de conexões com o banco SQLite."""

import sqlite3
from contextlib import contextmanager

from src.config.settings import DATABASE_PATH


def get_connection() -> sqlite3.Connection:
    """Abre uma conexão com o banco, criando a pasta data/ se necessário."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # permite acessar colunas pelo nome
    conn.execute("PRAGMA foreign_keys = ON")  # ativa a checagem de chaves estrangeiras
    return conn


@contextmanager
def get_db():
    """Fornece uma conexão que confirma (commit) no sucesso,
    desfaz (rollback) em caso de erro e sempre fecha ao final.

    Uso:
        with get_db() as conn:
            conn.execute(...)
    """
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()