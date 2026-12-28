"""Leitura de arquivos. O caso de uso conhece só o `Protocol`; o S3 fica atrás dele."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client


class ObjectTooLargeError(Exception):
    pass


class Storage(Protocol):
    def read(self, key: str, *, max_bytes: int) -> bytes:
        """Lança `ObjectTooLargeError` sem carregar o conteúdo."""
        ...


@dataclass(frozen=True, slots=True)
class S3Storage:
    client: S3Client
    bucket: str

    def read(self, key: str, *, max_bytes: int) -> bytes:
        response = self.client.get_object(Bucket=self.bucket, Key=key)
        # A resposta traz o tamanho antes do corpo, que só é baixado no `read`.
        with response["Body"] as body:
            if response["ContentLength"] > max_bytes:
                raise ObjectTooLargeError
            return body.read()
