"""Acesso ao SQLite: conexão, transação, criação das tabelas e carga inicial de serviços.

O banco é apenas um arquivo (padrão: agendafacil.db na pasta onde a API roda).
O caminho pode ser trocado pela variável de ambiente AGENDA_DB (os testes usam isso
para trabalhar com um banco temporário e isolado).
"""
import os
import sqlite3
from contextlib import contextmanager

SERVICOS_INICIAIS = [
    ("Corte de cabelo", "Corte masculino ou feminino", 50.0, 30),
    ("Barba", "Aparar e modelar a barba", 30.0, 20),
    ("Manicure", "Cuidados com as unhas das mãos", 40.0, 45),
    ("Coloração", "Pintura completa dos cabelos", 120.0, 90),
]


def db_path() -> str:
    return os.environ.get("AGENDA_DB", "agendafacil.db")


def connect() -> sqlite3.Connection:
    # isolation_level=None: as transações são controladas manualmente (BEGIN/COMMIT/ROLLBACK)
    conn = sqlite3.connect(db_path(), timeout=5, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def leitura():
    """Conexão para consultas simples."""
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def transacao():
    """Transação atômica: ou tudo é gravado (COMMIT) ou nada é gravado (ROLLBACK).

    BEGIN IMMEDIATE reserva a escrita já no início, então a verificação de conflito
    e a gravação do agendamento não podem ser intercaladas por outra requisição.
    """
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def init_db() -> None:
    with transacao() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS services (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                descricao TEXT NOT NULL,
                preco REAL NOT NULL,
                duracao_min INTEGER NOT NULL
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_nome TEXT NOT NULL,
                cliente_contato TEXT NOT NULL,
                service_id INTEGER NOT NULL REFERENCES services(id),
                inicio TEXT NOT NULL,
                fim TEXT NOT NULL,
                status TEXT NOT NULL
            )"""
        )
        total = conn.execute("SELECT COUNT(*) FROM services").fetchone()[0]
        if total == 0:
            conn.executemany(
                "INSERT INTO services (nome, descricao, preco, duracao_min) VALUES (?, ?, ?, ?)",
                SERVICOS_INICIAIS,
            )
