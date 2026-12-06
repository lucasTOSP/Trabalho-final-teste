"""Funções SQL puras. Não contêm regra de negócio.

Este módulo é o ponto escolhido para a injeção de falhas (Desafio 2): os testes
substituem funções daqui para simular erros do banco de dados.
"""
import sqlite3

STATUS_ATIVO = "ATIVO"
STATUS_CANCELADO = "CANCELADO"


def list_services(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT * FROM services ORDER BY id").fetchall()
    return [dict(r) for r in rows]


def get_service(conn: sqlite3.Connection, service_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM services WHERE id = ?", (service_id,)).fetchone()
    return dict(row) if row else None


def list_appointments(conn: sqlite3.Connection, status: str | None = None) -> list[dict]:
    if status:
        rows = conn.execute(
            "SELECT * FROM appointments WHERE status = ? ORDER BY inicio", (status,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM appointments ORDER BY inicio").fetchall()
    return [dict(r) for r in rows]


def get_appointment(conn: sqlite3.Connection, appointment_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM appointments WHERE id = ?", (appointment_id,)).fetchone()
    return dict(row) if row else None


def find_conflict(conn: sqlite3.Connection, inicio: str, fim: str) -> dict | None:
    """Retorna um agendamento ATIVO cujo intervalo se sobrepõe a [inicio, fim)."""
    row = conn.execute(
        "SELECT * FROM appointments WHERE status = ? AND inicio < ? AND ? < fim LIMIT 1",
        (STATUS_ATIVO, fim, inicio),
    ).fetchone()
    return dict(row) if row else None


def insert_appointment(conn: sqlite3.Connection, dados: dict) -> int:
    cur = conn.execute(
        """INSERT INTO appointments (cliente_nome, cliente_contato, service_id, inicio, fim, status)
           VALUES (:cliente_nome, :cliente_contato, :service_id, :inicio, :fim, :status)""",
        dados,
    )
    return cur.lastrowid


def update_status(conn: sqlite3.Connection, appointment_id: int, status: str) -> None:
    conn.execute("UPDATE appointments SET status = ? WHERE id = ?", (status, appointment_id))
