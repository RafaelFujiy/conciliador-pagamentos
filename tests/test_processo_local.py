import os
import subprocess
import sys

import pytest

from conciliador.contracts.sqs_batch import BatchResponse, SqsBatch
from conciliador.entrypoints.local import poll_once
from conciliador.shared.config import MissingConfigError, load_local_settings
from conciliador.shared.queue import Message

VARIABLES = {
    # Porta 1: se a conferência falhar em parar o processo, ele não alcança nada.
    "AWS_ENDPOINT_URL": "http://127.0.0.1:1",
    "AWS_REGION": "us-east-1",
    "AWS_ACCESS_KEY_ID": "ficticio",
    "AWS_SECRET_ACCESS_KEY": "ficticio",  # pragma: allowlist secret
    "INBOX_BUCKET": "inbox",
    "FILES_QUEUE": "files",
    "DATABASE_URL": "postgresql://127.0.0.1:1/inexistente",
}


class FakeQueue:
    def __init__(self, *ids: str) -> None:
        self.messages = [Message(id=i, body="", receipt=i) for i in ids]
        self.deleted: list[str] = []

    def receive(self) -> list[Message]:
        return self.messages

    def delete(self, message: Message) -> None:
        self.deleted.append(message.id)


@pytest.mark.parametrize(
    ("failed", "deleted"),
    [([], ["a", "b"]), (["b"], ["a"]), (["a", "b"], []), (["desconhecido"], []), ([""], [])],
)
def test_apaga_da_fila_so_o_que_deu_certo(failed: list[str], deleted: list[str]) -> None:
    def function(event: SqsBatch, context: object) -> BatchResponse:
        return {"batchItemFailures": [{"itemIdentifier": i} for i in failed]}

    queue = FakeQueue("a", "b")
    poll_once(queue, function)
    assert queue.deleted == deleted


def test_erro_na_funcao_devolve_o_lote_inteiro() -> None:
    def function(event: SqsBatch, context: object) -> BatchResponse:
        raise RuntimeError

    queue = FakeQueue("a", "b")
    poll_once(queue, function)
    assert queue.deleted == []


@pytest.mark.parametrize("missing", VARIABLES)
def test_aponta_a_variavel_ausente_ou_vazia(missing: str, monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in VARIABLES.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv(missing, "")
    with pytest.raises(MissingConfigError, match=f"Falta definir: {missing}$"):
        load_local_settings()


def test_processo_nao_comeca_sem_variavel_obrigatoria() -> None:
    environment = {**os.environ, **VARIABLES, "PYTHONUTF8": "1"}
    del environment["FILES_QUEUE"]
    result = subprocess.run(
        [sys.executable, "-m", "conciliador.entrypoints.local"],
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert result.returncode == 1
    assert result.stderr == "Configuração incompleta. Falta definir: FILES_QUEUE\n"
