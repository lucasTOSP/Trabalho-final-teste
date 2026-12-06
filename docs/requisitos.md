# Funcionalidades, regras de negócio e decisões

## Requisitos funcionais implementados

| RF | Descrição | Endpoint |
|---|---|---|
| RF01 | Consultar serviços (nome, descrição, preço, duração) | `GET /services` |
| RF02 | Realizar agendamento | `POST /appointments` |
| RF03 | Consultar agendamentos (todos, por status ou por id) | `GET /appointments`, `GET /appointments?status=ATIVO`, `GET /appointments/{id}` |
| RF04 | Cancelar agendamento | `PATCH /appointments/{id}/cancel` |
| RF05 | Impedir conflitos de horário | verificado dentro do `POST /appointments` |

**Decisão (RF05):** não foi criado um endpoint separado de disponibilidade. A verificação de conflito acontece no próprio `POST`, que é onde a regra precisa ser garantida. Para saber os horários ocupados, basta consultar `GET /appointments?status=ATIVO`.

Exemplo de corpo do `POST /appointments`:
```json
{
  "cliente_nome": "Ana",
  "cliente_contato": "ana@email.com",
  "service_id": 1,
  "data_hora": "2026-12-20T10:00:00"
}
```

Os serviços são cadastrados automaticamente quando a API inicia: Corte de cabelo (30 min), Barba (20 min), Manicure (45 min) e Coloração (90 min).

## Regras de negócio

| Regra | Como foi implementada | Resposta |
|---|---|---|
| RN01 – nome e contato obrigatórios | campo ausente ou em branco é rejeitado | 422 |
| RN02 – só serviços cadastrados | `service_id` inexistente é rejeitado | 404 |
| RN03 – sem datas passadas | data/hora menor ou igual ao momento atual é rejeitada | 422 |
| RN04 – sem dois agendamentos ativos no mesmo horário | o intervalo `[início, início + duração)` não pode se sobrepor ao de outro agendamento `ATIVO` | 409 |
| RN05 – só cancela o que existe e não está cancelado | id inexistente → 404; já cancelado → 409 | 404 / 409 |
| RN06 – cancelar libera o horário | o conflito só considera status `ATIVO`, então um cancelado não bloqueia mais | — |
| RN07 – só confirma após validar | validações e gravação ocorrem em uma única transação (`BEGIN IMMEDIATE` … `COMMIT`); qualquer erro faz `ROLLBACK` | — |

## Decisões técnicas

- **Python + FastAPI:** API simples, com Swagger automático em `/docs` para demonstração.
- **SQLite (`sqlite3` da biblioteca padrão):** o enunciado exige persistência; o SQLite é apenas um arquivo (`agendafacil.db`), sem servidor para instalar ou configurar.
- **Camadas:** `main.py` (HTTP) → `service.py` (regras) → `repository.py` (SQL) → `db.py` (conexão/transação). A separação do `repository` facilita a injeção de falhas.
- **Erros de banco** (`sqlite3.Error`) são convertidos em `503` com mensagem genérica; o detalhe técnico vai só para o log.
- **Datas** são gravadas como texto no formato fixo `AAAA-MM-DDTHH:MM:SS`, o que permite comparar intervalos diretamente no SQL.
- **Status** do agendamento: `ATIVO` ou `CANCELADO`.
