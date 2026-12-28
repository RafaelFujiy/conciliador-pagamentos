# Razonete

**Conciliador de pagamentos com livro-razão.** Compara o que a loja vendeu, o que o provedor de pagamento repassou e o que caiu no banco. Quando o dinheiro não bate, mostra **qual venda, qual diferença e por quê**.

> **Status: em desenho.** Ainda não há código. Este repositório contém o desenho, as decisões e o backlog. As metas de desempenho são objetivos, não resultados.

O nome vem do *razonete*, o quadro em forma de T que a contabilidade usa para mostrar débitos e créditos de uma conta.

## O problema

Uma loja faz três vendas, com taxa de contrato de 5%:

| Venda | Valor | Taxa certa | Taxa cobrada |
|---|---|---|---|
| 1 | 50,00 | 2,50 | 2,50 |
| 2 | 80,00 | 4,00 | **8,00** |
| 3 | 120,00 | 6,00 | 6,00 |

O provedor informa um repasse de 233,50, e o banco recebe 233,50. Olhando só para o banco, está tudo certo. O Razonete aponta que a venda 2 pagou 4,00 de taxa a mais.

## Como vai funcionar

```mermaid
flowchart LR
  P[Provedor] -->|webhook assinado| F[Filas SQS]
  A[Arquivos: pedidos, repasses, extrato] --> F
  F --> W[Processamento em Python]
  W --> R[(Livro-razão em PostgreSQL)]
  R --> C[Conciliação diária]
  C --> D[Divergências e relatório]
```

- **Livro-razão de partidas dobradas**, só de inclusão. O próprio banco recusa lançamento que não fecha em zero.
- **Entrada idempotente:** evento repetido, fora de ordem ou reentregue não altera o saldo.
- **Sem adivinhação:** depósito com mais de um repasse possível vira caso ambíguo.
- **AWS sem servidor:** API Gateway, Lambda, SQS, S3 e RDS, com Terraform.

## Documentação

Comece pelo [problema e escopo](docs/01-problema-e-escopo.md). O [índice](docs/README.md) lista todas as páginas, os [ADRs](docs/adr/README.md) e o [backlog](docs/10-backlog.md).

## Dados

Todos os dados são sintéticos. O repositório não contém informação de empresas, clientes ou transações reais.

## Uso de IA

O projeto é desenvolvido com apoio do Claude Code, inclusive nesta documentação. As decisões são do autor.

## Licença

[MIT](LICENSE)
