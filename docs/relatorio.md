# AgendaFácil: aplicação de BDD, injeção de falhas e teste de desempenho em uma API REST

Relatório do trabalho final da disciplina Teste de Software – Pontifícia Universidade Católica de Minas Gerais.

Integrantes: Áulus Arcanjo, Lucas Ferreira, Arthur Candian, Arthur Pedra, Cauê Afonso Moraes e Vitor Veiga Silva.

A versão formatada (capa, folha de rosto e sumário) está em [relatorio.pdf](relatorio.pdf).

## 1 INTRODUÇÃO

Este relatório apresenta o trabalho final da disciplina Teste de Software. A equipe desenvolveu o AgendaFácil, uma API REST simples para agendamento de serviços, e aplicou sobre ela três técnicas de teste: BDD (Behavior-Driven Development), injeção de falhas e teste de desempenho.

A seção 2 descreve o sistema. As seções 3, 4 e 5 apresentam cada desafio, com os testes feitos, as evidências e a análise dos resultados, e a seção 6 traz as considerações finais. Os testes foram executados novamente em 6 de dezembro de 2026 para a elaboração deste relatório.

## 2 DESCRIÇÃO DO SISTEMA

### 2.1 Tecnologias e organização do código

A API foi feita em Python com o framework FastAPI, que gera automaticamente uma página (Swagger) onde os endpoints podem ser testados pelo navegador (FASTAPI, [2026]). Os dados ficam em um banco SQLite, que é apenas um arquivo e não exige a instalação de um servidor. Os testes usam o pytest (PYTEST, [2026]), com o plugin pytest-bdd para os cenários BDD (PYTEST-BDD, [2026]), e os testes de desempenho usam o Locust (LOCUST, [2026]).

O código foi dividido em camadas: uma recebe as requisições, outra aplica as regras de negócio e outra executa os comandos no banco. Essa divisão facilitou a injeção de falhas, porque os erros de banco puderam ser simulados trocando apenas a camada de acesso aos dados durante os testes. Toda gravação é feita dentro de uma transação, de modo que, se algo der errado no meio da operação, nada é salvo (SQLITE, [2026]).

### 2.2 Funcionalidades e regras de negócio

Foram implementadas as funcionalidades do Quadro 1.

Quadro: Requisitos funcionais implementados

| Requisito | Descrição | Endpoint |
|---|---|---|
| RF01 | Consultar serviços (nome, descrição, preço e duração) | GET /services |
| RF02 | Realizar agendamento | POST /appointments |
| RF03 | Consultar agendamentos (todos, por status ou por id) | GET /appointments e GET /appointments/{id} |
| RF04 | Cancelar agendamento | PATCH /appointments/{id}/cancel |
| RF05 | Impedir conflito entre agendamentos ativos | verificação feita no POST /appointments |

Fonte: elaborado pelos autores (2026).

A verificação de horário livre (RF05) não tem um endpoint próprio. Ela é feita no momento de criar o agendamento, que é quando o conflito precisa ser evitado. Os serviços (corte de cabelo, barba, manicure e coloração) são cadastrados automaticamente quando a API é iniciada pela primeira vez.

Todas as regras de negócio sugeridas no enunciado foram adotadas. O Quadro 2 mostra como a API responde quando cada regra é violada.

Quadro: Regras de negócio

| Regra | Comportamento da API |
|---|---|
| RN01 – nome e contato obrigatórios | recusa o pedido (código 422) |
| RN02 – somente serviços cadastrados | recusa o pedido (código 404) |
| RN03 – sem agendamento em data passada | recusa o pedido (código 422) |
| RN04 – sem dois agendamentos ativos no mesmo horário, considerando a duração do serviço | recusa o pedido (código 409) |
| RN05 – só cancela agendamento existente e ainda não cancelado | recusa o pedido (código 404 ou 409) |
| RN06 – cancelamento libera o horário | o horário cancelado volta a ficar disponível |
| RN07 – só confirma após as validações | o agendamento só é gravado depois de todas as verificações |

