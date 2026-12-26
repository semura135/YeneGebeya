"""Y3: polling for new messages (FR-SI-03) and suspension checks."""

import pytest
from sqlalchemy import text

from app.modules.messaging import service

API = "/api/v1"


@pytest.fixture
def chat(client, make_user, make_listing, as_user):
    seller, buyer = make_user("Seller"), make_user("Buyer")
    listing = make_listing(seller)
    response = client.post(
        f"{API}/conversations", json={"listing_id": listing}, headers=as_user(buyer)
    )
    assert response.status_code == 200
    return {
        "seller": seller,
        "buyer": buyer,
        "listing": listing,
        "id": response.json()["id"],
    }


def send(client, headers, conversation_id, body):
    return client.post(
        f"{API}/conversations/{conversation_id}/messages",
        json={"body": body},
        headers=headers,
    )


def poll(client, headers, conversation_id, after_id=0):
    response = client.get(
        f"{API}/conversations/{conversation_id}/messages",
        params={"after_id": after_id},
        headers=headers,
    )
    assert response.status_code == 200
    return response.json()["items"]


def set_status(db, user_id, status):
    db.execute(
        text(
            "UPDATE users SET status = :status, suspension_reason = :reason "
            "WHERE id = :id"
        ),
        {
            "status": status,
            "reason": "test" if status == "suspended" else None,
            "id": user_id,
        },
    )


def test_poll_returns_only_messages_after_the_last_seen_id(chat, client, as_user):
    # FR-SI-03 acceptance: a message sent from a second browser appears on the
    # next poll of the open conversation.
    buyer, seller = as_user(chat["buyer"]), as_user(chat["seller"])
    send(client, buyer, chat["id"], "Is it available?")
    seen = poll(client, seller, chat["id"])
    assert [m["body"] for m in seen] == ["Is it available?"]
    last_id = seen[-1]["id"]

    assert poll(client, seller, chat["id"], last_id) == []

    send(client, buyer, chat["id"], "I can come at 4.")
    new = poll(client, seller, chat["id"], last_id)
    assert [m["body"] for m in new] == ["I can come at 4."]
    assert new[0]["id"] > last_id


def test_polling_does_not_mark_messages_read(chat, client, as_user):
    buyer, seller = as_user(chat["buyer"]), as_user(chat["seller"])
    send(client, buyer, chat["id"], "Hello")
    poll(client, seller, chat["id"])
    poll(client, seller, chat["id"])
    items = client.get(f"{API}/conversations", headers=seller).json()["items"]
    assert items[0]["unread_count"] == 1
    assert poll(client, seller, chat["id"])[0]["read_at"] is None


def test_poll_returns_bounded_batches(chat, client, db, as_user, monkeypatch):
    monkeypatch.setattr(service, "MAX_POLL_BATCH", 2)
    buyer = as_user(chat["buyer"])
    for body in ("a", "b", "c"):
        send(client, buyer, chat["id"], body)

    first = poll(client, buyer, chat["id"])
    assert [m["body"] for m in first] == ["a", "b"]
    rest = poll(client, buyer, chat["id"], first[-1]["id"])
    assert [m["body"] for m in rest] == ["c"]


def test_negative_after_id_is_rejected(chat, client, as_user):
    response = client.get(
        f"{API}/conversations/{chat['id']}/messages",
        params={"after_id": -1},
        headers=as_user(chat["buyer"]),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_cannot_start_a_conversation_with_a_suspended_owner(
    client, make_user, make_listing, as_user
):
    listing = make_listing(make_user(status="suspended"))
    response = client.post(
        f"{API}/conversations",
        json={"listing_id": listing},
        headers=as_user(make_user()),
    )
    assert response.status_code == 403
    assert response.json() == {
        "error": {
            "code": "USER_NOT_AVAILABLE",
            "message": "This user is not available.",
        }
    }


def test_cannot_message_a_suspended_user(chat, client, db, as_user):
    buyer = as_user(chat["buyer"])
    send(client, buyer, chat["id"], "Before suspension")
    set_status(db, chat["seller"], "suspended")
    unread_before = service.unread_notification_count(db, chat["seller"])

    response = send(client, buyer, chat["id"], "After suspension")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "USER_NOT_AVAILABLE"
    assert [m["body"] for m in poll(client, buyer, chat["id"])] == ["Before suspension"]
    assert service.unread_notification_count(db, chat["seller"]) == unread_before


def test_history_stays_readable_and_reinstatement_restores_messaging(
    chat, client, db, as_user
):
    buyer = as_user(chat["buyer"])
    send(client, buyer, chat["id"], "Hello")
    set_status(db, chat["seller"], "suspended")
    assert len(poll(client, buyer, chat["id"])) == 1
    assert client.get(f"{API}/conversations", headers=buyer).json()["total"] == 1

    set_status(db, chat["seller"], "active")
    assert send(client, buyer, chat["id"], "Welcome back").status_code == 201
