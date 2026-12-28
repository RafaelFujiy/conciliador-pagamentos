# 01 · Problema e escopo

Uma loja vende, o provedor de pagamento desconta a taxa e o banco recebe um depósito que soma várias vendas. Quando o valor não bate, alguém precisa achar a venda com problema.

| Pergunta | Resposta |
|---|---|
| Quem usa | A pessoa do financeiro de uma loja pequena |
| O que precisa ser verdade no fim | Todo depósito é explicado pelas vendas, ou existe uma divergência aberta que diz o que falta |
| O que é sensível | Dados financeiros. O projeto usa somente dados sintéticos, sem nome, CPF ou cartão |
| O que custa dinheiro | Principalmente o banco gerenciado na AWS |

## Dentro da versão 1
- Um provedor fictício, uma loja, uma conta bancária, somente em real.
- Webhook de pagamento e de estorno, total ou parcial.
- Três arquivos: pedidos, repasses do provedor e extrato do banco.
- Livro-razão de partidas dobradas, só de inclusão.
- Conciliação diária e sob demanda, com cinco tipos de divergência.
- Relatório e resolução de divergência com motivo.
- Infraestrutura como código, testes de falha, métricas, alarmes e custo medido.

## Fora da versão 1

| Item | Por quê |
|---|---|
| Tela, login e várias empresas | Aumentam o escopo sem tocar no problema central |
| Integração com provedor ou banco real | Exige contas e dados reais |
| Kubernetes, Kafka e microsserviços | O volume não justifica |
| Inteligência artificial | A conciliação precisa ser determinística e auditável |
| Várias moedas, chargeback, parcelamento e antecipação | Regras novas; ficam para depois do núcleo provado |

## Simplificações declaradas
- O extrato traz **somente créditos do provedor**. Aporte, tarifa bancária e outros movimentos não entram na conta `provider_receivable`.
- O webhook já traz os valores. Muitos provedores reais enviam só um identificador, que precisa ser consultado depois.
- O provedor **não devolve a taxa** no estorno.
- Os dados e os erros são gerados pelo próprio projeto. Achar erros plantados prova consistência, não desempenho com dados reais.
