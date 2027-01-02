# 04 · Dados e módulos

## Livro-razão

Em cada lançamento, a soma dos débitos é igual à soma dos créditos.

| Conta | Tipo | Representa |
|---|---|---|
| `provider_receivable` | Ativo | O que o provedor deve à loja. Saldo negativo é o que a loja deve ao provedor |
| `bank` | Ativo | O que entrou no banco vindo do provedor |
| `sales` | Receita | Vendas brutas |
| `refunds` | Redução da receita | Estornos |
| `fees` | Despesa | Taxas do provedor |

| Fato | Débito | Crédito | Origem |
|---|---|---|---|
| Venda | `provider_receivable` | `sales` | Webhook |
| Estorno | `refunds` | `provider_receivable` | Webhook |
| Taxa, se maior que zero | `fees` | `provider_receivable` | Arquivo de repasses |
| Depósito | `bank` | `provider_receivable` | Extrato |

A linha `carry_over` não gera lançamento: o valor já está no saldo.

O razão guarda **fatos informados**. O que deveria ter acontecido fica na conciliação. O saldo é sempre a soma das linhas.

**Conferência:** `provider_receivable` = pagamentos − estornos − taxas − depósitos, considerando as versões vigentes.

### Garantias no banco
- Um gatilho adiado confere, no fim da transação, se o lançamento tem ao menos duas linhas e fecha em zero.
- Outro gatilho recusa linha nova em lançamento de transação anterior.
- O usuário da aplicação não é dono das tabelas e não tem `UPDATE`, `DELETE` nem `TRUNCATE` no razão.

As três foram testadas no PostgreSQL 18: [experimento 0001](experimentos/0001-livro-razao-no-postgresql.md).

## Módulos

| Módulo | Casos de uso | Tabelas que possui | Usa |
|---|---|---|---|
| `ingestion` | Receber evento, importar arquivo | `provider_events`, `import_files` | `records`, `ledger` |
| `records` | Registrar os fatos dos três lados | `orders`, `payments`, `refunds`, `payouts`, `payout_lines`, `bank_transactions` | nenhum |
| `ledger` | Lançar, inverter, consultar saldo | `accounts`, `journal_entries`, `journal_lines` | nenhum |
| `reconciliation` | Conciliar, resolver, gerar relatório | `provider_terms`, `runs`, `run_findings`, `discrepancies` | Visões de `records`, saldo de `ledger` |

Cada módulo expõe somente o que está no seu `__init__.py`. O `import-linter` quebra o build se a fronteira for violada. As visões de `records` mostram apenas a versão vigente e são o contrato de leitura da conciliação.

## Restrições

| Tabela | Regra |
|---|---|
| `provider_events` | `unique (provider, provider_event_id)` |
| `payments`, `refunds` | `unique (provider, provider_ref)` |
| `import_files` | `unique (kind, reference_date, version)` entre os aceitos; guarda SHA-256, situação e motivo da rejeição. A mesma rejeição é guardada uma vez |
| `orders`, `payouts`, `bank_transactions` | Referência de negócio única entre as linhas vigentes. Repetida em outra data, o arquivo é rejeitado |
| `payout_lines` | `unique (file_id, line_number)`. A referência repetida é guardada, porque duplicidade é algo a detectar |
| `journal_entries` | `unique (source_type, source_id, kind)`, com `kind` igual a `post` ou `reversal` |
| `journal_lines` | Valor maior que zero, lado `debit` ou `credit`, **índice em `entry_id`** |
| `provider_terms` | `unique (provider, valid_from)`; percentual de 0 a 100 e prazo que não é negativo |
| `discrepancies` | `unique (stage, kind, subject_ref) where status = 'open'` |

Existem hoje `import_files`, `orders` e `provider_terms`; cada card cria as suas. Em `orders`, a referência é única na tabela inteira, porque só há uma versão por data até o card 3.4.

## Migrações
Para criar uma, rode `uv run alembic revision --rev-id 0003 -m "resumo"`, trocando `0003` pelo próximo número livre, e escreva o SQL no arquivo que aparece em `migrations/versions`. `uv run python tools/up.py` e os testes de integração aplicam as pendentes. Não há `downgrade`: voltar atrás é publicar o pacote anterior, com a tabela nova.

Até o card 2.1 criar o usuário restrito, o processo local usa o dono das tabelas.

## Tipos
- Chave primária `uuid` v7, gerada pelo banco.
- Dinheiro em `numeric(14,2)`. O PostgreSQL **arredonda em silêncio** a terceira casa, por isso o contrato recusa antes.
- Percentual da taxa em `numeric`, sem casas fixas, para não perder a terceira casa.
- Instante em `timestamptz`, em UTC. Data sem hora, como a do extrato, em `date`.

## Dicionário

| Código | Negócio | Significado |
|---|---|---|
| `payout` | Repasse | Lote que o provedor diz ter pago |
| `payout_line` | Linha de repasse | Venda, estorno ou saldo anterior dentro do lote |
| `bank_transaction` | Depósito | O que o banco diz que recebeu |
| `journal_entry` | Lançamento | Um fato contábil, com duas ou mais linhas |
| `provider_terms` | Contrato | Taxa e prazo de repasse vigentes |
| `run` | Rodada | Uma execução da conciliação, com data de corte |
| `finding` | Achado | Diferença vista em uma rodada |
| `discrepancy` | Divergência | Achado acompanhado até ser fechado ou resolvido |
