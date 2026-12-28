import os
import subprocess
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import boto3
import pytest

ROOT = Path(__file__).resolve().parents[2]


def compose(project: str, *arguments: str) -> subprocess.CompletedProcess[str]:
    """O compose do projeto, com nome próprio e portas livres: não toca no ambiente aberto."""
    return subprocess.run(
        ["docker", "compose", "-p", project, "--env-file", ".env.example", *arguments],
        cwd=ROOT,
        env={**os.environ, "POSTGRES_PORT": "0", "MOTO_PORT": "0"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.fixture(scope="session")
def aws_endpoint() -> Iterator[str]:
    project = f"conciliador-test-{uuid4().hex[:8]}"
    try:
        started = compose(project, "up", "--wait")
        if started.returncode != 0:
            pytest.fail(f"O compose não subiu. O Docker está ativo?\n{started.stderr}")
        yield f"http://{compose(project, 'port', 'moto', '5000').stdout.strip()}"
    finally:
        compose(project, "down", "--volumes")


@pytest.fixture(scope="session")
def aws(aws_endpoint: str) -> boto3.Session:
    """Sessão com credenciais fictícias, que só fala com o Moto."""
    return boto3.Session(
        aws_access_key_id="ficticio",
        aws_secret_access_key="ficticio",  # noqa: S106 # pragma: allowlist secret
        region_name="us-east-1",
    )
