"""Regras de import por tipo de arquivo, descritas em docs/padroes-de-codigo.md.

O import-linter cuida de qual módulo usa qual. Aqui fica o que depende do papel do arquivo.
"""

import ast
import sys
from collections.abc import Iterator
from pathlib import PurePosixPath

MODULES = "conciliador.modules"


def imported_names(source: str, package: str) -> Iterator[str]:
    """Nomes completos importados, inclusive os relativos e os que estão dentro de funções."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parents = package.split(".")[: len(package.split(".")) - node.level + 1]
                base = ".".join([*parents, base] if base else parents)
            yield from (f"{base}.{alias.name}" for alias in node.names)


def violations(path: PurePosixPath, source: str) -> list[str]:
    """Violações de um arquivo. O caminho é relativo à raiz do repositório."""
    package = ".".join(path.parent.parts[1:]) if path.parts[0] == "src" else ""
    names = list(imported_names(source, package))
    if path.parts[0] == "tools":
        return [f"{path}: tools não usa o sistema ({n})" for n in names if is_in(n, "conciliador")]

    found = []
    in_module = is_in(package, MODULES) and package != MODULES
    own_module = ".".join(package.split(".")[:3]) if in_module else ""
    for name in names:
        if reaches_inside(name, own_module):
            found.append(f"{path}: usa o interior de outro módulo ({name})")
        if in_module and path.name == "rules.py" and not is_pure(name, own_module):
            found.append(f"{path}: regra pura só usa a biblioteca padrão e shared.errors ({name})")
        if in_module and (is_in(name, "boto3") or is_in(name, "botocore")):
            found.append(f"{path}: AWS só em shared e entrypoints ({name})")
        if in_module and path.name == "repository.py" and is_use_case(name, own_module):
            found.append(f"{path}: repositório não chama caso de uso ({name})")
    return found


def is_in(name: str, package: str) -> bool:
    return name == package or name.startswith(f"{package}.")


def reaches_inside(name: str, own_module: str) -> bool:
    """`modules.ledger.post_entry` é público; `modules.ledger.repository.X` não é."""
    if not is_in(name, MODULES) or (own_module and is_in(name, own_module)):
        return False
    parts = name.split(".")
    return len(parts) > 4 or (len(parts) == 4 and parts[3] in {"repository", "rules"})


def is_pure(name: str, own_module: str) -> bool:
    return (
        name.split(".")[0] in sys.stdlib_module_names
        or is_in(name, f"{own_module}.rules")
        or is_in(name, "conciliador.shared.errors")
    )


def is_use_case(name: str, own_module: str) -> bool:
    return is_in(name, own_module) and not is_in(name, f"{own_module}.rules")
