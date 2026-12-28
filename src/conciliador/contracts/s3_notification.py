"""Aviso que o S3 publica na fila quando um arquivo chega.

O formato é da AWS e ganha campos com o tempo. Por isso, só aqui, campo desconhecido é aceito.
"""

from typing import Literal
from urllib.parse import unquote_plus

from pydantic import BaseModel, Field, TypeAdapter


class S3Object(BaseModel):
    key: str = Field(min_length=1)


class S3Entity(BaseModel):
    object: S3Object


class S3Record(BaseModel):
    s3: S3Entity


class S3Notification(BaseModel):
    Records: list[S3Record] = Field(min_length=1)


class S3TestEvent(BaseModel):
    """O S3 envia uma vez, quando o aviso é ligado. Não traz arquivo."""

    Event: Literal["s3:TestEvent"]


_BODY: TypeAdapter[S3Notification | S3TestEvent] = TypeAdapter(S3Notification | S3TestEvent)


def object_keys(body: str) -> list[str]:
    """Chaves dos arquivos avisados, já decodificadas: o S3 as envia em formato de URL."""
    message = _BODY.validate_json(body)
    if isinstance(message, S3TestEvent):
        return []
    return [unquote_plus(record.s3.object.key) for record in message.Records]
