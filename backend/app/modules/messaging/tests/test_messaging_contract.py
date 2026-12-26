"""The messaging routes must match the published contract in docs/openapi.json."""

import json
from pathlib import Path

import pytest

from app.main import app

CONTRACT = json.loads(
    (Path(__file__).resolve().parents[5] / "docs" / "openapi.json").read_text()
)
TAG = "messaging and notifications"
METHODS = {"get", "post", "put", "patch", "delete"}
SCHEMAS = [
    "ConversationCreate",
    "ConversationOut",
    "ListingCard",
    "MessageIn",
    "MessageList",
    "MessageOut",
    "NotificationOut",
    "OwnerCard",
    "Page_ConversationOut_",
    "Page_NotificationOut_",
    "UnreadCount",
]


def contract_operations():
    for path, item in CONTRACT["paths"].items():
        for method, operation in item.items():
            if method in METHODS and TAG in operation.get("tags", []):
                yield path, method


def strip(value):
    """Drop presentation-only keys so only the shape is compared."""
    if isinstance(value, dict):
        return {
            key: strip(item)
            for key, item in value.items()
            if key not in {"title", "description"}
        }
    if isinstance(value, list):
        return [strip(item) for item in value]
    return value


@pytest.fixture(scope="module")
def generated():
    return app.openapi()


def test_contract_lists_nine_messaging_operations():
    assert len(list(contract_operations())) == 9


@pytest.mark.parametrize(("path", "method"), list(contract_operations()))
def test_operation_matches_contract(generated, path, method):
    expected = CONTRACT["paths"][path][method]
    actual = generated["paths"].get(path, {}).get(method)
    assert actual is not None, f"{method.upper()} {path} is not implemented"

    assert actual["operationId"] == expected["operationId"]
    assert strip(actual.get("parameters", [])) == strip(expected.get("parameters", []))
    assert strip(actual.get("requestBody")) == strip(expected.get("requestBody"))
    assert set(actual["responses"]) == set(expected["responses"])
    for code, response in expected["responses"].items():
        assert strip(actual["responses"][code].get("content")) == strip(
            response.get("content")
        ), f"response {code} differs"


@pytest.mark.parametrize("name", SCHEMAS)
def test_schema_matches_contract(generated, name):
    expected = CONTRACT["components"]["schemas"][name]
    actual = generated["components"]["schemas"][name]
    assert set(actual.get("required", [])) == set(expected.get("required", []))
    assert strip(actual["properties"]) == strip(expected["properties"])
