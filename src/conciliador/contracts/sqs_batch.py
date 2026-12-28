"""Lote que a AWS entrega à função e resposta parcial que ela espera de volta."""

from typing import TypedDict


class SqsRecord(TypedDict):
    messageId: str
    body: str


class SqsBatch(TypedDict):
    Records: list[SqsRecord]


class BatchItemFailure(TypedDict):
    itemIdentifier: str


class BatchResponse(TypedDict):
    batchItemFailures: list[BatchItemFailure]
