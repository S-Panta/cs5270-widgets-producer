import base64
import json
import uuid

VALID_TYPES = {"create", "update", "delete"}


class ValidationError(Exception):
    """Raised when an incoming request is not a valid Widget Request."""


def extract_body(event: dict) -> str:
    """Return the raw body string from an API Gateway proxy event."""
    body = event.get("body")
    if not body:
        raise ValidationError("Request body is required")
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode("utf-8")
    return body


def parse_json(raw: str) -> dict:
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        raise ValidationError("Request body must be valid JSON")
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a JSON object")
    return data


def require_string(data: dict, field: str) -> None:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"'{field}' is required and must be a non-empty string")


def require_uuid(data: dict, field: str) -> None:
    value = data.get(field)
    try:
        if not isinstance(value, str):
            raise ValueError
        uuid.UUID(value)
    except ValueError:
        raise ValidationError(f"'{field}' is required and must be a UUID")


def validate_widget_request(data: dict) -> dict:
    """Validate a Widget Request and return it unchanged if valid."""
    require_string(data, "type")
    if data["type"] not in VALID_TYPES:
        raise ValidationError(f"'type' must be one of {sorted(VALID_TYPES)}")

    require_uuid(data, "requestId")
    require_uuid(data, "widgetId")
    require_string(data, "owner")

    attrs = data.get("otherAttributes")
    if attrs is not None:
        if not isinstance(attrs, list) or not all(
            isinstance(a, dict)
            and isinstance(a.get("name"), str)
            and a["name"]
            and isinstance(a.get("value"), str)
            for a in attrs
        ):
            raise ValidationError(
                "'otherAttributes' must be a list of {name, value} string objects"
            )
    return data
