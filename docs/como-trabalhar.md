# Como trabalhar

Como um card vira código entregue. O **que** construir está no card e nas páginas de desenho. **Como escrever** está em [Padrões de código](padroes-de-codigo.md). Se duas páginas discordarem, vale o ADR; corrija a outra no mesmo PR.

## 1. O caminho de um card

```mermaid
flowchart LR
  C[Card pronto] --> B[Branch a partir da dev]
  B --> T[Teste e código em passos pequenos]
  T --> K[Verificação local]
  K --> P[PR para a dev]
  P --> D[Merge na dev]
  D --> M[PR da dev para a main]
```

1. **Escolha** o próximo card, na ordem do [backlog](10-backlog.md). Dependência ou [lacuna](09-lacunas.md) aberta: não comece.
2. **Leia** o card inteiro e as páginas que ele cita. Dúvida vira pergunta no card antes de virar código.
3. **Crie a branch** e mova o card para *Em andamento*.
4. **Planeje** em passos pequenos e confira o plano contra o "Não pode" do card.
5. **Escreva** o teste do critério, depois o código. Um commit por passo.
6. **Rode a verificação local**, `uv run python tools/check.py`, até ficar verde.
7. **Abra o PR para a `dev`**, com a prova de cada critério, e mova o card para *Em revisão*.
8. **Revise** o próprio diff com a lista da seção 6, corrija e faça o merge. O card vai para *Concluído*.

## 2. O card

Card só com título não começa. Cada um cabe em 1 a 3 dias de trabalho; maior que isso, é dividido antes.

| Parte | Responde |
|---|---|
| História e contexto | Quem precisa, para quê e por que agora |
| Escopo | O que entra e o que fica para outro card |
| Regras de negócio (`RN`) | O que precisa ser sempre verdade |
| Critérios de aceite (`CA`) | **Dado** uma situação, **quando** algo acontece, **então** o resultado é observável |
| Plano de testes (`CT`) | Qual teste prova qual critério |
| Diretrizes e "Não pode" | O que ler e o que quebraria o desenho |
| Decisões em aberto | O que ainda precisa de resposta |

Os critérios cobrem quatro situações quando elas existem: **caminho feliz, borda, falha e proibido**.

*Exemplo:* **Dado** um lançamento já gravado, **quando** a mesma origem é lançada de novo, **então** nenhum lançamento é criado e o saldo não muda.

Mudou o escopo no meio: registre no card o que saiu e crie outro para o que sobrou.

## 3. Branches

| Branch | Para quê | Como recebe mudança |
|---|---|---|
| `dev` (padrão) | Integração do dia a dia | PR de uma branch de card |
| `main` | Versão entregue, a única que vai para a demonstração | PR da `dev`, ao fechar um épico |

- Nome: `<tipo>/<card>-<resumo>`, como `feat/2.1-tabelas-do-razao`. **Um card, uma branch, um PR.**
- Sem push direto nem forçado em `dev` e `main`.
- Correção urgente sai da `main` como `hotfix/<card>-<resumo>`, volta por PR para a `main`, e a `main` é trazida para a `dev`.
- O PR entra com *merge commit*, para preservar os passos.

## 4. Commits

Conventional Commits em português, com o card no fim: `feat(ledger): recusa lançamento sem soma zero (2.1)`.

Tipos: `feat`, `fix`, `test`, `refactor`, `docs`, `ci`, `chore`. Cada commit passa nas verificações. Formatação não se mistura com regra de negócio. Os ganchos do git não são pulados.

## 5. Testes

Teste prova **regra e fluxo**. O nome descreve o comportamento, em português: `test_recusa_arquivo_quando_o_total_difere_da_soma`.

| Tipo | Quando é obrigatório |
|---|---|
| Unitário | Regra pura: taxa, dia útil, transição de estado |
| Integração, com PostgreSQL real | Repositório, restrição, gatilho, permissão e transação |
| Propriedade | Tudo que promete não depender de ordem ou repetição |
| Falha | Todo ponto entre gravar e confirmar |
| Carga | Somente no card 6.1, na AWS |

- Cada teste cria os próprios dados e roda em qualquer ordem.
- O banco de teste é descartável. Confira o endereço antes de escrever nele.
- Defeito corrigido ganha **primeiro** o teste que o reproduz.
- Em regra de dinheiro, **quebre a regra de propósito** e veja o teste falhar. Teste que continua verde não testa nada. Registre no PR.

## 6. PR e revisão

O PR usa o [modelo](../.github/pull_request_template.md): critérios com prova, testes executados, antes e depois, e o que **não** foi verificado. A prova é saída de teste, de comando ou de `EXPLAIN`, sempre com dado sintético.

Antes do merge, releia o diff como se fosse de outra pessoa:

- [ ] A regra está no módulo dono dela?
- [ ] O que acontece se rodar duas vezes? E duas ao mesmo tempo?
- [ ] O que acontece se o processo morrer em cada linha que grava?
- [ ] Algum erro é engolido ou aparece sem contexto?
- [ ] Consulta nova tem índice e foi vista no `EXPLAIN`?
- [ ] Sobrou código, opção ou abstração que nenhum critério pede?

### O que o GitHub confere

| Conferência | Quando roda | O que exige |
|---|---|---|
| **Verificação** | Todo PR, e de novo na `dev` e na `main` depois do merge | `uv run python tools/check.py` verde, o mesmo comando local |
| **Entrega** | PR para a `main`, e de novo a cada edição da descrição | Todas as seções do modelo preenchidas, o número dos cards, ao menos um critério marcado com a prova e nenhum item sem marcar |

- As duas são obrigatórias: vermelha ou ainda rodando, o merge fica bloqueado.
- A Entrega confere se a descrição está completa, não se a prova é verdadeira. Isso é da revisão.
- O nome da conferência está no ruleset do GitHub. Mudou o `name` do job, mude lá também, ou os PRs ficam esperando um nome que não existe mais.
- Ação de terceiro é fixada pelo commit, com a versão em comentário: uma tag pode ser trocada, um commit não.

## 7. O que exige decisão registrada

| Situação | O que fazer |
|---|---|
| Card, ADR ou padrão já responde | Siga |
| Detalhe interno, sem mudar contrato nem comportamento | Decida e siga |
| Muda contrato, tabela ou regra que o card não descreve | Atualize o card e a página antes do código |
| Biblioteca, serviço ou padrão novo, ou escolha cara de desfazer | ADR |
| Falta informação | [Lacuna](09-lacunas.md), nunca suposição silenciosa |
| Cria, altera ou destrói algo na AWS | Confirmação do autor, sempre |

## 8. Pronto significa

- [ ] Todo critério de aceite tem prova
- [ ] Todo teste do plano existe e está verde
- [ ] Verificação local e CI verdes
- [ ] Nenhum segredo, dado real ou suposição escondida
- [ ] Documentação e ADR mudaram no mesmo PR
- [ ] O PR diz o que não foi verificado

Não existe "pronto, mas falta teste". Meta não é resultado.
