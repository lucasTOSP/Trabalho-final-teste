"""Recria o banco com uma quantidade fixa de agendamentos.

Rodar antes de cada experimento para que A e B usem exatamente os mesmos dados:
    python perf/seed.py            (500 agendamentos, padrão)
    python perf/seed.py 1000
"""
import os
import sys
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import db, repository  # noqa: E402


def main(total: int) -> None:
    caminho = db.db_path()
    if os.path.exists(caminho):
        os.remove(caminho)
    db.init_db()

    inicio = datetime.combine(date.today() + timedelta(days=1), datetime.min.time()).replace(hour=8)
    with db.transacao() as conn:
        for i in range(total):
            # agendamentos de 30 min em sequência, sem conflito entre si
            ini = inicio + timedelta(minutes=30 * i)
            repository.insert_appointment(conn, {
                "cliente_nome": f"Cliente {i + 1}",
                "cliente_contato": f"cliente{i + 1}@email.com",
                "service_id": 1,
                "inicio": ini.strftime("%Y-%m-%dT%H:%M:%S"),
                "fim": (ini + timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%S"),
                "status": repository.STATUS_ATIVO,
            })
    print(f"Banco '{caminho}' recriado com {total} agendamentos.")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 500)
