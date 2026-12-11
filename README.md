# AgendaFácil – Trabalho Final de Teste de Software

API REST simplificada para agendamento de serviços, usada para aplicar três técnicas de teste:
**BDD**, **Fault Injection** e **Teste de Desempenho**.

## 🎥 Vídeo de apresentação

Confira a apresentação do trabalho final de Teste de Software,
com demonstrações práticas da API, BDD, Fault Injection e
testes de desempenho com Locust.

[▶️ Assistir à apresentação completa](https://drive.google.com/file/d/155GBqS7U-p2vBjrZpVt5RjdQL8hrewp1/view?usp=sharing)
Youtube: https://www.youtube.com/watch?v=JU8LKfatJAo

## Tecnologias

| Camada | Tecnologia |
|---|---|
| API | Python 3.13 + FastAPI (Swagger automático em `/docs`) |
| Persistência | SQLite (arquivo `agendafacil.db`, criado automaticamente) |
| BDD | pytest-bdd (cenários em Gherkin, em português) |
| Fault Injection | pytest + `monkeypatch` |
| Desempenho | Locust |

Não é necessário instalar Docker, servidor de banco de dados nem ferramentas externas: tudo é instalado via `pip`.

## Estrutura

```
app/           código da API (main → service → repository → db)
tests/         testes BDD (features/ + passos) e de Fault Injection
perf/          script do Locust, script de carga de dados e resultados
docs/          documentação de cada desafio
evidencias/    saídas das execuções dos testes e prints (evidencias/prints/)
```

## Documentação

- **[Relatório final](docs/relatorio.md)** ([versão em PDF](docs/relatorio.pdf)): resultados dos três desafios com prints e análise
- [Funcionalidades, regras de negócio e decisões](docs/requisitos.md)
- [Desafio 1 – BDD](docs/bdd.md)
- [Desafio 2 – Fault Injection](docs/fault-injection.md)
- [Desafio 3 – Teste de desempenho](docs/desempenho.md)

## Instalação

Pré-requisito: Python 3.11 ou superior.

```
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
```

## Executar a API

```
uvicorn app.main:app --port 8000
```

Abra http://localhost:8000/docs para testar os endpoints pelo Swagger.

| Método | Endpoint | Descrição |
|---|---|---|
| GET | `/services` | lista os serviços |
| POST | `/appointments` | cria um agendamento |
| GET | `/appointments` | lista agendamentos (filtro opcional `?status=ATIVO`) |
| GET | `/appointments/{id}` | consulta um agendamento |
| PATCH | `/appointments/{id}/cancel` | cancela um agendamento |

## Executar os testes

```
pytest -v                                  # todos (BDD + Fault Injection)
pytest tests/test_bdd_steps.py -v          # só BDD
pytest tests/test_fault_injection.py -v -rA   # só Fault Injection (com logs das falhas)
```

Os testes não precisam da API rodando: cada um usa um banco temporário próprio.

## Executar os testes de desempenho

```
# terminal 1: recria a massa de dados e sobe a API
python perf/seed.py
uvicorn app.main:app --port 8000

# terminal 2: Experimento A (10 usuários, 1 min)
locust -f perf/locustfile.py --headless -u 10 -r 10 -t 1m --host http://localhost:8000 --html perf/results/expA.html

# Experimento B (30 usuários, 1 min); rode "python perf/seed.py" antes
locust -f perf/locustfile.py --headless -u 30 -r 30 -t 1m --host http://localhost:8000 --html perf/results/expB.html
```

As métricas (média, p95, RPS e falhas) ficam no relatório `perf/results/expA.html` / `expB.html`.
