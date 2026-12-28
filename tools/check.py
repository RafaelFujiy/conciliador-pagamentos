"""Confere o projeto inteiro. As conferências rodam em paralelo e todas mostram o resultado."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHECKS = {
    "formato": ["ruff", "format", "--check", "."],
    "estilo": ["ruff", "check", "."],
    "tipos": ["mypy"],
    "fronteiras": ["lint-imports"],
    "testes": ["pytest", "-q"],
    "segredos": ["pre-commit", "run", "detect-secrets", "--all-files"],
}


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def main() -> int:
    with ThreadPoolExecutor() as pool:
        results = dict(zip(CHECKS, pool.map(run, CHECKS.values()), strict=True))
    for name, result in results.items():
        print(f"{'ok   ' if result.returncode == 0 else 'FALHA'} {name}")
        if result.returncode != 0:
            print(result.stdout)
    return int(any(result.returncode for result in results.values()))


if __name__ == "__main__":
    sys.exit(main())