Fonte: elaborado pelos autores (2026).

### 2.3 Ambiente de execução

Os testes foram executados em um computador com Windows 11 Pro, processador AMD Ryzen 5 5500 (6 núcleos e 12 threads) e 16 GB de memória, com Python 3.12. Os testes de BDD e de injeção de falhas não precisam da API rodando: cada teste chama a aplicação diretamente e usa um banco temporário próprio, então um teste não interfere no outro.

### 2.4 Demonstração da API

Para mostrar a API funcionando, algumas requisições foram feitas pelo Swagger com um banco vazio. A Figura 1 mostra os endpoints disponíveis.

Figura: Endpoints da API no Swagger

![Endpoints da API no Swagger](../evidencias/prints/05_swagger_endpoints.png)

Fonte: elaborado pelos autores (2026).

Na Figura 2, um agendamento de corte de cabelo é criado para o dia seguinte às 10h. A API responde com o código 201 e o agendamento fica com status ATIVO, ocupando o intervalo das 10h às 10h30.

Figura: Criação de um agendamento (resposta 201)

![Criação de um agendamento](../evidencias/prints/07_swagger_post_201.png)

Fonte: elaborado pelos autores (2026).

Em seguida, outro cliente tenta agendar o mesmo serviço às 10h15 (Figura 3). Esse horário não coincide com o início do agendamento anterior, mas está dentro dos seus 30 minutos, e por isso a API recusa o pedido com o código 409, conforme a RN04.

Figura: Tentativa de agendamento em horário ocupado (resposta 409)

![Agendamento em horário ocupado](../evidencias/prints/08_swagger_post_409_conflito.png)

Fonte: elaborado pelos autores (2026).

Por fim, o primeiro agendamento é cancelado e passa a ter o status CANCELADO (Figura 4).

Figura: Cancelamento de um agendamento (resposta 200)

![Cancelamento de um agendamento](../evidencias/prints/09_swagger_patch_cancel.png)

Fonte: elaborado pelos autores (2026).

## 3 DESAFIO 1 – BDD

### 3.1 Cenários especificados

No BDD, o comportamento esperado do sistema é descrito em uma linguagem próxima da usada pelas pessoas envolvidas no negócio, no formato Dado, Quando e Então, e essa descrição é usada diretamente como teste automatizado (NORTH, 2006). A equipe escreveu quatro cenários em Gherkin, no arquivo tests/features/agendamento.feature, reproduzidos no Quadro 3.

Quadro: Cenários BDD especificados em Gherkin

```gherkin
Funcionalidade: Agendamento de serviços

  Contexto:
    Dado que existe o serviço "Corte de cabelo" com duração de 30 minutos

  Cenário: Agendamento realizado com sucesso
    Dado que o horário de amanhã às 10:00 está livre
    Quando o cliente "Ana" solicita o agendamento para amanhã às 10:00
    Então o sistema confirma o agendamento com status "ATIVO"

  Cenário: Impedir agendamento em horário ocupado
    Dado que existe um agendamento ativo para amanhã às 10:00
    Quando o cliente "Bruno" solicita o agendamento para amanhã às 10:15
    Então o sistema rejeita a solicitação com o código 409
    E informa que o horário não está disponível

  Cenário: Impedir agendamento em data passada
    Quando o cliente "Carla" solicita o agendamento para ontem às 10:00
    Então o sistema rejeita a solicitação com o código 422
    E informa que não é possível agendar em data passada

  Cenário: Cancelar agendamento libera o horário
    Dado que existe um agendamento ativo para amanhã às 10:00
    Quando o cliente cancela esse agendamento
    Então o status do agendamento passa a ser "CANCELADO"
    E o cliente "Diego" consegue agendar para amanhã às 10:00
```

Fonte: elaborado pelos autores (2026).

