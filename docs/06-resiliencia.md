# 06 · Resiliência

Nenhum evento se perde e nada é lançado duas vezes.

| Falha | O que acontece |
|---|---|
| Mensagem entregue duas vezes | A restrição única impede o segundo lançamento |
| Função morre depois de gravar e antes de confirmar | A fila reentrega, e a repetição não tem efeito |
| Função morre no meio de um arquivo | A transação é desfeita, e a reentrega recomeça |
| Banco ou S3 fora, ou arquivo apagado antes da leitura | A mensagem volta à fila; após 5 tentativas, vai para a fila de mortas |
| Conteúdo inválido | Guardado como rejeitado, com motivo, sem nova tentativa |
| Uma mensagem ruim no lote | Somente ela volta |
| Dois arquivos do mesmo tipo e data ao mesmo tempo | O segundo espera a trava e só então olha a versão vigente |
| Duas conciliações juntas | A segunda devolve `busy` |
| Função morre depois de conciliar e antes do relatório | O relatório é refeito a partir da rodada |

| Parâmetro | `eventos` | `arquivos` |
|---|---|---|
| Mensagens por lote | 10 | 1 |
| Concorrência máxima do gatilho | 5 | 2 |
| Tempo máximo da função | 60 s | 60 s |
| Invisibilidade da mensagem | 360 s | 360 s |
| Tentativas | 5 | 5 |
| Retenção: fila / mortas | 4 / 14 dias | 4 / 14 dias |

- **Uma camada repete.** Em `processar`, é a fila. O código não tem outra repetição interna.
- **Resposta parcial de lote** precisa ser ligada no gatilho (`ReportBatchItemFailures`). Sem isso, um erro devolve o lote inteiro.
- **`conciliar`** tem tempo máximo de 120 s. A invocação assíncrona do Lambda repete por padrão; aqui ela é configurada com zero repetições. Rodada que não termina gera alarme.
- **Concorrência** é limitada no gatilho, e não por reserva: conta nova da AWS pode não permitir reserva.

Não há outbox na versão 1, porque nenhuma operação grava no banco e publica em fila ([ADR 0007](adr/0007-sem-outbox-na-versao-1.md)).
