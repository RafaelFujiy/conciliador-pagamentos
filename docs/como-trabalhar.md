# Como trabalhar

## Fluxo
1. Escolha um card sem dependência ou lacuna aberta.
2. Crie uma branch curta a partir da `main`: `feat/2.1-tabelas-do-razao`.
3. Escreva o teste da regra, depois o código.
4. Rode as verificações locais.
5. Abra um PR com o que foi verificado e o que não foi.
6. Faça o merge com o CI verde. Atualize o card.

Commits seguem Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`. Sem push direto nem forçado na `main` depois do primeiro commit.

## Pronto significa
- O critério do card foi demonstrado por teste ou comando.
- Regra de dinheiro, repetição e permissão têm teste.
- Nenhuma suposição ficou escondida: virou lacuna ou ADR.
- A documentação descreve o que o código faz.

## Estrutura prevista

```
src/conciliador/
  modules/{ingestion,records,ledger,reconciliation}/
  contracts/      modelos de entrada e saída
  shared/         banco, armazenamento, fila, relógio
  entrypoints/    funções da AWS e CLI
tools/generator/  dados sintéticos
migrations/       SQL versionado
infra/{base,demo}/
tests/
```

Em cada módulo: um arquivo por caso de uso, um repositório com SQL e regras puras separadas quando existirem. Interface só para o que é externo, como armazenamento e fila.