O primeiro cenário é o caso de sucesso e cobre as regras RN01 e RN02. O segundo e o terceiro são cenários de falha ligados a regras de negócio: o segundo verifica a RN04 e o terceiro a RN03. O quarto cenário verifica o cancelamento (RN05) e a liberação do horário cancelado (RN06). Com isso, os três tipos de cenário pedidos no enunciado (sucesso, falha e regra de negócio) estão contemplados.

No segundo cenário, o novo pedido foi marcado para as 10h15, e não para as 10h. Se fosse para o mesmo horário exato, o teste passaria mesmo que a aplicação ignorasse a duração do serviço. Com 10h15, o teste só passa se a sobreposição de intervalos for de fato verificada.

### 3.2 Automação dos cenários

Os passos dos cenários foram implementados no arquivo tests/test_bdd_steps.py. Cada passo faz requisições à API pelo TestClient, ferramenta do FastAPI que chama a aplicação sem precisar iniciar o servidor, e as informações compartilhadas entre os passos de um mesmo cenário, como o agendamento criado no passo Dado, ficam guardadas em um dicionário de contexto.

As datas são escritas nos cenários como "ontem" e "amanhã" e convertidas em datas reais no momento da execução. Isso evita que os testes deixem de funcionar com o passar do tempo, o que aconteceria com datas fixas, já que a RN03 proíbe agendamentos no passado. Outro cuidado foi não confiar apenas no código de resposta: no primeiro cenário, o passo Então consulta o agendamento novamente pela API para confirmar que ele foi de fato gravado no banco.

### 3.3 Resultados

Os quatro cenários foram executados com sucesso, como mostra a Figura 5. A saída completa da execução está no arquivo evidencias/bdd.txt do repositório.

Figura: Execução dos cenários BDD

![Execução dos cenários BDD](../evidencias/prints/01_bdd_pytest.png)

Fonte: elaborado pelos autores (2026).

## 4 DESAFIO 2 – INJEÇÃO DE FALHAS

### 4.1 Estratégia adotada

O ponto escolhido para a injeção de falhas foi o módulo repository.py, que executa as instruções SQL. Durante cada teste, o monkeypatch do pytest substitui uma função desse módulo por outra que lança uma exceção, simulando um problema no banco de dados. Ao fim do teste, a função original é restaurada automaticamente.

O enunciado ressalta que não basta provocar uma exceção, e por isso cada teste verifica três aspectos: a resposta recebida pelo cliente, a consistência dos dados depois da falha e a recuperação da aplicação quando a falha deixa de existir. Foram implementados dois cenários obrigatórios e um terceiro, exploratório, descritos a seguir e resumidos no Quadro 4. O código está em tests/test_fault_injection.py.

### 4.2 Cenário 1: falha de disco ao gravar um agendamento

Este cenário envolve o RF02. A função insert_appointment foi substituída por uma versão que executa o INSERT normalmente e, logo depois, antes do COMMIT, lança a exceção sqlite3.OperationalError com a mensagem "disk I/O error". A situação simulada é a de um disco que falha no meio da gravação.

O comportamento esperado era que a API respondesse com o código 503 e uma mensagem genérica, sem expor o erro interno, e que nenhum agendamento ficasse gravado pela metade. Foi o que aconteceu: a resposta foi 503 com a mensagem "Serviço temporariamente indisponível. Tente novamente em instantes.", a consulta de agendamentos retornou uma lista vazia, pois o ROLLBACK desfez o INSERT, e, depois que a falha foi removida, o mesmo horário pôde ser agendado normalmente.

### 4.3 Cenário 2: banco bloqueado durante o cancelamento

Este cenário envolve o RF04. A função update_status foi substituída por uma versão que lança sqlite3.OperationalError com a mensagem "database is locked", que é o erro que o SQLite produz quando outro processo mantém o banco bloqueado.

O risco nesse caso é o agendamento ficar em um estado intermediário, em que o horário seria liberado sem que o cancelamento tivesse sido concluído. O teste verificou que a API respondeu com 503, que o agendamento continuou com status ATIVO e que uma nova tentativa de agendar o mesmo horário foi recusada com 409, ou seja, a RN04 continuou valendo. Sem a falha, o cancelamento funcionou e retornou o status CANCELADO.

