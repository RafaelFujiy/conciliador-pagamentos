"""Bucket e filas do ambiente local. Na AWS, quem cria isto é o Terraform."""

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client
    from mypy_boto3_sqs import SQSClient

MAX_ATTEMPTS = 5


def create_files_queue(
    s3: S3Client, sqs: SQSClient, *, bucket: str, queue: str, visibility_seconds: int
) -> str:
    """Cria o bucket, a fila de mortas e a fila avisada pelo S3. Repetir não muda nada."""
    dead_letter_url = sqs.create_queue(QueueName=f"{queue}-dlq")["QueueUrl"]
    redrive = {
        "deadLetterTargetArn": _queue_arn(sqs, dead_letter_url),
        "maxReceiveCount": MAX_ATTEMPTS,
    }
    url = sqs.create_queue(
        QueueName=queue,
        Attributes={
            "VisibilityTimeout": str(visibility_seconds),
            "RedrivePolicy": json.dumps(redrive),
        },
    )["QueueUrl"]
    s3.create_bucket(Bucket=bucket)
    s3.put_bucket_notification_configuration(
        Bucket=bucket,
        NotificationConfiguration={
            "QueueConfigurations": [
                {"QueueArn": _queue_arn(sqs, url), "Events": ["s3:ObjectCreated:*"]}
            ]
        },
    )
    return url


def _queue_arn(sqs: SQSClient, url: str) -> str:
    response = sqs.get_queue_attributes(QueueUrl=url, AttributeNames=["QueueArn"])
    return response["Attributes"]["QueueArn"]
