# ADR 0007 — Sem outbox na versão 1

- **Status:** aceito
- **Data:** 2026-12-28

## Contexto
O outbox evita perder uma mensagem quando o sistema grava no banco e publica em fila na mesma operação.

## Decisão
Não usar outbox enquanto nenhuma operação publicar depois de gravar. A conciliação lê o banco no horário marcado.

## Alternativas

| Opção | A favor | Contra |
|---|---|---|
| Outbox desde o início | Pronto para avisos futuros | Tabela, publicador e testes sem uso |
| Publicar direto depois de gravar | Simples | Perde mensagem se cair no meio |

## Consequências
- Menos peças.
- **Gatilho de revisão:** qualquer aviso externo, como e-mail de divergência, torna o outbox obrigatório.

**Custo de voltar atrás:** baixo. Seria uma inclusão, não uma troca.