### 4.4 Cenário 3: erro inesperado fora do banco

O terceiro cenário foi incluído para investigar um tipo de falha que a aplicação não trata de forma específica. A função list_services, usada pelo RF01, foi substituída por uma que lança RuntimeError, representando um erro de programação, e não um erro do banco.

A API respondeu com o código 500 e o texto puro "Internal Server Error", diferente das demais respostas de erro, que são em JSON. O detalhe interno do erro não foi exposto e a requisição seguinte funcionou normalmente. O teste registra esse comportamento como ele é hoje, e ele é discutido como limitação na seção 4.7.

Quadro: Resumo dos cenários de injeção de falhas

| Cenário | Ponto de injeção | Falha introduzida | Resposta | Estado dos dados |
|---|---|---|---|---|
| 1 – RF02 | insert_appointment | erro de disco após o INSERT | 503 em JSON | nenhum registro gravado |
| 2 – RF04 | update_status | banco bloqueado | 503 em JSON | agendamento continua ATIVO e horário ocupado |
| 3 – RF01 | list_services | RuntimeError | 500 em texto puro | sem alteração (operação de leitura) |

Fonte: elaborado pelos autores (2026).

### 4.5 Resultados

Os três testes foram executados com sucesso (Figura 6). Na parte "Captured log call" da saída aparecem as mensagens que a API registrou no log durante as falhas, com o detalhe técnico do erro. Esse detalhe fica só no log do servidor; o cliente recebe apenas a mensagem genérica.

Figura: Execução dos testes de injeção de falhas

![Execução dos testes de injeção de falhas](../evidencias/prints/02_fault_injection_pytest.png)

Fonte: elaborado pelos autores (2026).

### 4.6 Verificação por mutação

Um teste que passa sempre não garante nada. Para confirmar que o teste do cenário 1 realmente detecta a perda de consistência, o comando que desfaz a transação em caso de erro (ROLLBACK, no arquivo app/db.py) foi trocado temporariamente por um COMMIT, simulando um erro de implementação em que a transação é gravada mesmo quando algo falha. Com essa alteração, o teste falhou ao encontrar o agendamento que não deveria existir (Figura 7). O arquivo foi restaurado em seguida e os testes voltaram a passar.

Figura: Teste do cenário 1 falhando com a transação alterada

![Teste de mutação](../evidencias/prints/03_fault_injection_mutacao.png)

Fonte: elaborado pelos autores (2026).

O cenário 2 continuou passando com a alteração, o que era esperado. Nele a falha acontece no próprio UPDATE, então não há nenhuma alteração pendente para ser desfeita ou gravada.

### 4.7 Análise e melhorias

Nos cenários 1 e 2, o que garantiu a consistência dos dados foi o uso de uma única transação por operação: uma falha no meio do processamento não deixou dados pela metade. A conversão dos erros de banco em respostas 503 também se mostrou adequada, porque indica ao cliente que o problema é temporário e não foi causado pela requisição dele. Sem o tratamento específico para sqlite3.Error, o cliente receberia um erro 500 genérico.

O cenário 3 mostrou uma limitação: o tratamento de erros cobre apenas as falhas do SQLite. Um erro de programação gera uma resposta fora do padrão adotado no resto da API, o que pode atrapalhar um cliente que espera sempre uma resposta em JSON.

Como melhorias, a equipe propõe: criar um tratamento genérico para qualquer exceção, devolvendo JSON no mesmo formato das outras respostas, o que resolve a limitação do cenário 3; repetir automaticamente a operação, com intervalos crescentes, em erros transitórios como o de banco bloqueado, antes de devolver 503; incluir o cabeçalho Retry-After nas respostas 503; e registrar um identificador de requisição no log e na resposta, para facilitar o rastreamento de falhas.

## 5 DESAFIO 3 – TESTE DE DESEMPENHO

### 5.1 Metodologia

