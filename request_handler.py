import json
import logging
import os

from publisher import QueuePublishError, SqsPublisher
from validator import (
    ValidationError,
    extract_body,
    parse_json,
    validate_widget_request,
)

logger = logging.getLogger()
logger.setLevel(logging.INFO)


publisher = None


def get_publisher():
    global publisher
    if publisher is None:
        publisher = SqsPublisher(os.environ["QUEUE_URL"])
    return publisher


def response_handler(status: int, payload: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(payload),
    }


def process_event(event: dict, publisher) -> dict:
    """All the real logic. The publisher is a parameter so tests can fake it."""
    try:
        raw = extract_body(event)
        request = validate_widget_request(parse_json(raw))
    except ValidationError as exc:
        logger.warning("Rejected request: %s", exc)
        return response_handler(400, {"status": "error", "message": str(exc)})

    try:
        message_id = publisher.publish(raw)
    except QueuePublishError as exc:
        logger.error("Queue publish failed: %s", exc)
        return response_handler(
            500, {"status": "error", "message": "Could not queue request"}
        )

    logger.info(
        "Queued %s request %s as message %s",
        request["type"],
        request["requestId"],
        message_id,
    )
    return response_handler(
        202,
        {
            "status": "accepted",
            "requestId": request["requestId"],
            "messageId": message_id,
        },
    )


def lambda_handler(event, context):
    return process_event(event, get_publisher())
