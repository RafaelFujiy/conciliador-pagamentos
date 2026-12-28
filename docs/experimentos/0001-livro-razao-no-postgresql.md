# Experimento 0001 · Livro-razão no PostgreSQL

- **Data:** 2026-12-28
- **Ambiente:** `postgres:18.6-alpine`, em Docker, em um notebook com Windows
- **Pergunta:** o banco consegue garantir sozinho as regras do razão?

## Resultado

| Tentativa, com o usuário da aplicação | O que aconteceu |
|---|---|
| Lançamento que fecha em zero | Aceito |
| Débito 50,00 e crédito 49,99 | Recusado ao confirmar a transação |
| Lançamento sem linhas | Recusado ao confirmar a transação |
| Mesma origem duas vezes, inclusive ao mesmo tempo | Uma gravada, a outra recusada |
| `UPDATE`, `DELETE`, `TRUNCATE`, desligar gatilho | Permissão negada |
| `uuidv7()` | Nativo |

## O que mudou no desenho

**1. Lançamento antigo aceitava linhas novas.** Duas linhas balanceadas entravam em um lançamento já confirmado. A soma continuava zero, mas o histórico mudava. A correção guarda a transação de origem no lançamento e recusa linhas de outra. Repetido o teste, a inclusão foi recusada, e a aplicação não conseguiu falsificar esse campo.

**2. Faltava um índice.** Tempo para confirmar uma transação com 20 mil lançamentos:

| Gatilho de soma em | Sem índice em `entry_id` | Com índice |
|---|---|---|
| Lançamento | 49,5 s | 1,2 s |
| Lançamento e linhas | 139,5 s | 3,0 s |

O índice é o que mais pesa. O gatilho de soma fica só no lançamento: como linha nova em lançamento antigo é recusada, conferir de novo em cada linha não acrescenta garantia.

**3. Arredondamento silencioso.** Inserir `10.005` em `numeric(14,2)` gravou `10.01`, sem erro. A terceira casa precisa ser recusada antes de chegar ao banco.

**4. A trava vem antes da transação.** Em `REPEATABLE READ`, a segunda rodada que esperou a trava **dentro** da transação não viu o que a primeira gravou. Com a trava obtida **antes** do `BEGIN`, viu.

## Trecho testado

```sql
create function check_balanced() returns trigger
language plpgsql security definer set search_path = public, pg_temp as $$
declare
  debits numeric;
  credits numeric;
  line_count int;
begin
  select coalesce(sum(amount) filter (where side = 'debit'), 0),
         coalesce(sum(amount) filter (where side = 'credit'), 0),
         count(*)
    into debits, credits, line_count
    from journal_lines
   where entry_id = new.id;

  if line_count < 2 or debits <> credits then
    raise exception 'unbalanced' using errcode = '23514';
  end if;
  return null;
end $$;

create constraint trigger journal_entry_is_balanced
  after insert on journal_entries
  deferrable initially deferred
  for each row execute function check_balanced();
```

## Limites
Os tempos são de uma execução em um computador pessoal e servem para comparar as opções, não para prever o RDS. O experimento foi manual; o card 2.1 o transforma em testes automáticos.