O endpoint escolhido foi o GET /appointments, que retorna todos os agendamentos cadastrados. A escolha se deve ao fato de o custo dessa operação crescer com o volume de dados, ao contrário do GET /services, que sempre retorna os mesmos quatro serviços.

O script do Locust (perf/locustfile.py) define um usuário virtual que faz requisições seguidas ao endpoint, sem intervalo entre elas. Antes de cada experimento, o script perf/seed.py recria o banco com 500 agendamentos, o que gera respostas de 85.677 bytes. Os dois experimentos foram executados na mesma máquina, com a API reiniciada e o banco recriado antes de cada um, com um único processo do uvicorn e com todos os usuários iniciados no primeiro segundo. O experimento A usou 10 usuários simultâneos e o experimento B, 30, ambos com duração de 1 minuto, conforme o enunciado.

### 5.2 Resultados

A Tabela 1 apresenta as métricas obtidas nos dois experimentos. Os valores foram retirados dos relatórios gerados pelo Locust, mostrados nas Figuras 8 e 9.

Tabela: Métricas dos experimentos de desempenho

| Métrica | Experimento A (10 usuários) | Experimento B (30 usuários) | Variação |
|---|---|---|---|
| Requisições totais | 2.806 | 2.767 | −1,4% |
| Tempo médio de resposta (ms) | 212 | 643 | +204% |
| Mediana (ms) | 210 | 630 | +200% |
| Percentil 95 (ms) | 230 | 680 | +196% |
| Percentil 99 (ms) | 240 | 1.500 | +525% |
| Tempo máximo (ms) | 1.247 | 1.728 | +39% |
| Requisições por segundo | 47,2 | 46,4 | −1,7% |
| Taxa de erros | 0% | 0% | – |

Fonte: elaborado pelos autores (2026).

Figura: Relatório do Locust para o experimento A (10 usuários)

![Relatório do experimento A](../evidencias/prints/10_locust_expA_relatorio.png)

Fonte: elaborado pelos autores (2026).

Figura: Relatório do Locust para o experimento B (30 usuários)

![Relatório do experimento B](../evidencias/prints/10_locust_expB_relatorio.png)

Fonte: elaborado pelos autores (2026).

### 5.3 Análise dos resultados

O primeiro ponto a observar é que triplicar o número de usuários não aumentou a vazão. Nos dois experimentos a API atendeu cerca de 47 requisições por segundo, o que indica que ela já estava no seu limite com 10 usuários.

Como a vazão não mudou, o tempo de resposta aumentou praticamente na mesma proporção da carga: a média, a mediana e o percentil 95 ficaram cerca de três vezes maiores no experimento B. Esse é o comportamento esperado de um servidor saturado. Cada requisição continua levando o mesmo tempo para ser processada, e as requisições excedentes esperam em fila. A Lei de Little, segundo a qual o número médio de elementos em um sistema é igual à taxa de chegada multiplicada pelo tempo médio de permanência (LITTLE, 1961), confirma os valores medidos. Dividindo o número de usuários pela vazão, obtém-se 10 / 47,2 ≈ 0,21 s para o experimento A e 30 / 46,4 ≈ 0,65 s para o B, muito próximos dos tempos médios de 212 ms e 643 ms.

Não houve nenhum erro nos dois experimentos. A aplicação ficou mais lenta com 30 usuários, mas continuou respondendo corretamente a todas as requisições.

Chama atenção o percentil 99 do experimento B (1.500 ms), muito acima do percentil 95 (680 ms). O histórico registrado pelo Locust a cada segundo mostra que só a primeira leva de requisições foi lenta: cerca de 1,2 s no experimento A e 1,6 s no B, no momento em que todos os usuários começam ao mesmo tempo. Depois disso os tempos se estabilizam, o que também aparece no gráfico de tempos de resposta das Figuras 8 e 9. No experimento B essas 30 primeiras requisições representam 1,1% do total, por isso afetam o percentil 99. No A, as 10 primeiras são apenas 0,4% e não chegam a afetar esse percentil.

