"""Configuração vinda do ambiente. É o único lugar que lê variáveis."""

import os
from dataclasses import dataclass, field


class MissingConfigError(Exception):
    def __init__(self, names: list[str]) -> None:
        super().__init__(f"Configuração incompleta. Falta definir: {', '.join(names)}")


@dataclass(frozen=True, slots=True)
class LocalSettings:
    """O que o processo local precisa. Na AWS, o gatilho e o papel IAM fazem esse trabalho."""

    endpoint_url: str
    region: str
    access_key_id: str
    secret_access_key: str = field(repr=False)
    inbox_bucket: str
    files_queue: str
    database_url: str = field(repr=False)


def load_local_settings() -> LocalSettings:
    env = _require(
        "AWS_ENDPOINT_URL",
        "AWS_REGION",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "INBOX_BUCKET",
        "FILES_QUEUE",
        "DATABASE_URL",
    )
    return LocalSettings(
        endpoint_url=env["AWS_ENDPOINT_URL"],
        region=env["AWS_REGION"],
        access_key_id=env["AWS_ACCESS_KEY_ID"],
        secret_access_key=env["AWS_SECRET_ACCESS_KEY"],
        inbox_bucket=env["INBOX_BUCKET"],
        files_queue=env["FILES_QUEUE"],
        database_url=env["DATABASE_URL"],
    )


def load_database_url() -> str:
    """Só o banco: é o que a migração precisa."""
    return _require("DATABASE_URL")["DATABASE_URL"]


def _require(*names: str) -> dict[str, str]:
    """Aponta todas as ausentes de uma vez. Variável vazia conta como ausente."""
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        raise MissingConfigError(missing)
    return {name: os.environ[name] for name in names}
