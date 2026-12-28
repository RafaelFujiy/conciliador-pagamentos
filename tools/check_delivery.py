"""Confere se a descrição de um PR para a main tem tudo o que o modelo de PR pede."""

import json
import re
import sys
from pathlib import Path

SECTIONS = (
    "Card",
    "O que muda e por quê",
    "Critérios de aceite",
    "Testes executados",
    "Antes e depois",
    "O que não foi verificado",
    "Conferência",
)

COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
CARD = re.compile(r"\b\d+\.\d+\b")
UNCHECKED = re.compile(r"^\s*[-*] \[ \]", re.MULTILINE)
CHECKED = re.compile(r"^\s*[-*] \[x\]", re.MULTILINE | re.IGNORECASE)
PROVEN_CRITERION = re.compile(r"^\s*[-*] \[x\].*\bCA-\d+\W+\w", re.MULTILINE | re.IGNORECASE)


def split_sections(body: str) -> dict[str, str]:
    """Separa o texto pelos títulos `##`, sem os comentários, que o leitor do PR não vê."""
    sections: dict[str, str] = {}
    title = ""
    for line in COMMENT.sub("", body).splitlines():
        if line.startswith("## "):
            title = line.removeprefix("## ").strip()
        else:
            sections[title] = f"{sections.get(title, '')}{line}\n"
    return sections


def missing_items(body: str) -> list[str]:
    """Lista o que falta. Não repete texto do PR, que poderia virar comando no log do Actions."""
    sections = split_sections(body)
    missing = [
        f"{name}: seção vazia ou ausente" for name in SECTIONS if not has_text(sections, name)
    ]
    if not CARD.search(sections.get("Card", "")):
        missing.append("Card: informe o número de cada card entregue, como 1.2")
    if not PROVEN_CRITERION.search(sections.get("Critérios de aceite", "")):
        missing.append("Critérios de aceite: nenhum critério marcado com a prova, como CA-01")
    if not CHECKED.search(sections.get("Conferência", "")):
        missing.append("Conferência: nenhum item marcado")
    for name in SECTIONS:
        if count := len(UNCHECKED.findall(sections.get(name, ""))):
            missing.append(f"{name}: itens sem marcar: {count}")
    return missing


def has_text(sections: dict[str, str], name: str) -> bool:
    return bool(sections.get(name, "").strip())


def main() -> int:
    event = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    missing = missing_items(event["pull_request"]["body"] or "")
    if not missing:
        print("A descrição do PR está completa.")
        return 0
    print("Falta na descrição do PR:")
    for item in missing:
        print(f"- {item}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
