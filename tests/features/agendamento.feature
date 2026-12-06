# language: pt
Funcionalidade: Agendamento de serviços
  Como cliente do AgendaFácil
  Quero agendar e cancelar serviços
  Para garantir meu horário sem conflitos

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
