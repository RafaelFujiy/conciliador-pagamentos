import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import boto3
import psycopg
import pytest

from conciliador.shared.database import connect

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
def services() -> Iterator[str]:
    """PostgreSQL e Moto só dos testes. Devolve o nome do projeto no compose."""
    project = f"conciliador-test-{uuid4().hex[:8]}"
    try:
        started = compose(project, "up", "--wait")
        if started.returncode != 0:
            pytest.fail(f"O compose não subiu. O Docker está ativo?\n{started.stderr}")
        yield project
    finally:
        compose(project, "down", "--volumes")


def published_address(project: str, service: str, port: str) -> str:
    return compose(project, "port", service, port).stdout.strip()


@pytest.fixture(scope="session")
def aws_endpoint(services: str) -> str:
    return f"http://{published_address(services, 'moto', '5000')}"


@pytest.fixture(scope="session")
def migrated_server(services: str) -> str:
    """Aplica as migrações com o mesmo comando de `tools/up.py`. Devolve o endereço sem o banco."""
    address = published_address(services, "postgres", "5432")
    server = f"postgresql://conciliador:ficticio@{address}"  # pragma: allowlist secret
    migration = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=ROOT,
        env={**os.environ, "DATABASE_URL": f"{server}/conciliador"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if migration.returncode != 0:
        pytest.fail(f"A migração falhou.\n{migration.stderr}")
    return server


@pytest.fixture
def database_url(migrated_server: str) -> str:
    """Um banco por teste, copiado do que recebeu as migrações."""
    name = f"test_{uuid4().hex}"
    with connect(f"{migrated_server}/postgres") as connection:
        connection.execute(f"create database {name} template conciliador")
    return f"{migrated_server}/{name}"


@pytest.fixture
def connection(database_url: str) -> Iterator[psycopg.Connection]:
    with connect(database_url) as connection:
        yield connection


@pytest.fixture(scope="session")
def aws(aws_endpoint: str) -> boto3.Session:
    """Sessão com credenciais fictícias, que só fala com o Moto."""
    return boto3.Session(
        aws_access_key_id="ficticio",
        aws_secret_access_key="ficticio",  # noqa: S106 # pragma: allowlist secret
        region_name="us-east-1",
    )
