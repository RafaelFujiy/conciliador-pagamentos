# 05 · Contratos

Os contratos serão modelos Pydantic em um único pacote. Campo desconhecido é recusado, exceto no aviso do S3, cujo formato é da AWS e pode crescer. Valor é texto decimal com ponto e **no máximo duas casas**.

## Webhook

`POST /webhooks/{provider}`

| Cabeçalho | Conteúdo |
|---|---|
| `Webhook-Timestamp` | Segundos desde 1970, em UTC |
| `Webhook-Signature` | HMAC-SHA256, em hexadecimal, de `{timestamp}.{corpo em bytes}` |

```json
{
  "id": "evt_001",
  "type": "payment.approved",
  "occurred_at": "2027-01-15T14:30:00Z",
  "data": { "payment_ref": "pay_001", "order_ref": "order_001", "amount": "80.00" }
}
```

No estorno, `type` é `payment.refunded` e `data` traz `refund_ref`, `payment_ref` e `amount`.

| Resposta | Quando |
|---|---|
| `202` | Evento guardado na fila |
| `401` | Assinatura ou horário inválido, com a mesma mensagem para os dois |
| `413` | Corpo acima de 64 KB |
| `503` | A fila não aceitou; envie de novo |

Erros seguem `application/problem+json`. O conteúdo é validado em `processar`: evento com formato inválido é guardado como rejeitado, com motivo.

## Arquivos

CSV em UTF-8, separado por vírgula, com cabeçalho exato. Datas em `AAAA-MM-DD`. Limite de 5 MB e 20 mil linhas.

| Arquivo | Colunas |
|---|---|
| `orders` | `order_ref`, `order_date`, `amount` |
| `payouts` | `payout_ref`, `payout_date`, `payout_total`, `line_type`, `line_ref`, `gross`, `fee`, `net` |
| `bank` | `bank_ref`, `date`, `amount`, `payout_ref` (opcional) |

Em `payouts`:
- `line_type` é `sale`, `refund` ou `carry_over`;
- `line_ref` é a referência do pagamento, do estorno ou do repasse de origem;
- `gross` é negativo em `refund` e `carry_over`, e `net` = `gross` − `fee`;
- a soma de `net` precisa ser igual a `payout_total`. Senão, o arquivo é rejeitado.

## Comandos

| Comando | Repetir é seguro? |
|---|---|
| `conciliador reconcile [--as-of DATA]` | Sim. Com outra rodada em curso, avisa e termina com erro |
| `conciliador report RODADA` | Sim |
| `conciliador discrepancies list` | Leitura |
| `conciliador discrepancies resolve ID --reason TEXTO` | Sim |
