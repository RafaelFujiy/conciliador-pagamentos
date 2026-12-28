import json
import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import uuid4

import boto3
import psycopg
import pytest

from conciliador.contracts.sqs_batch import BatchResponse, SqsBatch
from conciliador.entrypoints.local import poll_once
from conciliador.entrypoints.process import Handler, create_handler
from conciliador.shared.local_aws import create_files_queue
from conciliador.shared.queue import SqsQueue
from conciliador.shared.storage import S3Storage

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client
    from mypy_boto3_sqs import SQSClient

BAD_BODY = "isto não é um aviso do S3"


@dataclass(frozen=True)
class Environment:
    """Bucket e filas de um teste só. A mensagem que falha volta depois de 1 segundo."""

    s3: S3Client
    sqs: SQSClient
    bucket: str
    queue: SqsQueue
    dead_letters: SqsQueue
    handler: Handler

    def upload(self, key: str) -> None:
        self.s3.put_object(Bucket=self.bucket, Key=key, Body=b"order_ref,order_date,amount\n")

    def send(self, body: str) -> str:
        return self.sqs.send_message(QueueUrl=self.queue.url, MessageBody=body)["MessageId"]


@pytest.fixture
def environment(aws: boto3.Session, aws_endpoint: str, database_url: str) -> Environment:
    s3 = aws.client("s3", endpoint_url=aws_endpoint)
    sqs = aws.client("sqs", endpoint_url=aws_endpoint)
    name = f"test-{uuid4().hex}"
    url = create_files_queue(s3, sqs, bucket=name, queue=name, visibility_seconds=1)
    dead_letter_url = sqs.get_queue_url(QueueName=f"{name}-dlq")["QueueUrl"]
    return Environment(
        s3=s3,
        sqs=sqs,
        bucket=name,
        queue=SqsQueue(sqs, url, batch_size=10, wait_seconds=3),
        dead_letters=SqsQueue(sqs, dead_letter_url, batch_size=10, wait_seconds=0),
        handler=create_handler(S3Storage(s3, name), database_url),
    )


class Spy:
    """Chama a função de verdade e guarda os lotes que ela recebeu."""

    def __init__(self, handler: Handler) -> None:
        self.handler = handler
        self.batches: list[list[str]] = []

    def __call__(self, event: SqsBatch, context: object) -> BatchResponse:
        self.batches.append([record["messageId"] for record in event["Records"]])
        return self.handler(event, context)


def test_aviso_do_s3_importa_o_arquivo_e_a_mensagem_de_teste_e_ignorada(
    environment: Environment, connection: psycopg.Connection, caplog: pytest.LogCaptureFixture
) -> None:
    key = "inbox/orders/2027-01-15/v1.csv"
    environment.upload(key)
    spy = Spy(environment.handler)
    with caplog.at_level(logging.INFO):
        poll_once(environment.queue, spy)

    # O aviso de teste do S3 e o do arquivo. Nenhum dos dois volta.
    assert len(spy.batches[0]) == 2
    poll_once(environment.queue, spy)
    assert len(spy.batches) == 1
    assert imported(connection) == [(key, "accepted")]
    [line] = [vars(r) for r in caplog.records if r.message == "file processed"]
    assert (line["object_key"], line["status"]) == (key, "accepted")


def test_chave_com_caracteres_codificados_e_lida_certo(
    environment: Environment, connection: psycopg.Connection
) -> None:
    """O Moto codifica a chave com acento. A segunda chega toda codificada e aponta um arquivo."""
    strange = "inbox/orders/2027-01-15/v1 ação+.csv"
    environment.upload(strange)
    poll_once(environment.queue, environment.handler)
    assert imported(connection) == [(strange, "rejected")]

    key = "inbox/orders/2027-01-16/v1.csv"
    environment.upload(key)
    encoded = "".join(f"%{byte:02X}" for byte in key.encode())
    body = {"Records": [{"s3": {"object": {"key": encoded}}}]}
    response = environment.handler(
        {"Records": [{"messageId": "m1", "body": json.dumps(body)}]}, None
    )
    assert response == {"batchItemFailures": []}
    assert imported(connection)[1:] == [(key, "accepted")]


def test_banco_fora_devolve_a_mensagem_a_fila(environment: Environment) -> None:
    storage = S3Storage(environment.s3, environment.bucket)
    # Porta 1: ninguém atende.
    handler = create_handler(storage, "postgresql://127.0.0.1:1/inexistente")
    body = {"Records": [{"s3": {"object": {"key": "inbox/orders/2027-01-15/v1.csv"}}}]}
    response = handler({"Records": [{"messageId": "m1", "body": json.dumps(body)}]}, None)
    assert response == {"batchItemFailures": [{"itemIdentifier": "m1"}]}


def imported(connection: psycopg.Connection) -> list[tuple[str, str]]:
    return connection.execute("select object_key, status from import_files order by id").fetchall()


def test_so_a_mensagem_ruim_do_lote_volta_a_fila(environment: Environment) -> None:
    environment.upload("inbox/orders/2027-01-15/v1.csv")
    bad_id = environment.send(BAD_BODY)
    environment.upload("inbox/orders/2027-01-16/v1.csv")
    spy = Spy(environment.handler)

    poll_once(environment.queue, spy)
    poll_once(environment.queue, spy)

    first, second = spy.batches
    # O aviso de teste do S3 também está no lote.
    assert len(first) == 4
    assert bad_id in first
    assert second == [bad_id]


def test_mensagem_que_falha_cinco_vezes_vai_para_a_fila_de_mortas(
    environment: Environment,
) -> None:
    bad_id = environment.send(BAD_BODY)
    spy = Spy(environment.handler)

    for _ in range(5):
        poll_once(environment.queue, spy)
    assert [bad_id in batch for batch in spy.batches] == [True] * 5
    assert environment.dead_letters.receive() == []

    poll_once(environment.queue, spy)
    assert len(spy.batches) == 5
    assert [message.id for message in environment.dead_letters.receive()] == [bad_id]


def test_criar_bucket_e_filas_de_novo_nao_perde_mensagem(environment: Environment) -> None:
    message_id = environment.send(BAD_BODY)
    url = create_files_queue(
        environment.s3,
        environment.sqs,
        bucket=environment.bucket,
        queue=environment.bucket,
        visibility_seconds=1,
    )
    assert url == environment.queue.url
    assert message_id in [message.id for message in environment.queue.receive()]
