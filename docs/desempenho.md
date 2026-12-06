# Desafio 3 – Teste de desempenho

- **Ferramenta:** Locust (modo `--headless`)
- **Endpoint testado:** `GET /appointments`, que lê todos os agendamentos do banco. Foi escolhido porque, diferente de `/services`, depende do volume de dados.
- **Script:** [perf/locustfile.py](../perf/locustfile.py). Cada usuário virtual faz requisições em sequência, sem pausa.
- **Massa de dados:** [perf/seed.py](../perf/seed.py) recria o banco com **500 agendamentos** antes de cada experimento, o que dá cerca de 84 KB de JSON por resposta.
- **Evidências:** relatórios [perf/results/expA.html](../perf/results/expA.html) e [perf/results/expB.html](../perf/results/expB.html) (abrir no navegador)

## Condições (iguais nos dois experimentos)

- Mesma máquina (Windows 11, Python 3.13), API e Locust rodando juntos localmente
- `uvicorn app.main:app --port 8000`: 1 processo, configuração padrão
- Banco recriado com `perf/seed.py` (500 agendamentos) imediatamente antes de cada execução
- Duração de 1 minuto e todos os usuários iniciados no primeiro segundo (`-r` igual a `-u`)

## Resultados

| Métrica | A – 10 usuários | B – 30 usuários | Variação |
|---|---|---|---|
| Requisições totais | 4.632 | 4.190 | −9,5% |
| Tempo médio de resposta | 128 ms | 425 ms | **+232% (≈3,3×)** |
| Mediana (p50) | 120 ms | 410 ms | +242% |
| **p95** | **130 ms** | **440 ms** | **+238% (≈3,4×)** |
| Máximo | 2.172 ms | 2.478 ms | — |
| **Requisições por segundo (RPS)** | **78,1** | **70,4** | **−9,9%** |
| **Taxa de erros** | **0%** | **0%** | — |

Fonte: tabelas "Request Statistics" e "Response Time Statistics" dos relatórios HTML.

## Análise

1. **A vazão não aumentou com mais usuários.** Com 3× mais usuários, o RPS caiu de 78 para 70. A aplicação já estava no limite com 10 usuários: em torno de 75–80 requisições por segundo nesse endpoint, nesta máquina.
2. **O tempo de resposta cresceu na mesma proporção da carga.** Média e p95 ficaram cerca de 3,3× maiores, praticamente a mesma razão entre 30 e 10 usuários. Isso é o comportamento típico de um servidor saturado: o trabalho não fica mais rápido e as requisições extras esperam na fila. Pela Lei de Little: 30 usuários ÷ 70 req/s ≈ 0,43 s, que bate com a média medida de 425 ms.
3. **Não houve erros** (0% nos dois casos). A aplicação ficou mais lenta, mas continuou correta. A degradação apareceu só na latência.
4. **Os picos de cerca de 2 s** (máximo) acontecem nos primeiros segundos de cada execução, quando todos os usuários começam ao mesmo tempo. O p99 ficou em 140 ms (A) e 460 ms (B), o que mostra que esses picos são raros.
5. **Gargalos prováveis:**
   - um único processo do uvicorn, que não aproveita todos os núcleos da CPU;
   - a resposta devolve os 500 agendamentos inteiros (cerca de 84 KB), e a serialização em JSON consome CPU;
   - uma nova conexão SQLite é aberta a cada requisição;
   - o Locust roda na mesma máquina e disputa CPU com a API (isso afeta A e B igualmente, mas reduz os números absolutos).

## Melhorias propostas

1. **Paginação** em `GET /appointments` (`?limit=50&offset=0`): reduz o tamanho da resposta e o custo de serialização.
2. **Mais processos** (`uvicorn --workers 4`) para usar todos os núcleos.
3. **Índice** em `appointments(status, inicio)`: acelera os filtros por status e a verificação de conflito à medida que o volume cresce.
4. **Cache** de `GET /services`, que muda raramente.
5. Para produção: **PostgreSQL com pool de conexões** no lugar de SQLite com uma conexão por requisição.
6. Rodar o gerador de carga **em outra máquina** para medir a API sem interferência.

## Como reproduzir

```
# terminal 1
python perf/seed.py
uvicorn app.main:app --port 8000

# terminal 2 – Experimento A
locust -f perf/locustfile.py --headless -u 10 -r 10 -t 1m --host http://localhost:8000 --html perf/results/expA.html

# Experimento B (recriar a massa antes: python perf/seed.py)
locust -f perf/locustfile.py --headless -u 30 -r 30 -t 1m --host http://localhost:8000 --html perf/results/expB.html
```
