# Padrões de código

Valem para todo código do projeto. O que puder ser conferido por ferramenta quebra o build; o resto é da revisão. Mudou um padrão, mude esta página no mesmo PR.

## Princípios
1. **Simples por padrão.** Função antes de classe, classe antes de hierarquia. Abstração só depois do segundo uso real ou para o que é externo.
2. **A regra fica longe da infraestrutura.** Taxa, prazo e transição são funções puras, testáveis sem banco.
3. **O banco garante o que não pode falhar.** Unicidade, soma zero e permissão são restrições, e não só `if`.
4. **Toda entrada é suspeita.** Webhook, arquivo e variável de ambiente passam por contrato antes de virar dado.
5. **Falhe cedo e com contexto.** Erro diz o que, onde e qual registro.

## Onde coloco isso?

```
src/conciliador/
  modules/<módulo>/
    __init__.py       o que os outros podem usar
    <caso_de_uso>.py  um arquivo por ação
    rules.py          regras puras, quando existirem
    repository.py     todo o SQL do módulo
    errors.py         erros de regra, quando mais de um arquivo os usa
  contracts/          entrada e saída, em Pydantic
  shared/             banco, armazenamento, fila, relógio, configuração, log
  entrypoints/        funções da AWS e CLI
tools/generator/      dados sintéticos
migrations/  infra/{base,demo}/  tests/
```

| Preciso de | Vai em |
|---|---|
| Uma regra de negócio | `rules.py` do módulo dono |
| Uma ação do sistema | Arquivo próprio no módulo, com a transação |
| SQL | `repository.py`, sempre |
| Algo externo: S3, SQS, relógio | `shared/`, atrás de um `Protocol` |
| Receber da AWS ou do terminal | `entrypoints/`, que só traduz e chama o caso de uso |
| Um formato que cruza fronteira | `contracts/` |

## Quem importa quem

| Camada | Pode importar | Não pode |
|---|---|---|
| `rules.py` | Biblioteca padrão e `shared.errors`, que só tem a base dos erros | O resto de `shared`, banco, AWS, Pydantic, outro módulo |
| Caso de uso | O próprio módulo, `contracts`, `shared` e o `__init__` de módulo permitido | Interior de outro módulo, `boto3` |
| `repository.py` | `shared` e tipos do próprio módulo | Caso de uso, tabela de outro módulo |
| `entrypoints` | Casos de uso públicos, `contracts`, `shared` | `repository.py`, regra de negócio |
| `contracts` e `shared` | Bibliotecas externas | Módulos, `entrypoints` e um ao outro |
| `tools` | Biblioteca padrão | `conciliador` |

Módulos permitidos: `ingestion` usa `records` e `ledger`; `reconciliation` usa `records` e `ledger`; os outros dois não usam nenhum. O `import-linter` confere os módulos, e `tests/architecture` confere o papel de cada arquivo.

## Python
- **Tipos em tudo**, com `mypy --strict`. Sem `Any`; `type: ignore` só com o código do erro e o motivo.
- Valor de negócio é `dataclass(frozen=True, slots=True)`. Pydantic fica na fronteira.
- Conjunto fechado de valores é `StrEnum`, com o mesmo texto do banco. Trate todos os casos e termine com `assert_never`.
- Parâmetro booleano que muda o comportamento vira duas funções.
- Retorno antecipado no lugar de `else` aninhado.
- Busca repetida usa `dict` ou `set`. Nada de procurar em lista dentro de laço.
- Nome diz o que é, sem abreviar. Comentário explica **por que**, nunca o que a linha faz.
- Código, banco e contratos em inglês, conforme o [dicionário](04-dados-e-modulos.md#dicionário). Documentação e testes em português.

## Dinheiro e tempo
- `Decimal` no código e `numeric(14,2)` no banco. **Nunca `float`.** Construa a partir de texto: `Decimal("10.05")`.
- Terceira casa decimal é entrada inválida, e não arredondamento. Só o cálculo da taxa arredonda, em um único lugar, com `ROUND_HALF_UP`.
- Instante sempre com fuso e em UTC. Data de negócio é `date`, no fuso de São Paulo.
- A hora atual vem do relógio recebido por parâmetro. `datetime.now()` só existe em `shared/`.

## Banco
- SQL parametrizado, com colunas nomeadas. Sem `SELECT *` e sem montar SQL com texto recebido.
- **O caso de uso abre a transação.** O repositório recebe a conexão e não confirma nada.
- Nenhuma chamada externa dentro da transação. A leitura do arquivo no S3 vem antes.
- Repetição se resolve com restrição única e `ON CONFLICT`, e não com "consultar antes de inserir".
- Chave estrangeira usada em junção ou em gatilho tem índice.
- A conexão vem de `shared/database.py`, em `autocommit`: só existe transação dentro de `connection.transaction()`.
- Migração é SQL legível, funciona com a versão anterior do código e nunca é editada depois do merge.

## Erros

| Tipo | Exemplo | O que o consumidor faz |
|---|---|---|
| Permanente | Conteúdo inválido, versão conflitante | Guarda como rejeitado, com motivo, e confirma a mensagem |
| Passageiro | Banco fora, tempo esgotado | Deixa a mensagem voltar à fila |
| Defeito | Razão diferente dos registros | Registra, gera alarme e para |

- Erro de regra herda de `DomainError`, com `code` estável em inglês e mensagem em português.
- Capture somente o que sabe tratar. `except Exception` só no ponto de entrada, e ele registra e propaga.
- Quem repete é a fila. O código não tem outra repetição.

## Configuração, segredos e log
- Variável de ambiente é lida só em `shared/`, validada na subida. Faltou uma, o processo não começa.
- `.env.example` tem todas as variáveis com valor fictício.
- Log em JSON, com `correlation_id` e referência de negócio. **Nunca** corpo do webhook, assinatura ou segredo. `print` só na CLI.

## Dependências
Versão travada no `uv.lock`. Biblioteca nova precisa resolver algo que a padrão não resolve bem, e o PR diz o quê.

## Conferência automática

| Regra | Ferramenta | Card |
|---|---|---|
| Formato, estilo e data sem fuso | Ruff | 1.1 |
| Tipos | mypy | 1.1 |
| Fronteiras | import-linter e `tests/architecture` | 1.1 |
| Segredos | detect-secrets, no gancho e no CI | 1.1 e 1.2 |
| Tudo acima e os testes, em todo PR | GitHub Actions | 1.2 |

`uv run python tools/check.py` roda tudo. Enquanto o card não for entregue, a conferência é manual.