Quanto às causas da limitação, a equipe identificou as seguintes: a API roda em um único processo do uvicorn e não aproveita os demais núcleos do processador; cada resposta contém os 500 agendamentos, e montar e serializar esse JSON consome processamento a cada requisição; uma nova conexão com o SQLite é aberta em toda requisição; e o Locust foi executado na mesma máquina, disputando processador com a API. Este último fator afeta os dois experimentos da mesma forma, mas reduz os valores absolutos.

Os mesmos experimentos já haviam sido executados uma vez em outra máquina, durante o desenvolvimento, e obtiveram 78,1 e 70,4 requisições por segundo, com tempos médios de 128 ms e 425 ms. Os valores absolutos mudaram com o equipamento, mas o comportamento foi o mesmo: vazão estável, tempo de resposta cerca de três vezes maior no experimento B e nenhum erro. Isso reforça que a limitação está na forma como a aplicação é executada, e não na máquina utilizada.

## 6 CONSIDERAÇÕES FINAIS

O trabalho permitiu aplicar na prática três técnicas de teste estudadas na disciplina, e todos os testes foram executados com sucesso. O BDD ajudou a definir com clareza o que a API deve responder em cada situação. A injeção de falhas mostrou que não basta olhar o código de resposta, é preciso conferir os dados depois da falha. O teste de desempenho mostrou que a API atinge seu limite em torno de 47 requisições por segundo e que, a partir daí, mais usuários só aumentam o tempo de espera. Como limitação, o teste de desempenho cobriu apenas um endpoint e foi executado com a API e o Locust na mesma máquina.

## REFERÊNCIAS

FASTAPI. **FastAPI**. [S. l.], [2026]. Disponível em: https://fastapi.tiangolo.com/. Acesso em: 6 dez. 2026.

LITTLE, John D. C. A proof for the queuing formula: L = λW. **Operations Research**, v. 9, n. 3, p. 383-387, 1961.

LOCUST. **Locust documentation**. [S. l.], [2026]. Disponível em: https://docs.locust.io/. Acesso em: 6 dez. 2026.

NORTH, Dan. Introducing BDD. **Better Software**, mar. 2006. Disponível em: https://dannorth.net/introducing-bdd/. Acesso em: 6 dez. 2026.

PYTEST. **pytest documentation**. [S. l.], [2026]. Disponível em: https://docs.pytest.org/. Acesso em: 6 dez. 2026.

PYTEST-BDD. **pytest-bdd documentation**. [S. l.], [2026]. Disponível em: https://pytest-bdd.readthedocs.io/. Acesso em: 6 dez. 2026.

SQLITE. **Transaction**. [S. l.], [2026]. Disponível em: https://www.sqlite.org/lang_transaction.html. Acesso em: 6 dez. 2026.

## APÊNDICE A – INSTRUÇÕES DE EXECUÇÃO

O código-fonte, os testes e as evidências estão no repositório Git do trabalho. Para reproduzir os resultados, é necessário ter o Python 3.11 ou superior instalado e executar os comandos do Quadro 5 na pasta do projeto.

Quadro: Comandos para instalação e execução dos testes

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

pytest -v                                     (todos os testes)
pytest tests/test_bdd_steps.py -v             (somente BDD)
pytest tests/test_fault_injection.py -v -rA   (somente injeção de falhas)

python perf/seed.py                           (terminal 1)
uvicorn app.main:app --port 8000

locust -f perf/locustfile.py --headless -u 10 -r 10 -t 1m
       --host http://localhost:8000 --html perf/results/expA.html   (terminal 2)
```

Fonte: elaborado pelos autores (2026).

Para o experimento B, a API deve ser encerrada, o comando python perf/seed.py executado novamente e a API iniciada outra vez; em seguida, o Locust é executado com -u 30 -r 30 e o relatório gravado em perf/results/expB.html. A API pode ser acessada pelo navegador em http://localhost:8000/docs.
