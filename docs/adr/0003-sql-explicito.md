# ADR 0003 — SQL explícito com psycopg e migrações com Alembic

- **Status:** aceito
- **Data:** 2026-12-28

## Contexto
Gatilhos, travas, isolamento e consultas de conciliação são o centro do projeto.

## Decisão
SQL parametrizado nos repositórios, com psycopg 3. Alembic controla a ordem das migrações, escritas em SQL.

## Alternativas

| Opção | A favor | Contra |
|---|---|---|
| ORM completo | Menos código repetido | Esconde o SQL que mais importa aqui |
| SQLAlchemy Core | Consultas componíveis | Mais uma camada para aprender e explicar |

## Consequências
- O SQL revisado é o SQL executado.
- O mapeamento das linhas é manual.

**Custo de voltar atrás:** médio. O SQL fica restrito aos repositórios.
