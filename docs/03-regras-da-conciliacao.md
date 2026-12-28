# 03 · Regras da conciliação

## Etapas

| Etapa | Compara | Data prevista |
|---|---|---|
| `order_payment` | Pedido e pagamento, pela referência do pedido | Data do registro que existe |
| `payment_payout` | Pagamento ou estorno e linha de repasse, pelo tipo e pela referência | Data do fato mais o prazo de repasse do contrato |
| `payout_deposit` | Repasse e depósito no banco | Data do repasse |

## Tipos

| Tipo | Quando abre |
|---|---|
| `missing` | Um lado existe e o outro não apareceu até a data prevista mais 2 dias úteis |
| `amount_mismatch` | Os dois lados existem com valores diferentes |
| `fee_mismatch` | A taxa cobrada difere da taxa do contrato |
| `duplicate` | Mais de um pagamento para o mesmo pedido, ou mais de uma linha de repasse com o mesmo tipo e a mesma referência |
| `ambiguous` | Não há um par único entre repasse e depósito |

Venda e estorno parcial do mesmo pedido são linhas de tipos diferentes. Isso não é duplicidade.

## Valores
- **Tolerância zero.** Um centavo de diferença aparece.
- **Taxa** calculada por venda, com o contrato vigente na data da venda em São Paulo, arredondada para centavos, meio para cima.
- **Taxa zero** é válida: venda de 0,05 a 5% resulta em 0,00.
- **Contrato** guarda percentual, prazo de repasse e início da vigência.

## Repasse e depósito
1. Com referência: soma todos os depósitos que citam o repasse e compara o total.
2. Sem referência: procura valor igual, da data do repasse até 2 dias úteis depois. Só casa se o repasse tiver **um** depósito possível e esse depósito tiver **um** repasse possível.
3. Fora disso, abre `ambiguous` para os envolvidos, sem abrir também `missing`.

*Exemplo:* dois repasses de 95,00 sem referência e um depósito de 95,00. Casar o depósito com os dois esconderia 95,00 que faltam.

**Repasse negativo ou zero** não gera depósito. O valor negativo passa ao repasse seguinte em uma linha `carry_over`, que cita o repasse de origem. A linha ausente no prazo é `missing`; com valor diferente, `amount_mismatch`.

| Repasse | Linhas | Total | Depósito |
|---|---|---|---|
| A | venda 10,00 − taxa 0,50; estorno −40,00 | −30,50 | nenhum |
| B | venda 80,00 − taxa 4,00; `carry_over` −30,50 | 45,50 | 45,50 |

## Dias úteis
Segunda a sexta, exceto feriados **bancários** nacionais, no fuso de São Paulo. Carnaval e Corpus Christi contam como feriado bancário. A lista é um arquivo versionado, com a fonte.

## Ciclo da divergência

```mermaid
stateDiagram-v2
  [*] --> open
  open --> open: diferença mudou, atualiza o valor
  open --> closed: dados novos eliminaram a diferença
  open --> resolved: pessoa resolveu, com motivo
  closed --> [*]
  resolved --> [*]
```

- **Identidade:** etapa, tipo e referência de negócio do registro. Não usa o id da linha, porque ele muda quando o arquivo é corrigido.
- Só pode existir uma aberta por identidade.
- **Fechada** que volta a acontecer abre um novo registro.
- **Resolvida** só abre outro registro se a diferença for diferente da última resolvida.
- Resolver registra uma explicação. **Não altera o livro-razão.**
