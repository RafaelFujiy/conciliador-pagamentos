"""Função `processar`: recebe um lote da fila e diz quais mensagens falharam."""

import logging
from collections.abc import Callable

from conciliador.contracts.s3_notification import object_keys
from conciliador.contracts.sqs_batch import BatchItemFailure, BatchResponse, SqsBatch
from conciliador.modules.ingestion import import_orders
from conciliador.shared.database import connect
from conciliador.shared.storage import Storage

logger = logging.getLogger(__name__)

type Handler = Callable[[SqsBatch, object], BatchResponse]


def create_handler(storage: Storage, database_url: str) -> Handler:
    """A função com o S3 e o banco já escolhidos por quem a sobe."""

    def handler(event: SqsBatch, context: object) -> BatchResponse:
        failures: list[BatchItemFailure] = []
        for record in event["Records"]:
            message_id = record["messageId"]
            try:
                for key in object_keys(record["body"]):
                    _import(storage, database_url, key, message_id)
            except Exception:
                # Uma mensagem ruim não pode impedir as outras do lote. Quem repete é a fila.
                logger.exception("message failed", extra={"correlation_id": message_id})
                failures.append({"itemIdentifier": message_id})
        return {"batchItemFailures": failures}

    return handler


def _import(storage: Storage, database_url: str, key: str, message_id: str) -> None:
    with connect(database_url) as connection:
        result = import_orders(connection, storage, key)
    extra = {"correlation_id": message_id, "object_key": key, "status": result.status}
    if result.error_code:
        extra["error_code"] = result.error_code
    logger.info("file processed", extra=extra)
