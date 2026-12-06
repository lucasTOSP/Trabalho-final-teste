# Desafio 1 – BDD

- **Ferramenta:** pytest-bdd (Gherkin em português, `# language: pt`)
- **Cenários:** [tests/features/agendamento.feature](../tests/features/agendamento.feature)
- **Passos (código):** [tests/test_bdd_steps.py](../tests/test_bdd_steps.py)
- **Evidência:** [evidencias/bdd.txt](../evidencias/bdd.txt)

Os testes chamam a API pelo `TestClient` do FastAPI, com um banco SQLite novo e temporário em cada cenário (ver [tests/conftest.py](../tests/conftest.py)). Por isso não é preciso subir o servidor e um cenário não interfere no outro.

Contexto comum a todos os cenários: **Dado** que existe o serviço "Corte de cabelo" com duração de 30 minutos.

| # | Cenário | Tipo | Regras |
|---|---|---|---|
| 1 | Agendamento realizado com sucesso | sucesso | RN01, RN02 |
| 2 | Impedir agendamento em horário ocupado | falha + regra de negócio | RN04 |
| 3 | Impedir agendamento em data passada | falha + regra de negócio | RN03 |
| 4 | Cancelar agendamento libera o horário | sucesso + regra de negócio | RN05, RN06 |

### Detalhes

**1. Agendamento realizado com sucesso**
Dado que o horário de amanhã às 10:00 está livre
Quando o cliente "Ana" solicita o agendamento para amanhã às 10:00
Então o sistema confirma o agendamento com status "ATIVO" (resposta 201 e registro gravado no banco)

**2. Impedir agendamento em horário ocupado**
Dado que existe um agendamento ativo para amanhã às 10:00
Quando o cliente "Bruno" solicita o agendamento para amanhã às 10:15
Então o sistema rejeita a solicitação com o código 409
E informa que o horário não está disponível
> O pedido das 10:15 não coincide com o horário exato do agendamento existente, mas cai dentro dos 30 minutos dele, o que verifica que a duração do serviço é considerada.

**3. Impedir agendamento em data passada**
Quando o cliente "Carla" solicita o agendamento para ontem às 10:00
Então o sistema rejeita a solicitação com o código 422
E informa que não é possível agendar em data passada

**4. Cancelar agendamento libera o horário**
Dado que existe um agendamento ativo para amanhã às 10:00
Quando o cliente cancela esse agendamento
Então o status do agendamento passa a ser "CANCELADO"
E o cliente "Diego" consegue agendar para amanhã às 10:00

## Como executar

```
pytest tests/test_bdd_steps.py -v
```
