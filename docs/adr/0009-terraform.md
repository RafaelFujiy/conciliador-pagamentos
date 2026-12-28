# ADR 0009 — Terraform para a infraestrutura

- **Status:** aceito
- **Data:** 2026-12-28

## Contexto
O ambiente precisa ser criado, destruído e revisado como código.

## Decisão
Terraform, em duas partes: `base`, permanente, e `demo`, descartável.

## Alternativas

| Opção | A favor | Contra |
|---|---|---|
| AWS CDK | Usa Python | Gera CloudFormation e esconde parte dos recursos |
| AWS SAM | Simples para Lambda | Menos conveniente para rede e banco |
| Console | Rápido | Não é repetível |

## Consequências
- O plano mostra a mudança antes de aplicar.
- O estado precisa ser guardado e protegido.

**Custo de voltar atrás:** médio.
