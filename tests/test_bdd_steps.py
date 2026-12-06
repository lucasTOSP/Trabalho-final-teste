"""Implementação dos passos dos cenários em tests/features/agendamento.feature."""
from datetime import date, datetime, timedelta

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

scenarios("agendamento.feature")

DIAS = {"ontem": -1, "hoje": 0, "amanhã": 1}


def quando(dia: str, hora: str) -> str:
    h, m = map(int, hora.split(":"))
    d = date.today() + timedelta(days=DIAS[dia])
    return datetime(d.year, d.month, d.day, h, m).isoformat()


def agendar(client, ctx, nome: str, dia: str, hora: str):
    return client.post(
        "/appointments",
        json={
            "cliente_nome": nome,
            "cliente_contato": f"{nome.lower()}@email.com",
            "service_id": ctx["service_id"],
            "data_hora": quando(dia, hora),
        },
    )


@pytest.fixture
def ctx():
    """Guarda informações compartilhadas entre os passos de um cenário."""
    return {}


# ---------- Dado ----------

@given(parsers.parse('que existe o serviço "{nome}" com duração de {duracao:d} minutos'))
def servico_existe(client, ctx, nome, duracao):
    servicos = client.get("/services").json()
    servico = next(s for s in servicos if s["nome"] == nome)
    assert servico["duracao_min"] == duracao
    ctx["service_id"] = servico["id"]


@given(parsers.parse("que o horário de {dia} às {hora} está livre"))
def horario_livre(client, dia, hora):
    inicio = quando(dia, hora)
    ativos = client.get("/appointments", params={"status": "ATIVO"}).json()
    assert all(not (a["inicio"] <= inicio < a["fim"]) for a in ativos)


@given(parsers.parse("que existe um agendamento ativo para {dia} às {hora}"))
def agendamento_ativo(client, ctx, dia, hora):
    resp = agendar(client, ctx, "Cliente Existente", dia, hora)
    assert resp.status_code == 201
    ctx["agendamento"] = resp.json()


# ---------- Quando ----------

@when(parsers.parse('o cliente "{nome}" solicita o agendamento para {dia} às {hora}'))
def solicita_agendamento(client, ctx, nome, dia, hora):
    ctx["resposta"] = agendar(client, ctx, nome, dia, hora)


@when("o cliente cancela esse agendamento")
def cancela_agendamento(client, ctx):
    ctx["resposta"] = client.patch(f"/appointments/{ctx['agendamento']['id']}/cancel")


# ---------- Então ----------

@then(parsers.parse('o sistema confirma o agendamento com status "{status}"'))
def confirma_agendamento(client, ctx, status):
    resp = ctx["resposta"]
    assert resp.status_code == 201
    corpo = resp.json()
    assert corpo["status"] == status
    # o agendamento ficou realmente gravado
    assert client.get(f"/appointments/{corpo['id']}").json()["status"] == status


@then(parsers.parse("o sistema rejeita a solicitação com o código {codigo:d}"))
def rejeita(ctx, codigo):
    assert ctx["resposta"].status_code == codigo


@then("informa que o horário não está disponível")
def informa_indisponivel(ctx):
    assert "indisponível" in ctx["resposta"].json()["detail"]


@then("informa que não é possível agendar em data passada")
def informa_data_passada(ctx):
    assert "passado" in ctx["resposta"].json()["detail"]


@then(parsers.parse('o status do agendamento passa a ser "{status}"'))
def status_atualizado(client, ctx, status):
    assert ctx["resposta"].status_code == 200
    gravado = client.get(f"/appointments/{ctx['agendamento']['id']}").json()
    assert gravado["status"] == status


@then(parsers.parse('o cliente "{nome}" consegue agendar para {dia} às {hora}'))
def consegue_agendar(client, ctx, nome, dia, hora):
    resp = agendar(client, ctx, nome, dia, hora)
    assert resp.status_code == 201
