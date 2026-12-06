import boto3
from botocore.exceptions import BotoCoreError, ClientError


class QueuePublishError(Exception):
    """Raised when a message could not be sent to the queue."""


class SqsPublisher:
    def __init__(self, queue_url: str, client=None):
        self._queue_url = queue_url
        self._client = client or boto3.client("sqs")

    def publish(self, message_body: str) -> str:
        try:
            response = self._client.send_message(
                QueueUrl=self._queue_url, MessageBody=message_body
            )
        except (ClientError, BotoCoreError) as exc:
            raise QueuePublishError(str(exc)) from exc
        return response["MessageId"]
