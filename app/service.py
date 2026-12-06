"""Regras de negócio do AgendaFácil (RN01 a RN07)."""
from datetime import datetime, timedelta

from app import db
from app import repository as repo

FORMATO = "%Y-%m-%dT%H:%M:%S"  # formato fixo: permite comparar datas como texto no SQLite


class ErroNegocio(Exception):
    status_code = 400

    def __init__(self, mensagem: str):
        super().__init__(mensagem)
        self.mensagem = mensagem


class DadosInvalidos(ErroNegocio):
    status_code = 422


class NaoEncontrado(ErroNegocio):
    status_code = 404


class Conflito(ErroNegocio):
    status_code = 409


def _normalizar(data_hora: datetime) -> datetime:
    # Datas com fuso são convertidas para o horário local; segundos/micro são descartados
    if data_hora.tzinfo is not None:
        data_hora = data_hora.astimezone().replace(tzinfo=None)
    return data_hora.replace(second=0, microsecond=0)


def listar_servicos() -> list[dict]:
    with db.leitura() as conn:
        return repo.list_services(conn)


def listar_agendamentos(status: str | None = None) -> list[dict]:
    with db.leitura() as conn:
        return repo.list_appointments(conn, status)


def buscar_agendamento(appointment_id: int) -> dict:
    with db.leitura() as conn:
        ag = repo.get_appointment(conn, appointment_id)
    if not ag:
        raise NaoEncontrado("Agendamento não encontrado.")
    return ag


def criar_agendamento(cliente_nome: str, cliente_contato: str, service_id: int, data_hora: datetime) -> dict:
    # RN01: nome e contato obrigatórios
    if not cliente_nome or not cliente_nome.strip():
        raise DadosInvalidos("O nome do cliente é obrigatório.")
    if not cliente_contato or not cliente_contato.strip():
        raise DadosInvalidos("O contato do cliente é obrigatório.")

    # RN03: sem datas passadas
    inicio = _normalizar(data_hora)
    if inicio <= datetime.now():
        raise DadosInvalidos("Não é possível agendar em data/horário passado.")

    # RN07: só confirma (COMMIT) depois de todas as validações, dentro de uma única transação
    with db.transacao() as conn:
        # RN02: só serviços cadastrados
        servico = repo.get_service(conn, service_id)
        if not servico:
            raise NaoEncontrado("Serviço não encontrado.")

        fim = inicio + timedelta(minutes=servico["duracao_min"])
        inicio_txt, fim_txt = inicio.strftime(FORMATO), fim.strftime(FORMATO)

        # RN04 / RF05: sem sobreposição com agendamentos ativos, considerando a duração
        if repo.find_conflict(conn, inicio_txt, fim_txt):
            raise Conflito("Horário indisponível: já existe um agendamento ativo nesse período.")

        dados = {
            "cliente_nome": cliente_nome.strip(),
            "cliente_contato": cliente_contato.strip(),
            "service_id": service_id,
            "inicio": inicio_txt,
            "fim": fim_txt,
            "status": repo.STATUS_ATIVO,
        }
        dados["id"] = repo.insert_appointment(conn, dados)
    return dados


def cancelar_agendamento(appointment_id: int) -> dict:
    with db.transacao() as conn:
        ag = repo.get_appointment(conn, appointment_id)
        # RN05: só agendamentos existentes e não cancelados
        if not ag:
            raise NaoEncontrado("Agendamento não encontrado.")
        if ag["status"] == repo.STATUS_CANCELADO:
            raise Conflito("Agendamento já está cancelado.")
        # RN06: como o conflito só considera status ATIVO, cancelar libera o horário
        repo.update_status(conn, appointment_id, repo.STATUS_CANCELADO)
        ag["status"] = repo.STATUS_CANCELADO
    return ag
