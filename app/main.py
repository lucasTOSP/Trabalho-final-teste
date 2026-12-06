"""API REST do AgendaFácil. Swagger disponível em /docs."""
import logging
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app import db, service

log = logging.getLogger("agendafacil")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="AgendaFácil", version="1.0", lifespan=lifespan)


class AgendamentoEntrada(BaseModel):
    cliente_nome: str
    cliente_contato: str
    service_id: int
    data_hora: datetime


@app.exception_handler(service.ErroNegocio)
async def erro_negocio(_req: Request, exc: service.ErroNegocio):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.mensagem})


@app.exception_handler(sqlite3.Error)
async def erro_banco(_req: Request, exc: sqlite3.Error):
    # Falha de infraestrutura: registra o detalhe no log, mas não expõe ao cliente
    log.error("Falha no banco de dados: %r", exc)
    return JSONResponse(
        status_code=503,
        content={"detail": "Serviço temporariamente indisponível. Tente novamente em instantes."},
    )


@app.get("/services")
def listar_servicos():
    return service.listar_servicos()


@app.post("/appointments", status_code=201)
def criar_agendamento(entrada: AgendamentoEntrada):
    return service.criar_agendamento(
        entrada.cliente_nome, entrada.cliente_contato, entrada.service_id, entrada.data_hora
    )


@app.get("/appointments")
def listar_agendamentos(status: str | None = None):
    return service.listar_agendamentos(status)


@app.get("/appointments/{appointment_id}")
def buscar_agendamento(appointment_id: int):
    return service.buscar_agendamento(appointment_id)


@app.patch("/appointments/{appointment_id}/cancel")
def cancelar_agendamento(appointment_id: int):
    return service.cancelar_agendamento(appointment_id)
