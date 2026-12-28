"""Processo local: faz o papel do gatilho da AWS, que lê a fila e chama a função."""

import logging
import sys

import boto3

from conciliador.contracts.sqs_batch import BatchResponse, SqsBatch
from conciliador.entrypoints.process import Handler, create_handler
from conciliador.shared.config import MissingConfigError, load_local_settings
from conciliador.shared.local_aws import create_files_queue
from conciliador.shared.log import configure_logging
from conciliador.shared.queue import Message, Queue, SqsQueue
from conciliador.shared.storage import S3Storage

# Um arquivo por vez, como na AWS (docs/06-resiliencia.md).
BATCH_SIZE = 1
# Na AWS são 360 s. Aqui a mensagem ruim chega à fila de mortas em minutos, e não em meia hora.
VISIBILITY_SECONDS = 30
WAIT_SECONDS = 5

logger = logging.getLogger(__name__)


def poll_once(queue: Queue, function: Handler) -> None:
    """Entrega um lote à função e apaga só o que deu certo. O resto volta quando o prazo vencer."""
    messages = queue.receive()
    if not messages:
        return
    batch: SqsBatch = {"Records": [{"messageId": m.id, "body": m.body} for m in messages]}
    try:
        response = function(batch, None)
    except Exception:
        logger.exception("function failed, whole batch returns to the queue")
        return
    for message in succeeded(messages, response):
        queue.delete(message)


def succeeded(messages: list[Message], response: BatchResponse) -> list[Message]:
    """Como na AWS, um id que não está no lote faz o lote inteiro contar como falha."""
    failed = {failure["itemIdentifier"] for failure in response["batchItemFailures"]}
    if not failed <= {message.id for message in messages}:
        return []
    return [message for message in messages if message.id not in failed]


def main() -> None:
    try:
        settings = load_local_settings()
    except MissingConfigError as error:
        sys.exit(str(error))
    configure_logging()

    session = boto3.Session(
        aws_access_key_id=settings.access_key_id,
        aws_secret_access_key=settings.secret_access_key,
        region_name=settings.region,
    )
    s3 = session.client("s3", endpoint_url=settings.endpoint_url)
    sqs = session.client("sqs", endpoint_url=settings.endpoint_url)
    url = create_files_queue(
        s3,
        sqs,
        bucket=settings.inbox_bucket,
        queue=settings.files_queue,
        visibility_seconds=VISIBILITY_SECONDS,
    )
    queue = SqsQueue(sqs, url, batch_size=BATCH_SIZE, wait_seconds=WAIT_SECONDS)
    handler = create_handler(S3Storage(s3, settings.inbox_bucket), settings.database_url)
    logger.info(
        "local process ready",
        extra={"bucket": settings.inbox_bucket, "queue": settings.files_queue},
    )
    try:
        while True:
            poll_once(queue, handler)
    except KeyboardInterrupt:
        logger.info("local process stopped")


if __name__ == "__main__":
    main()
