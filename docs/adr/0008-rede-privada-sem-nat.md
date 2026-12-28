# ADR 0008 — Rede privada sem NAT

- **Status:** aceito
- **Data:** 2026-12-28

## Contexto
O RDS fica em sub-rede privada, e as funções que o acessam também. O NAT daria saída para a internet, mas custa mais por mês que o banco micro.

## Decisão
Sem NAT e sem endpoint pago. O S3 usa endpoint de gateway, sem custo adicional. O login no banco usa IAM. Só `receber` fica fora da VPC, sem acesso ao banco.

## Alternativas

| Opção | A favor | Contra |
|---|---|---|
| NAT Gateway | Saída livre | Custo fixo mensal alto para o projeto |
| Endpoints de interface | Acesso privado aos serviços | Cobrança por hora, por zona |
| RDS público | Dispensa a VPC nas funções | Expõe o banco |

## Consequências
- Funções privadas não chamam SQS, Parameter Store nem internet.
- **Ainda não provado na AWS.** Depende da lacuna L1, testada antes do restante da infraestrutura.

**Custo de voltar atrás:** baixo. Um endpoint pode ser incluído se o teste falhar.
