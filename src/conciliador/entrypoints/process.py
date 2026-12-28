"""Função `processar`: recebe um lote da fila e diz quais mensagens falharam."""

import logging

from conciliador.contracts.s3_notification import object_keys
from conciliador.contracts.sqs_batch import BatchItemFailure, BatchResponse, SqsBatch

logger = logging.getLogger(__name__)


def handler(event: SqsBatch, context: object) -> BatchResponse:
    failures: list[BatchItemFailure] = []
    for record in event["Records"]:
        message_id = record["messageId"]
        try:
            keys = object_keys(record["body"])
        except Exception:
            # Uma mensagem ruim não pode impedir as outras do lote. Quem repete é a fila.
            logger.exception("message failed", extra={"correlation_id": message_id})
            failures.append({"itemIdentifier": message_id})
            continue
        for key in keys:
            logger.info("file received", extra={"correlation_id": message_id, "object_key": key})
    return {"batchItemFailures": failures}
