import base64
import json
import pytest

from validator import (
    ValidationError,
    extract_body,
    parse_json,
    validate_widget_request,
)

RID = "6a1e2f0c-1b7d-4c53-9d0e-2f4a8b7c9d11"
WID = "0f8fad5b-d9cb-469f-a165-70867728950e"
BASE = {"requestId": RID, "widgetId": WID, "owner": "Mary Matthews"}


def make(**overrides):
    d = {"type": "create", **BASE, **overrides}
    return {k: v for k, v in d.items() if v is not ...}


@pytest.mark.parametrize("t", ["create", "update", "delete"])
def test_each_type_is_valid(t):
    data = make(type=t)
    assert validate_widget_request(data) is data


def test_delete_without_optional_fields_is_valid():
    validate_widget_request(make(type="delete"))


def test_update_with_empty_strings_is_valid():
    validate_widget_request(
        make(type="update", label="", otherAttributes=[{"name": "color", "value": ""}])
    )


@pytest.mark.parametrize(
    "bad",
    [
        make(type="explode"),
        make(type=...),
        make(type=""),
        make(requestId=...),
        make(widgetId="widget-1"),
        make(widgetId=42),
        make(owner=...),
        make(owner="   "),
        make(otherAttributes="red"),
        make(otherAttributes=["red"]),
        make(otherAttributes=[{"name": "x"}]),
        make(otherAttributes=[{"name": "", "value": "v"}]),
    ],
)
def test_invalid_requests_raise(bad):
    with pytest.raises(ValidationError):
        validate_widget_request(bad)


def test_extract_body_plain():
    assert extract_body({"body": "{}"}) == "{}"


def test_extract_body_base64():
    encoded = base64.b64encode(b'{"a":1}').decode()
    assert extract_body({"body": encoded, "isBase64Encoded": True}) == '{"a":1}'


@pytest.mark.parametrize("event", [{}, {"body": None}, {"body": ""}])
def test_extract_body_missing(event):
    with pytest.raises(ValidationError):
        extract_body(event)


def test_parse_json_ok():
    assert parse_json(json.dumps({"a": 1})) == {"a": 1}


@pytest.mark.parametrize("raw", ["not json", "[1, 2]", '"str"', "42"])
def test_parse_json_rejects(raw):
    with pytest.raises(ValidationError):
        parse_json(raw)
