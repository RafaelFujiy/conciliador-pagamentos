# 02 · Arquitetura e fluxos

Um monólito modular em Python, publicado como um pacote único com quatro pontos de entrada.

```mermaid
flowchart LR
  P[Provedor fictício] -->|webhook assinado| G[API Gateway]
  G --> R[Lambda: receber]
  R --> Q1[SQS: eventos]
  U[Operador] -->|arquivo| S[S3: entrada]
  S --> Q2[SQS: arquivos]
  Q1 --> W[Lambda: processar]
  Q2 --> W
  Q1 -.5 falhas.-> D[Filas de mortas]
  Q2 -.5 falhas.-> D
  W --> B[(PostgreSQL)]
  W -->|lê o arquivo| S
  E[EventBridge Scheduler] --> C[Lambda: conciliar]
  C --> B
  C --> O[S3: relatórios]
  A[CLI] --> X[Lambda: operar]
  X --> B
```

| Função | Faz | Rede |
|---|---|---|
| `receber` | Confere tamanho e assinatura, publica na fila e só então responde `202` | Fora da VPC, sem acesso ao banco |
| `processar` | Grava o evento ou importa o arquivo e lança no livro-razão | Sub-rede privada |
| `conciliar` | Compara os lados, atualiza divergências e grava o relatório | Sub-rede privada |
| `operar` | Migra o banco, concilia sob demanda, lista e resolve divergências | Sub-rede privada, chamada somente por IAM |

Reenviar mensagens da fila de mortas é feito pela AWS CLI, fora da VPC. As funções privadas não têm saída para a internet ([ADR 0008](adr/0008-rede-privada-sem-nat.md)).

## Webhook
1. O provedor envia o evento com horário e assinatura HMAC-SHA256.
2. `receber` obtém os bytes do corpo, decodificando se o API Gateway marcou `isBase64Encoded`.
3. Recusa corpo acima de 64 KB (`413`), assinatura errada ou horário fora da janela de 5 minutos (`401`).
4. Publica na fila. Se falhar, responde `503`, e o provedor reenvia com nova assinatura.
5. `processar` grava o evento, o registro e o lançamento em **uma transação**.

| Situação | O que acontece |
|---|---|
| Mesmo id de evento | Ignorado e confirmado na fila |
| Outro id de evento, mesmo pagamento, mesmo conteúdo | Conta como repetido |
| Outro id de evento, mesmo pagamento, conteúdo diferente | Rejeitado, com motivo |
| Estorno antes do pagamento | Gravado e lançado: a soma do razão não depende da ordem |

## Arquivo
O nome diz o tipo, a data e a versão: `inbox/payouts/2027-01-15/v1.csv`.

1. O S3 avisa a fila. `processar` decodifica a chave do objeto e ignora a mensagem de teste do S3.
2. Lê o arquivo e valida **todas** as linhas. Uma linha inválida rejeita o arquivo inteiro, com o número da linha e o motivo.
3. Abre a transação e obtém uma trava por tipo e data, que dura até o fim dela. Só então olha a versão vigente. Ler e validar antes deixa a trava curta e o S3 fora da transação.
4. Grava tudo na mesma transação.

| Versão recebida | O que acontece |
|---|---|
| Maior que a vigente | Substitui a vigente |
| Menor que a vigente | Ignorada |
| Igual à vigente, mesmo SHA-256 | Repetição, ignorada |
| Igual à vigente, conteúdo diferente | Rejeitada: é preciso uma versão nova |

Arquivo rejeitado não ocupa a versão e pode ser reenviado. Arquivo só com cabeçalho é válido e significa dia sem movimento.

**Substituir** inverte todos os lançamentos da versão anterior e lança todos os da nova. Comparar linha a linha parece econômico, mas exige adivinhar qual linha virou qual.

## Conciliação
1. Tenta obter a trava **antes** de abrir a transação. Se outra rodada estiver em curso, devolve `busy`.
2. Abre a transação em `REPEATABLE READ`: uma importação simultânea aparece inteira ou não aparece.
3. Registra a rodada com a **data de corte**.
4. Compara as três etapas e guarda o resultado da rodada.
5. Atualiza as divergências conforme as [regras](03-regras-da-conciliacao.md).
6. Confere se o saldo do razão é igual ao calculado pelos registros. Diferença aqui é defeito do sistema, e gera alarme.
7. Depois de confirmar a transação, grava o relatório no S3. Se isso falhar, o relatório pode ser refeito pela rodada.

Mesmos dados e mesma data de corte produzem o mesmo resultado.
