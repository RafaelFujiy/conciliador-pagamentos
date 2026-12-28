# Conciliador de Pagamentos

Compara o que a loja vendeu, o que o provedor de pagamento repassou e o que caiu no banco. Quando o dinheiro não bate, mostra **qual venda, qual diferença e por quê**.

> **Status: na fundação.** O projeto e as conferências existem, mas nenhuma regra de negócio foi escrita. As metas de desempenho são objetivos, não resultados.

## O problema

Uma loja faz três vendas, com taxa de contrato de 5%:

| Venda | Valor | Taxa certa | Taxa cobrada |
|---|---|---|---|
| 1 | 50,00 | 2,50 | 2,50 |
| 2 | 80,00 | 4,00 | **8,00** |
| 3 | 120,00 | 6,00 | 6,00 |

O provedor informa um repasse de 233,50, e o banco recebe 233,50. Olhando só para o banco, está tudo certo. O conciliador aponta que a venda 2 pagou 4,00 de taxa a mais.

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

## Desenvolvimento

Precisa do [uv](https://docs.astral.sh/uv/getting-started/installation/), que instala o Python 3.14 e as ferramentas nas versões travadas.

```sh
uv sync
uv run pre-commit install
uv run python tools/check.py
```

O último comando confere formato, estilo, tipos, fronteiras, testes e segredos. Os testes de integração precisam do Docker ativo e abrem os próprios contêineres. No Windows, clone em um caminho curto, como `C:\dev`.

### Ambiente local

Com o Docker ativo, um comando sobe o PostgreSQL, o Moto (dublê do S3 e da SQS), o bucket, as filas e o processo que lê a fila:

```sh
uv run python tools/up.py
```

Na primeira vez, ele cria o `.env` a partir do `.env.example`. Em outro terminal, envie um arquivo; a chave aparece no log do processo (no PowerShell, use `curl.exe`):

```sh
curl -T README.md http://127.0.0.1:5005/conciliador-inbox/inbox/orders/2027-01-15/v1.csv
```

`Ctrl+C` para o processo. `docker compose down --volumes` apaga os contêineres e os dados.

## Dados

Todos os dados são sintéticos. O repositório não contém informação de empresas, clientes ou transações reais.

## Licença

[MIT](LICENSE)
