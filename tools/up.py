"""Sobe o ambiente local: contêineres, tabelas, bucket, filas e o processo que lê a fila."""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN = ["uv", "run", "--env-file", ".env"]
MIGRATE = [*RUN, "alembic", "upgrade", "head"]
PROCESS = [*RUN, "python", "-m", "conciliador.entrypoints.local"]


def main() -> int:
    if not (ROOT / ".env").exists():
        shutil.copy(ROOT / ".env.example", ROOT / ".env")
        print("Criado o .env, com os valores fictícios do .env.example.", flush=True)
    containers = subprocess.run(["docker", "compose", "up", "--wait"], cwd=ROOT, check=False)
    if containers.returncode != 0:
        print("Os contêineres não subiram. O Docker está ativo?", file=sys.stderr)
        return containers.returncode
    migration = subprocess.run(MIGRATE, cwd=ROOT, check=False)
    if migration.returncode != 0:
        print("A migração falhou. O motivo está acima.", file=sys.stderr)
        return migration.returncode
    ready = "PostgreSQL e Moto prontos. Ctrl+C para o processo; `docker compose down` para o resto."
    print(ready, flush=True)
    try:
        return subprocess.run(PROCESS, cwd=ROOT, check=False).returncode
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
