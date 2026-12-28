# ADR 0006 — Correção por lançamento inverso, com troca da versão inteira

- **Status:** aceito
- **Data:** 2026-12-28

## Contexto
Provedores e bancos reenviam arquivos corrigidos. O histórico precisa mostrar o que se sabia em cada momento.

## Decisão
O razão nunca é editado. Uma nova versão do arquivo inverte todos os lançamentos da anterior e lança todos os seus. A versão é explícita no nome.

## Alternativas

| Opção | A favor | Contra |
|---|---|---|
| Editar as linhas | Menos dados | Apaga o histórico |
| Corrigir só o que mudou | Menos lançamentos | Remover uma linha desloca as outras, e o par deixa de ser certo |
| Ordem de chegada como versão | Dispensa numerar | A versão antiga pode chegar por último e vencer |

## Consequências
- O resultado final não depende da ordem de chegada das versões.
- Um arquivo corrigido gera até três vezes os lançamentos do original.

**Custo de voltar atrás:** médio.
