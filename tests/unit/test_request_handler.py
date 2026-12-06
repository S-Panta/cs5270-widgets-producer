import json
import pytest

import request_handler
from request_handler import lambda_handler, process_event
from publisher import QueuePublishError

RID = "6a1e2f0c-1b7d-4c53-9d0e-2f4a8b7c9d11"
WID = "0f8fad5b-d9cb-469f-a165-70867728950e"

CREATE = {
    "type": "create",
    "requestId": RID,
    "widgetId": WID,
    "owner": "Mary Matthews",
    "label": "L",
    "description": "D",
    "otherAttributes": [{"name": "color", "value": "red"}],
}
UPDATE = {
    "type": "update",
    "requestId": RID,
    "widgetId": WID,
    "owner": "Mary Matthews",
    "label": "",
    "otherAttributes": [{"name": "color", "value": ""}],
}
DELETE = {"type": "delete", "requestId": RID, "widgetId": WID, "owner": "Mary Matthews"}


class FakePublisher:
    def __init__(self, fail=False):
        self.sent, self.fail = [], fail

    def publish(self, body):
        if self.fail:
            raise QueuePublishError("boom")
        self.sent.append(body)
        return "msg-123"


def event_for(body):
    return {
        "httpMethod": "POST",
        "body": body if isinstance(body, str) else json.dumps(body),
    }


@pytest.mark.parametrize("req", [CREATE, UPDATE, DELETE])
def test_valid_requests_are_queued_unchanged(req):
    pub, raw = FakePublisher(), json.dumps(req)
    resp = process_event(event_for(raw), pub)
    assert resp["statusCode"] == 202
    assert pub.sent == [raw]
    body = json.loads(resp["body"])
    assert body["requestId"] == RID and body["messageId"] == "msg-123"


def _without(d, k):
    return {x: v for x, v in d.items() if x != k}


@pytest.mark.parametrize(
    "body",
    [
        None,
        "",
        "not json",
        "[1,2]",
        {**CREATE, "type": "explode"},
        _without(CREATE, "type"),
        _without(CREATE, "widgetId"),
        _without(DELETE, "owner"),
        {**CREATE, "widgetId": "widget-001"},
        {**CREATE, "requestId": 42},
        {**CREATE, "otherAttributes": "red"},
        {**CREATE, "otherAttributes": [{"name": "x"}]},
    ],
)
def test_invalid_requests_return_400_and_nothing_is_queued(body):
    pub = FakePublisher()
    event = {"body": body} if body is None or isinstance(body, str) else event_for(body)
    resp = process_event(event, pub)
    assert resp["statusCode"] == 400
    assert json.loads(resp["body"])["status"] == "error"
    assert pub.sent == []


def test_queue_failure_returns_500():
    resp = process_event(event_for(CREATE), FakePublisher(fail=True))
    assert resp["statusCode"] == 500


def test_response_has_json_content_type():
    resp = process_event(event_for(CREATE), FakePublisher())
    assert resp["headers"]["Content-Type"] == "application/json"


def test_lambda_handler_uses_the_shared_publisher(monkeypatch):
    pub = FakePublisher()
    monkeypatch.setattr(request_handler, "publisher", pub)
    assert lambda_handler(event_for(CREATE), None)["statusCode"] == 202
    assert len(pub.sent) == 1
