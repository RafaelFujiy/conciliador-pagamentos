# 07 · Segurança

| Ameaça | Defesa | Como será testada |
|---|---|---|
| Webhook falso | HMAC sobre os bytes do corpo, comparado em tempo constante | Assinatura errada recebe `401`, com corpo normal e em base64 |
| Webhook antigo reenviado | Janela de 5 minutos e id único | Evento repetido não altera o saldo |
| Adulterar o razão | Usuário da aplicação sem `UPDATE`, `DELETE` e `TRUNCATE`, e sem posse das tabelas | Cada comando falha com esse usuário |
| Arquivo hostil | Limites de tamanho e linhas, cabeçalho exato, fórmula de planilha neutralizada no relatório | Conjunto de arquivos hostis |
| Vazamento de credencial | OIDC do GitHub para a AWS, IAM para o banco, segredo do webhook no Parameter Store | Varredura de segredos no CI |
| Permissão ampla | Um papel IAM por função | Revisão do plano do Terraform |
| Terceiro publicar na fila de arquivos | Política que aceita somente o bucket e a conta do projeto | Revisão do plano do Terraform |

- O acesso do GitHub é restrito ao repositório e ao ambiente `demo`. Com ambiente, a identidade não informa a branch; a restrição de branch fica no próprio ambiente do GitHub.
- A conexão com o RDS exige TLS e valida o certificado.
- Logs não registram corpo de webhook, assinatura nem segredo.
