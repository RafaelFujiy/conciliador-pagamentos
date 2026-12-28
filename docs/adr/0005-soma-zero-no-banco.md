# ADR 0005 — Soma zero garantida pelo banco

- **Status:** aceito
- **Data:** 2026-12-28

## Contexto
Um lançamento desbalanceado invalida todo o razão. Um erro no Python não pode causar isso.

## Decisão
Gatilho adiado confere cada lançamento no fim da transação. Outro gatilho recusa linhas novas em lançamento já fechado. A aplicação só pode inserir.

## Alternativas

| Opção | A favor | Contra |
|---|---|---|
| Validar só no Python | Código mais simples | Script ou defeito pode gravar errado |
| Débito e crédito na mesma linha | Balanceado por construção | Não representa lançamento com três contas |

## Consequências
- A regra vale para qualquer programa que use o usuário da aplicação.
- O índice em `journal_lines.entry_id` é obrigatório: no teste com 20 mil lançamentos, a confirmação caiu de 49,5 s para 1,2 s.
- O dono das tabelas ainda pode desligar os gatilhos, por isso a aplicação não é dona.

**Custo de voltar atrás:** baixo no código, mas perde-se a garantia. Evidência: [experimento 0001](../experimentos/0001-livro-razao-no-postgresql.md).
