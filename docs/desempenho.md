# Desafio 3 – Teste de desempenho

- **Ferramenta:** Locust (modo `--headless`)
- **Endpoint testado:** `GET /appointments`, que lê todos os agendamentos do banco. Foi escolhido porque, diferente de `/services`, depende do volume de dados.
- **Script:** [perf/locustfile.py](../perf/locustfile.py). Cada usuário virtual faz requisições em sequência, sem pausa.
- **Massa de dados:** [perf/seed.py](../perf/seed.py) recria o banco com **500 agendamentos** antes de cada experimento, o que dá 85.677 bytes (cerca de 84 KB) de JSON por resposta.
- **Evidências:**
  - relatórios HTML do Locust: [perf/results/expA.html](../perf/results/expA.html) e [perf/results/expB.html](../perf/results/expB.html) (abrir no navegador)
  - saída do terminal: [perf/results/expA.txt](../perf/results/expA.txt) e [perf/results/expB.txt](../perf/results/expB.txt)
  - métricas em CSV: `perf/results/expA_stats.csv`, `expA_stats_history.csv` (e os equivalentes de B)
  - prints: [evidencias/prints/](../evidencias/prints/) (arquivos `10_*`, `11_*` e `12_*`)

## Condições (iguais nos dois experimentos)

- Mesma máquina: Windows 11 Pro, AMD Ryzen 5 5500 (6 núcleos / 12 threads), 16 GB de RAM, Python 3.12
- API e Locust rodando juntos na mesma máquina
- `uvicorn app.main:app --port 8000`: 1 processo, configuração padrão, reiniciado antes de cada experimento
- Banco recriado com `perf/seed.py` (500 agendamentos) imediatamente antes de cada execução
- Duração de 1 minuto e todos os usuários iniciados no primeiro segundo (`-r` igual a `-u`)

## Resultados (execução de 06/12/2026)

| Métrica | A – 10 usuários | B – 30 usuários | Variação |
|---|---|---|---|
| Requisições totais | 2.806 | 2.767 | −1,4% |
| Tempo médio de resposta | 212 ms | 643 ms | **+204% (≈3,0×)** |
| Mediana (p50) | 210 ms | 630 ms | +200% (3,0×) |
| **p95** | **230 ms** | **680 ms** | **+196% (≈3,0×)** |
| p99 | 240 ms | 1.500 ms | — |
| Máximo | 1.247 ms | 1.728 ms | — |
| **Requisições por segundo (RPS)** | **47,2** | **46,4** | **−1,7%** |
| **Taxa de erros** | **0%** | **0%** | — |

Fonte: tabelas "Request Statistics" e "Response Time Statistics" dos relatórios HTML (os mesmos valores estão em `expA_stats.csv` e `expB_stats.csv`).

## Análise

1. **A vazão não aumentou com mais usuários.** Com 3× mais usuários, o RPS ficou praticamente igual (47,2 contra 46,4). A aplicação já estava no limite com 10 usuários: cerca de 47 requisições por segundo nesse endpoint, nesta máquina.
2. **O tempo de resposta cresceu na mesma proporção da carga.** Média, mediana e p95 ficaram cerca de 3× maiores, a mesma razão entre 30 e 10 usuários. É o comportamento de um servidor saturado: cada requisição não fica mais rápida, e as requisições a mais esperam na fila. Pela Lei de Little, tempo médio ≈ usuários ÷ vazão: 10 ÷ 47,2 ≈ 0,21 s (medido: 212 ms) e 30 ÷ 46,4 ≈ 0,65 s (medido: 643 ms).
3. **Não houve erros** (0% nos dois casos). A aplicação ficou mais lenta, mas continuou correta. A degradação apareceu só na latência.
4. **Os picos acontecem só no início.** O histórico (`*_stats_history.csv`) mostra que a primeira leva de requisições, quando todos os usuários começam no mesmo segundo, levou cerca de 1,2 s em A e 1,6 s em B. Depois disso os tempos se estabilizam. Em B essas 30 primeiras requisições são cerca de 1,1% do total, por isso o p99 de B subiu para 1.500 ms enquanto o p95 ficou em 680 ms. Em A as 10 primeiras são só 0,4% do total e aparecem apenas a partir do p99,9.
5. **Gargalos prováveis:**
   - um único processo do uvicorn, que não aproveita os 12 threads da CPU;
   - a resposta devolve os 500 agendamentos inteiros (cerca de 84 KB), e montar e serializar esse JSON consome CPU a cada requisição;
   - uma nova conexão SQLite é aberta a cada requisição;
   - o Locust roda na mesma máquina e disputa CPU com a API (isso afeta A e B igualmente, mas reduz os números absolutos).

### Comparação com a execução anterior

Uma primeira execução, feita em outra máquina e registrada em versão anterior deste documento, mediu 78,1 RPS (A) e 70,4 RPS (B), com média de 128 ms e 425 ms. Os valores absolutos mudaram com o hardware, mas o padrão se repetiu: vazão estável, latência cerca de 3× maior com 3× mais usuários e nenhuma falha. Isso indica que a conclusão (saturação de um único processo) não depende da máquina usada.

## Melhorias propostas

1. **Paginação** em `GET /appointments` (`?limit=50&offset=0`): reduz o tamanho da resposta e o custo de serialização.
2. **Mais processos** (`uvicorn --workers 4`) para usar todos os núcleos.
3. **Índice** em `appointments(status, inicio)`: acelera os filtros por status e a verificação de conflito à medida que o volume cresce.
4. **Cache** de `GET /services`, que muda raramente.
5. Para produção: **PostgreSQL com pool de conexões** no lugar de SQLite com uma conexão por requisição.
6. Rodar o gerador de carga **em outra máquina** para medir a API sem interferência.
7. **Aquecimento (warm-up)** antes da medição ou rampa de subida (`-r` menor que `-u`), para separar o custo de inicialização do comportamento em regime.

## Como reproduzir

```
# terminal 1
python perf/seed.py
uvicorn app.main:app --port 8000

# terminal 2 – Experimento A
locust -f perf/locustfile.py --headless -u 10 -r 10 -t 1m --host http://localhost:8000 --html perf/results/expA.html --csv perf/results/expA

# Experimento B (parar a API, rodar "python perf/seed.py" e subir a API de novo antes)
locust -f perf/locustfile.py --headless -u 30 -r 30 -t 1m --host http://localhost:8000 --html perf/results/expB.html --csv perf/results/expB
```
