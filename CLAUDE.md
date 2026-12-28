# Regras para agentes

Razonete: conciliador de pagamentos em Python, PostgreSQL e AWS. O desenho está em `docs/`; leia a página do assunto antes de mudar código.

## Obrigatório
- Dinheiro em `Decimal` e `numeric(14,2)`. Nunca `float`. Mais de duas casas decimais é entrada inválida, não arredondamento.
- O livro-razão só recebe inclusão. Correção é lançamento inverso.
- Nenhum módulo grava na tabela de outro. A conciliação lê somente as visões publicadas por `records`.
- Todo consumidor é idempotente, com restrição única no banco, na mesma transação do dado.
- SQL parametrizado e somente nos repositórios dos módulos.
- Dados sempre sintéticos. Nada de empresa, cliente ou outro projeto.
- Nenhum segredo no repositório, em log ou em saída de comando.

## Processo
- Um card, uma branch, um PR. Fluxo em `docs/como-trabalhar.md`.
- Lacuna aberta em `docs/09-lacunas.md` bloqueia o card indicado. Não resolva por suposição.
- Decisão cara de desfazer vira ADR, aprovado pelo autor.
- Código e documentação mudam no mesmo PR.
- Não descreva como pronto o que não foi executado. Meta não é resultado.
- Criar, alterar ou destruir recurso na AWS exige confirmação do autor.

## Idioma
Documentação em português. Código, banco e contratos em inglês. Termos no dicionário de `docs/04-dados-e-modulos.md`.
