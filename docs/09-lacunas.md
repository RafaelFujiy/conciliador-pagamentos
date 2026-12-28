# 09 · Lacunas

O que ainda não está decidido ou provado. Lacuna aberta bloqueia o card indicado.

| Nº | Lacuna | Como resolver | Bloqueia |
|---|---|---|---|
| L1 | A sub-rede privada sem NAT atende tudo? A documentação sustenta gatilho da SQS, S3 e login por IAM. Não encontramos confirmação explícita sobre os logs | Teste isolado: gatilho, S3, login, logs, métricas e memória do banco com IAM | 5.3 |
| L2 | O PostgreSQL 18 pode ser criado em `db.t4g.micro`? Uma tabela da AWS não o lista | Consultar as opções disponíveis na conta. Plano B: PostgreSQL 17, com UUID v7 gerado no Python | 5.3 |
| L3 | Como criar o primeiro usuário do banco com login por IAM, sem deixar senha no Terraform | Decidir no teste da L1 | 5.3 |
| L4 | Região e limite de concorrência de uma conta nova | Conferir na conta | 5.3 e 6.1 |
| L5 | Rastreamento com OpenTelemetry. Exportar pelo código parece exigir endpoint pago | Avaliar depois da versão 1 | Nada |

## Resolvidas no desenho

| Assunto | Decisão |
|---|---|
| Formato dos arquivos | Layout próprio, em [Contratos](05-contratos.md) |
| Dia útil | Calendário bancário nacional, versionado. Quarta-feira de Cinzas e último dia útil do ano contam, pela [Resolução CMN 4.880/2020](03-regras-da-conciliacao.md#dias-úteis) |
| Taxa no estorno | O provedor não devolve |
| `uuidv7()` | Nativo no PostgreSQL 18, testado localmente |
| Moto | Avisa a SQS a partir do S3, inclusive com a mensagem de teste. Confirmado na versão 5.2.7 por `tests/integration`. A resposta parcial de lote é feita pelo processo local |
