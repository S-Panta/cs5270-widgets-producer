from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from publisher import QueuePublishError, SqsPublisher

URL = "https://sqs.us-east-1.amazonaws.com/123456789012/cs5270-requests"


def test_publish_sends_body_to_queue_and_returns_message_id():
    client = MagicMock()
    client.send_message.return_value = {"MessageId": "abc"}
    assert SqsPublisher(URL, client).publish('{"x":1}') == "abc"
    client.send_message.assert_called_once_with(QueueUrl=URL, MessageBody='{"x":1}')


def test_publish_wraps_aws_errors():
    client = MagicMock()
    client.send_message.side_effect = ClientError(
        {"Error": {"Code": "AccessDenied", "Message": "no"}}, "SendMessage"
    )
    with pytest.raises(QueuePublishError):
        SqsPublisher(URL, client).publish("{}")
