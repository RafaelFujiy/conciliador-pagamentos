# 08 · Infra, testes e metas

## Ambientes

| Ambiente | Como roda |
|---|---|
| Local | Docker Compose com PostgreSQL 18 e Moto (S3 e SQS). Um processo lê a fila e chama a mesma função usada na AWS, incluindo a resposta parcial de lote, que o Moto não reproduz |
| CI | O mesmo compose, aberto e destruído pelos próprios testes. As migrações rodam uma vez, e cada teste recebe uma cópia do banco |
| Demonstração | AWS, criada e destruída por comando |

`uv run python tools/up.py` sobe o ambiente local e aplica as migrações. O código é o mesmo da AWS, e só a configuração muda. Três diferenças ficam no processo local:
- O bucket e as filas são criados por ele. Na AWS, pelo Terraform.
- A mensagem que falha volta em 30 s, e não em 360 s, para a fila de mortas ser vista em minutos.
- O Moto guarda tudo em memória: parar o contêiner esvazia o S3 e as filas.

Não há homologação nem produção permanente, porque o projeto não tem usuários.

## Terraform e deploy
- `base`: estado, OIDC e alerta de gasto. Permanece.
- `demo`: todo o resto. Pode ser destruída.

Deploy, a partir da `main`: testes → pacote identificado pelo commit → migração por `operar` → atualização das outras funções → teste de fumaça. Se a migração falhar, para. Voltar atrás é publicar o pacote anterior, por isso toda migração funciona com a versão anterior do código.

Sem dados reais, o banco é recriado por migração e carga sintética. Uso real exigiria backup com restauração testada.

## Custo estimado
Ligado o mês inteiro, na Virgínia, sem impostos. **Estimativa a confirmar na conta.**

| Item | US$ por mês |
|---|---|
| Lambda, SQS, S3 e API Gateway | 0 a 3 |
| RDS PostgreSQL micro, 20 GB | cerca de 14 |
| NAT e balanceador | 0, não são usados |

O alerta de orçamento avisa, mas não interrompe o gasto.

## Observabilidade
Logs em JSON, com o mesmo `correlation_id` do webhook ao lançamento. As métricas saem pelo próprio log (EMF).

| Alarme | O que fazer |
|---|---|
| Mensagem na fila de mortas | Ler o motivo, corrigir e reenviar |
| Mensagem mais antiga com mais de 15 minutos | Conferir erros e conexão com o banco |
| Conciliação diária não terminou | Ver a rodada e executar de novo |
| Saldo do razão diferente dos registros | Parar e investigar: é defeito do sistema |

## Testes

| Nível | O que prova |
|---|---|
| Propriedade | Eventos e versões de arquivo em qualquer ordem, com repetição, terminam no mesmo saldo e com soma zero |
| Caso de uso | Cada etapa e tipo de divergência, com PostgreSQL real |
| Integração | Assinatura, fila e arquivo |
| Falha | Processo morto entre gravar e confirmar, banco fora, importação durante a conciliação |
| Carga | As metas abaixo, na AWS |

O gerador de dados fica em pacote separado e não importa o sistema.

## Metas
Volume de projeto: 10 mil vendas por dia. Nenhuma foi medida ainda.

| Meta | Como medir |
|---|---|
| Webhook com p95 abaixo de 500 ms | 50 eventos por segundo durante 10 minutos, com partidas a frio informadas |
| Arquivo de 10 mil linhas em até 30 s | Importação na AWS |
| Nenhum evento perdido ou lançado em dobro | Derrubar a função durante a carga e comparar os totais |
| Todo erro plantado encontrado, nenhum falso | Conjunto com respostas conhecidas |
