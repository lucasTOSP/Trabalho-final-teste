"""Desafio 3 - Teste de desempenho do endpoint GET /appointments.

Cada usuário virtual faz requisições seguidas, sem pausa entre elas, para que a
diferença entre 10 e 30 usuários simultâneos apareça nas métricas.

Experimento A: locust -f perf/locustfile.py --headless -u 10 -r 10 -t 1m --host http://localhost:8000 --html perf/results/expA.html
Experimento B: locust -f perf/locustfile.py --headless -u 30 -r 30 -t 1m --host http://localhost:8000 --html perf/results/expB.html
"""
from locust import HttpUser, constant, task


class Cliente(HttpUser):
    wait_time = constant(0)

    @task
    def listar_agendamentos(self):
        self.client.get("/appointments")
