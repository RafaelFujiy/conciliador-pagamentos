# ADR 0002 — PostgreSQL como banco

- **Status:** aceito
- **Data:** 2026-12-28

## Contexto
O livro-razão exige transação, soma zero e histórico. A conciliação cruza três conjuntos de dados.

## Decisão
PostgreSQL 18, no Docker e no RDS.

## Alternativas

| Opção | A favor | Contra |
|---|---|---|
| DynamoDB | Sem custo parado e sem VPC | Junções, somas e restrições passariam para o código |
| Aurora Serverless | Escala automática | Mais custo e complexidade para este volume |

## Consequências
- As garantias ficam no banco, e não só no código.
- O RDS cobra por hora ligada e exige rede privada.

**Custo de voltar atrás:** alto. As regras do razão dependem de recursos do PostgreSQL.
