# 10 · Backlog

Visão geral da ordem e das dependências. Tamanho P ou M: até 3 dias. Todos os cards estão **a fazer**, exceto quando indicado.

O card completo, com história, regras, critérios em Dado/Quando/Então e plano de testes, fica no quadro do projeto. O PR copia os critérios e mostra a prova de cada um. O formato está em [Como trabalhar](como-trabalhar.md#2-o-card).

## Épico 0 · Decisões

| Card | Pronto quando | Tam. | Depende |
|---|---|---|---|
| 0.1 Desenho e ADRs | Documentação publicada | M | **Feito** |
| 0.2 Revisão do autor | Cada ADR revisado e confirmado pelo autor | P | 0.1 |

## Épico 1 · Fundação

| Card | Pronto quando | Tam. | Depende |
|---|---|---|---|
| 1.1 Projeto, ferramentas e fronteiras | Um comando confere tudo; import proibido quebra o build | P | 0.1 |
| 1.2 CI | Lint, tipos, testes e varredura de segredos rodam em todo PR e bloqueiam o merge na `dev` e na `main` | P | 1.1 |
| 1.3 Ambiente local | Um comando sobe tudo em uma máquina limpa; arquivo no S3 local chega à função | M | 1.1 |

## Épico 2 · Livro-razão

| Card | Pronto quando | Tam. | Depende |
|---|---|---|---|
| 2.1 Tabelas, gatilhos e permissões | Os casos do experimento 0001 viram testes automáticos | M | 0.2, 1.3 |
| 2.2 Lançar e inverter | Repetir a mesma origem não duplica; o inverso zera o efeito | M | 2.1 |
| 2.3 Testes de propriedade | Ordem e repetição não mudam o saldo | M | 2.2 |

## Épico 3 · Entrada

| Card | Pronto quando | Tam. | Depende |
|---|---|---|---|
| 3.1 Webhook até o razão | As quatro situações da página 02 têm teste | M | 2.2 |
| 3.2 Importar pedidos | Linha inválida rejeita tudo e informa linha e motivo | M | 1.3 |
| 3.3 Importar repasses e extrato | Total diferente da soma é recusado; taxa zero não quebra | M | 2.2, 3.2 |
| 3.4 Nova versão de arquivo | v2 antes de v1 e o inverso terminam iguais | M | 3.3 |
| 3.5 Gerador de dados | A mesma semente gera os mesmos dados e respostas | M | 3.3 |

## Épico 4 · Conciliação

| Card | Pronto quando | Tam. | Depende |
|---|---|---|---|
| 4.1 Dias úteis e contrato | Prazo que atravessa o Carnaval está certo | P | 1.3 |
| 4.2 Pedido e pagamento | Falta, valor e duplicidade detectados | M | 3.1, 3.2, 4.1 |
| 4.3 Pagamento, estorno e repasse | O exemplo do README aponta a venda 2; estorno parcial não vira duplicidade | M | 3.3, 4.1 |
| 4.4 Repasse e depósito | Dois repasses e um depósito iguais viram `ambiguous`; repasse negativo passa ao seguinte | M | 3.3, 4.1 |
| 4.5 Rodada e ciclo da divergência | Trava, isolamento e todas as transições da página 03 têm teste | M | 4.2, 4.3, 4.4 |
| 4.6 Comandos e relatório | O relatório é refeito a partir da rodada | M | 4.5 |

## Épico 5 · AWS

| Card | Pronto quando | Tam. | Depende |
|---|---|---|---|
| 5.1 Conta segura | MFA ativo, nenhuma chave fixa, alerta de gasto testado | P | 4.6 |
| 5.2 Teste isolado (L1 a L4) | Cada lacuna tem resposta registrada em um experimento | M | 5.1 |
| 5.3 Terraform | Criar e destruir por comando, sem recurso cobrado sobrando | M | 5.2 |
| 5.4 Deploy pelo GitHub | Merge na `main` publica sem chave fixa; migração com erro interrompe | M | 5.3, 1.2 |
| 5.5 Métricas e alarmes | Cada alarme foi disparado de propósito uma vez | M | 5.4 |

## Épico 6 · Provas

| Card | Pronto quando | Tam. | Depende |
|---|---|---|---|
| 6.1 Falha e carga na AWS | Resultados publicados, inclusive metas não atingidas | M | 3.5, 5.5 |
| 6.2 Custo medido | Custo por mil vendas, com o cálculo aberto | P | 6.1 |
| 6.3 README final e vídeo | Uma pessoa de fora explica o problema depois de ler | M | 6.1 |

A conta da AWS só é criada no card 5.1, porque o plano gratuito tem prazo.
