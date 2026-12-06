"""Desafio 2 - Fault Injection.

As falhas são injetadas no módulo app.repository (camada de acesso ao banco)
com o monkeypatch do pytest. Cada teste verifica:
  1. a resposta que o cliente recebe;
  2. a consistência dos dados depois da falha;
  3. que a aplicação volta a funcionar quando a falha deixa de existir.
"""
import sqlite3
from datetime import date, datetime, timedelta

from fastapi.testclient import TestClient

from app import repository
from app.main import app

AMANHA_10H = datetime.combine(date.today() + timedelta(days=1), datetime.min.time()).replace(hour=10).isoformat()

PEDIDO = {
    "cliente_nome": "Ana",
    "cliente_contato": "ana@email.com",
    "service_id": 1,  # Corte de cabelo (30 min)
    "data_hora": AMANHA_10H,
}


def test_falha_de_disco_apos_gravar_agendamento_faz_rollback(client, monkeypatch):
    """RF02 - Realizar agendamento.

    Ponto de injeção: repository.insert_appointment.
    Falha: o INSERT é executado, mas logo depois ocorre um erro de disco
           (sqlite3.OperationalError) antes do COMMIT.
    Esperado: resposta 503 sem detalhes internos, nenhum registro "meio gravado"
              e o horário continua livre para uma nova tentativa.
    """
    insert_original = repository.insert_appointment

    def insert_com_falha(conn, dados):
        insert_original(conn, dados)  # a linha chega a ser escrita na transação...
        raise sqlite3.OperationalError("disk I/O error")  # ...e o disco falha antes do COMMIT

    monkeypatch.setattr(repository, "insert_appointment", insert_com_falha)

    resp = client.post("/appointments", json=PEDIDO)

    # 1. resposta adequada ao cliente
    assert resp.status_code == 503
    assert resp.json() == {"detail": "Serviço temporariamente indisponível. Tente novamente em instantes."}
    assert "disk I/O" not in resp.text  # detalhe interno não vaza

    # 2. consistência: rollback, nada foi gravado
    assert client.get("/appointments").json() == []

    # 3. recuperação: sem a falha, o mesmo horário pode ser agendado
    monkeypatch.setattr(repository, "insert_appointment", insert_original)
    resp = client.post("/appointments", json=PEDIDO)
    assert resp.status_code == 201
    assert len(client.get("/appointments").json()) == 1


def test_banco_bloqueado_ao_cancelar_mantem_agendamento_ativo(client, monkeypatch):
    """RF04 - Cancelar agendamento.

    Ponto de injeção: repository.update_status.
    Falha: banco bloqueado por outro processo (sqlite3.OperationalError "database is locked").
    Esperado: resposta 503, o agendamento continua ATIVO e o horário continua ocupado
              (não pode existir um estado "meio cancelado" que libere o horário).
    """
    agendamento = client.post("/appointments", json=PEDIDO).json()
    update_original = repository.update_status

    def update_bloqueado(conn, appointment_id, status):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(repository, "update_status", update_bloqueado)

    resp = client.patch(f"/appointments/{agendamento['id']}/cancel")

    # 1. resposta adequada ao cliente
    assert resp.status_code == 503

    # 2. consistência: status inalterado e horário ainda protegido pela RN04
    assert client.get(f"/appointments/{agendamento['id']}").json()["status"] == "ATIVO"
    conflito = client.post("/appointments", json={**PEDIDO, "cliente_nome": "Bruno"})
    assert conflito.status_code == 409

    # 3. recuperação: sem a falha, o cancelamento funciona normalmente
    monkeypatch.setattr(repository, "update_status", update_original)
    resp = client.patch(f"/appointments/{agendamento['id']}/cancel")
    assert resp.status_code == 200
    assert resp.json()["status"] == "CANCELADO"


def test_erro_inesperado_fora_do_banco_retorna_500_generico(tmp_path, monkeypatch):
    """RF01 - Consultar serviços (cenário exploratório).

    Ponto de injeção: repository.list_services.
    Falha: erro de programação qualquer (RuntimeError), que não é erro de banco.
    Observado: o tratamento de erros da API só cobre sqlite3.Error, então o cliente
               recebe um 500 em texto puro ("Internal Server Error"), não um JSON
               padronizado. A API não cai: a requisição seguinte funciona.
    Melhoria sugerida: handler genérico para Exception devolvendo JSON padronizado.
    """
    monkeypatch.setenv("AGENDA_DB", str(tmp_path / "teste.db"))
    with TestClient(app, raise_server_exceptions=False) as client:
        list_original = repository.list_services

        def falha_inesperada(conn):
            raise RuntimeError("bug inesperado")

        monkeypatch.setattr(repository, "list_services", falha_inesperada)
        resp = client.get("/services")
        assert resp.status_code == 500
        assert resp.text == "Internal Server Error"  # resposta não padronizada (ponto de melhoria)
        assert "bug inesperado" not in resp.text  # ao menos não vaza o detalhe interno

        monkeypatch.setattr(repository, "list_services", list_original)
        assert client.get("/services").status_code == 200
