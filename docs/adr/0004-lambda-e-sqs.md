# ADR 0004 — Lambda e SQS para o processamento

- **Status:** aceito
- **Data:** 2026-12-28

## Contexto
O trabalho chega em eventos curtos e em poucos arquivos por dia. O ambiente de demonstração fica parado quase todo o tempo.

## Decisão
Lambda acionada por SQS, com fila de mortas, lote parcial e concorrência máxima no gatilho.

## Alternativas

| Opção | A favor | Contra |
|---|---|---|
| ECS Fargate | Sem limite de tempo curto | Cobra enquanto está ligado |
| RabbitMQ | Roteamento flexível | Mais um serviço para operar |

## Consequências
- Sem custo parado no processamento.
- Entrega repetida e fora de ordem é normal, e todo consumidor precisa tolerar.
- Arquivo é limitado a 20 mil linhas, para caber no tempo da função.

**Custo de voltar atrás:** baixo. Os casos de uso não conhecem Lambda.
