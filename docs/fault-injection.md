# Desafio 2 – Fault Injection

- **Ferramenta:** `monkeypatch` do pytest, que troca uma função por outra que falha durante o teste
- **Ponto de injeção:** módulo [app/repository.py](../app/repository.py), a camada que conversa com o banco
- **Código:** [tests/test_fault_injection.py](../tests/test_fault_injection.py)
- **Evidência:** [evidencias/fault_injection.txt](../evidencias/fault_injection.txt) (inclui os logs de erro gerados pela API durante as falhas)

Cada teste verifica três coisas: (1) a resposta que o cliente recebe, (2) se os dados continuam consistentes e (3) se a API volta a funcionar quando a falha some.

## Cenário 1 – Falha de disco ao gravar um agendamento (RF02)

| Item | Descrição |
|---|---|
| Funcionalidade / ponto | RF02 – `POST /appointments`, função `repository.insert_appointment` |
| Falha introduzida | o `INSERT` é executado e, logo depois, antes do `COMMIT`, ocorre `sqlite3.OperationalError("disk I/O error")` |
| Comportamento esperado | resposta 503 com mensagem genérica, sem expor o erro interno; nenhum agendamento "meio gravado"; o horário continua livre |
| Resultado observado | 503 `{"detail": "Serviço temporariamente indisponível. Tente novamente em instantes."}`; `GET /appointments` retorna lista vazia (o `ROLLBACK` desfez o `INSERT`); sem a falha, o mesmo horário é agendado com 201 |
| Situação | **Passou** |

**Prova de que o teste é útil:** a transação foi alterada de propósito para fazer `COMMIT` mesmo com erro, e este teste **falhou**, porque encontrou o registro órfão. Ou seja, o teste realmente detecta perda de consistência. Saída dessa execução: [evidencias/fault_injection_mutacao.txt](../evidencias/fault_injection_mutacao.txt) e print `evidencias/prints/03_fault_injection_mutacao.png` (o código foi restaurado logo depois).

## Cenário 2 – Banco bloqueado ao cancelar (RF04)

| Item | Descrição |
|---|---|
| Funcionalidade / ponto | RF04 – `PATCH /appointments/{id}/cancel`, função `repository.update_status` |
| Falha introduzida | `sqlite3.OperationalError("database is locked")`, simulando outro processo segurando o banco |
| Comportamento esperado | resposta 503; o agendamento continua `ATIVO`; o horário continua bloqueado (não pode existir um estado "meio cancelado" que libere o horário sem cancelar de fato) |
| Resultado observado | 503; status continua `ATIVO`; nova tentativa no mesmo horário recebe 409 (RN04 preservada); sem a falha, o cancelamento funciona (200, `CANCELADO`) |
| Situação | **Passou** |

## Cenário 3 (exploratório) – Erro inesperado fora do banco (RF01)

| Item | Descrição |
|---|---|
| Funcionalidade / ponto | RF01 – `GET /services`, função `repository.list_services` |
| Falha introduzida | `RuntimeError`, que representa um bug de programação e não um erro do banco |
| Resultado observado | a API responde **500 com texto puro** (`Internal Server Error`), fora do padrão JSON das demais respostas. Não vaza detalhes internos e a próxima requisição funciona normalmente |
| Situação | Passou (o teste documenta o comportamento atual) |

Esse cenário mostra uma **limitação**: o tratamento de erros cobre apenas falhas do SQLite.

## Análise

- A transação única por operação (`BEGIN IMMEDIATE` … `COMMIT`/`ROLLBACK`) foi o que garantiu a consistência nos cenários 1 e 2: uma falha no meio do processamento não deixa dados pela metade.
- Converter erros de banco em `503` deixa claro ao cliente que o problema é temporário e não culpa dele, diferente de um `500` genérico. Sem o handler de `sqlite3.Error` em [app/main.py](../app/main.py), o cliente receberia um `500 Internal Server Error` em texto.
- O detalhe técnico do erro aparece apenas no log do servidor (ver evidência), não na resposta.

## Melhorias possíveis

1. **Handler genérico** para qualquer `Exception`, devolvendo JSON padronizado (resolve a limitação do cenário 3).
2. **Retry com backoff** para erros transitórios como `database is locked`, antes de devolver 503.
3. **Cabeçalho `Retry-After`** nas respostas 503.
4. **Identificador de correlação** (request id) no log e na resposta, para rastrear a falha.
5. **Timeout** no acesso ao banco, já configurado em 5 s na conexão, e **circuit breaker** se houver um banco remoto no futuro.

## Como executar

```
pytest tests/test_fault_injection.py -v -rA
```
