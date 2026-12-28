"""Fila de mensagens. O processo local conhece só o `Protocol`; a SQS fica atrás dele."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from mypy_boto3_sqs import SQSClient


@dataclass(frozen=True, slots=True)
class Message:
    id: str
    body: str
    receipt: str


class Queue(Protocol):
    def receive(self) -> list[Message]: ...

    def delete(self, message: Message) -> None: ...


@dataclass(frozen=True, slots=True)
class SqsQueue:
    client: SQSClient
    url: str
    batch_size: int
    wait_seconds: int

    def receive(self) -> list[Message]:
        response = self.client.receive_message(
            QueueUrl=self.url,
            MaxNumberOfMessages=self.batch_size,
            WaitTimeSeconds=self.wait_seconds,
        )
        return [
            Message(id=m["MessageId"], body=m["Body"], receipt=m["ReceiptHandle"])
            for m in response.get("Messages", [])
        ]

    def delete(self, message: Message) -> None:
        self.client.delete_message(QueueUrl=self.url, ReceiptHandle=message.receipt)
