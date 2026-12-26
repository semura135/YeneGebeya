"""API tests for create, edit, close and My Listings (L1, L4)."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.database import get_db
from app.main import app
from app.modules.listings.integration import current_user
from app.modules.listings.models import Listing

CONTRACT = json.loads(
    (Path(__file__).resolve().parents[5] / "docs" / "openapi.json").read_text(
        encoding="utf-8"
    )
)
OPERATIONS = [
    ("/api/v1/listings", "post"),
    ("/api/v1/listings/{listing_id}", "put"),
    ("/api/v1/listings/{listing_id}/close", "post"),
    ("/api/v1/me/listings", "get"),
]


class User:
    def __init__(self, id: int) -> None:
        self.id = id


@pytest.fixture
def client(db):
    def override_db():
        db.commit()  # keep arranged data if the request rolls back
        yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def owned(db, make_listing):
    """Create a listing and sign in as its owner."""

    def factory(type: str = "sale") -> Listing:
        listing = db.get(Listing, make_listing(type))
        app.dependency_overrides[current_user] = lambda: User(listing.owner_id)
        return listing

    return factory


def payload(listing: Listing, **changes) -> dict:
    return {
        "title": "Calculus book",
        "description": "Lightly used textbook",
        "category_id": listing.category_id,
        "area_id": listing.area_id,
        "condition": "good",
        "type": "sale",
        "price": "250.50",
    } | changes


def test_signed_out_is_refused(client):
    response = client.get("/api/v1/me/listings")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"type": "giveaway", "price": None},
        {"type": "exchange", "price": None, "wanted_description": "A calculator"},
    ],
)
def test_create_each_type(client, owned, changes):
    response = client.post("/api/v1/listings", json=payload(owned(), **changes))
    assert response.status_code == 201, response.text
    assert response.json()["status"] == "available"


@pytest.mark.parametrize(
    "changes",
    [
        {"price": None},
        {"price": "1.005"},
        {"price": 0},
        {"type": "giveaway"},
        {"type": "exchange", "price": None},
        {"title": "   "},
        {"category_id": -1},
    ],
)
def test_create_rejects_bad_fields(client, owned, changes):
    response = client.post("/api/v1/listings", json=payload(owned(), **changes))
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_edit_changes_fields_but_not_type(client, owned):
    listing = owned()
    response = client.put(
        f"/api/v1/listings/{listing.id}",
        json={"title": "New title", "type": "giveaway"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["title"] == "New title"
    assert response.json()["type"] == "sale"


def test_edit_cannot_remove_a_sale_price(client, owned):
    response = client.put(f"/api/v1/listings/{owned().id}", json={"price": None})
    assert response.status_code == 422


def test_only_the_owner_can_change_a_listing(client, owned):
    listing = owned()
    app.dependency_overrides[current_user] = lambda: User(listing.owner_id + 1000)
    url = f"/api/v1/listings/{listing.id}"
    assert client.put(url, json={"title": "Hijacked"}).status_code == 403
    assert client.post(f"{url}/close", json={"reason": "sold"}).status_code == 403


def test_close_as_sold_then_no_more_changes(client, owned):
    url = f"/api/v1/listings/{owned().id}"
    response = client.post(f"{url}/close", json={"reason": "sold"})
    assert response.status_code == 200, response.text
    assert response.json()["closed_reason"] == "sold"
    assert client.put(url, json={"title": "Too late"}).status_code == 409
    again = client.post(f"{url}/close", json={"reason": "withdrawn"})
    assert again.status_code == 409


def test_close_errors(client, owned, db):
    giveaway = owned("giveaway")
    url = f"/api/v1/listings/{giveaway.id}/close"
    response = client.post(url, json={"reason": "sold"})
    assert response.json()["error"]["code"] == "WRONG_LISTING_TYPE"

    db.execute(
        text("UPDATE listings SET status = 'reserved' WHERE id = :id"),
        {"id": giveaway.id},
    )
    response = client.post(url, json={"reason": "withdrawn"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "LISTING_RESERVED"


def test_my_listings_filters_by_status(client, owned):
    listing = owned()
    mine = client.get("/api/v1/me/listings?status=available").json()
    assert [item["id"] for item in mine["items"]] == [listing.id]
    assert client.get("/api/v1/me/listings?status=reserved").json()["total"] == 0


def strip(value):
    if isinstance(value, dict):
        return {
            k: strip(v) for k, v in value.items() if k not in {"title", "description"}
        }
    if isinstance(value, list):
        return [strip(v) for v in value]
    return value


@pytest.mark.parametrize(("path", "method"), OPERATIONS)
def test_route_matches_contract(path, method):
    expected = CONTRACT["paths"][path][method]
    actual = app.openapi()["paths"][path][method]
    assert actual["operationId"] == expected["operationId"]
    assert strip(actual.get("parameters", [])) == strip(expected.get("parameters", []))
    assert strip(actual.get("requestBody")) == strip(expected.get("requestBody"))
    assert set(actual["responses"]) == set(expected["responses"])


@pytest.mark.parametrize(
    "name",
    ["ListingCreate", "ListingUpdate", "CloseIn", "ListingDetail", "ViewerActions"],
)
def test_schema_matches_contract(name):
    expected = CONTRACT["components"]["schemas"][name]
    actual = app.openapi()["components"]["schemas"][name]
    assert set(actual.get("required", [])) == set(expected.get("required", []))
    # "title" is a real listing field, so compare property names before stripping.
    assert set(actual["properties"]) == set(expected["properties"])
    for field, shape in expected["properties"].items():
        assert strip(actual["properties"][field]) == strip(shape), field