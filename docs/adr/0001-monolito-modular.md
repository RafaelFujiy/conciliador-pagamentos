# ADR 0001 — Monólito modular em Python 3.14

- **Status:** aceito
- **Data:** 2026-12-28

## Contexto
O sistema tem um domínio, um banco e uma pessoa desenvolvendo. Mesmo assim, entrada, registros, razão e conciliação têm regras diferentes e não devem se misturar.

## Decisão
Um pacote único, com quatro módulos e quatro pontos de entrada na AWS. A fronteira entre módulos é verificada no build.

## Alternativas

| Opção | A favor | Contra |
|---|---|---|
| Microsserviços | Publicação independente | Rede, versões e transações distribuídas sem necessidade |
| Projeto sem módulos | Início mais rápido | Regras de dinheiro se espalham |

## Consequências
- As quatro funções são publicadas juntas.
- Todas carregam o pacote inteiro, o que pode aumentar a partida a frio.

**Custo de voltar atrás:** médio. As fronteiras permitem separar um módulo depois.
