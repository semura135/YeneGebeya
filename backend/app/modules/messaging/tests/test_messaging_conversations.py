"""Y1: conversations and messages (FR-MP-07, FR-SI-01, 02, 04; BR-06)."""

import pytest
from sqlalchemy import text

from app.modules.messaging import service

API = "/api/v1"


def open_chat(client, headers, listing_id):
    return client.post(
        f"{API}/conversations", json={"listing_id": listing_id}, headers=headers
    )


def send(client, headers, conversation_id, body):
    return client.post(
        f"{API}/conversations/{conversation_id}/messages",
        json={"body": body},
        headers=headers,
    )


def conversations(client, headers, **params):
    response = client.get(f"{API}/conversations", params=params, headers=headers)
    assert response.status_code == 200
    return response.json()


@pytest.fixture
def chat(client, make_user, make_listing, as_user):
    """A buyer who opened a conversation about the seller's listing."""
    seller = make_user("Hana M.")
    buyer = make_user("Abel K.")
    listing = make_listing(seller, title="Winter jacket", thumb="thumbs/jacket.jpg")
    response = open_chat(client, as_user(buyer), listing)
    assert response.status_code == 200
    return {
        "seller": seller,
        "buyer": buyer,
        "listing": listing,
        "id": response.json()["id"],
    }


def test_new_conversation_shows_listing_title_and_thumbnail(chat, client, as_user):
    # FR-MP-07 acceptance criterion.
    response = open_chat(client, as_user(chat["buyer"]), chat["listing"])
    body = response.json()
    assert body["listing"]["id"] == chat["listing"]
    assert body["listing"]["title"] == "Winter jacket"
    assert body["listing"]["thumb_url"].endswith("/thumbs/jacket.jpg")
    assert body["listing"]["price"] == "1500.00"
    assert body["other_user"]["id"] == chat["seller"]
    assert body["other_user"]["display_name"] == "Hana M."
    assert body["last_message"] is None
    assert body["unread_count"] == 0


def test_reopening_returns_the_same_conversation(chat, client, as_user):
    # BR-06: one conversation per pair of users per listing.
    again = open_chat(client, as_user(chat["buyer"]), chat["listing"])
    assert again.json()["id"] == chat["id"]


def test_each_listing_and_each_buyer_gets_its_own_conversation(
    chat, client, make_user, make_listing, as_user
):
    other_listing = make_listing(chat["seller"], title="Desk lamp")
    other_buyer = make_user()
    ids = {
        chat["id"],
        open_chat(client, as_user(chat["buyer"]), other_listing).json()["id"],
        open_chat(client, as_user(other_buyer), chat["listing"]).json()["id"],
    }
    assert len(ids) == 3


def test_participants_are_stored_low_id_first(chat, db):
    row = db.execute(
        text("SELECT user_a_id, user_b_id FROM conversations WHERE id = :id"),
        {"id": chat["id"]},
    ).one()
    assert row.user_a_id < row.user_b_id
    assert {row.user_a_id, row.user_b_id} == {chat["seller"], chat["buyer"]}


def test_cannot_message_about_own_listing(chat, client, as_user):
    response = open_chat(client, as_user(chat["seller"]), chat["listing"])
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_missing_or_removed_listing_is_not_found(
    client, make_user, make_listing, as_user
):
    removed = make_listing(make_user(), removed=True)
    headers = as_user(make_user())
    for listing_id in (removed, 987654321):
        response = open_chat(client, headers, listing_id)
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "NOT_FOUND"


def test_messages_are_exchanged_in_order(chat, client, as_user):
    buyer, seller = as_user(chat["buyer"]), as_user(chat["seller"])
    first = send(client, buyer, chat["id"], "Hi, I would love the jacket.")
    assert first.status_code == 201
    assert first.json()["sender_id"] == chat["buyer"]
    assert first.json()["read_at"] is None
    send(client, seller, chat["id"], "Sure. Arat Kilo gate tomorrow at 4?")

    response = client.get(f"{API}/conversations/{chat['id']}/messages", headers=seller)
    assert response.status_code == 200
    assert [m["body"] for m in response.json()["items"]] == [
        "Hi, I would love the jacket.",
        "Sure. Arat Kilo gate tomorrow at 4?",
    ]


def test_message_text_is_trimmed_and_stored_literally(chat, client, as_user):
    payload = "  <script>alert(1)</script>'; DROP TABLE messages; --  "
    response = send(client, as_user(chat["buyer"]), chat["id"], payload)
    assert response.status_code == 201
    assert response.json()["body"] == payload.strip()


@pytest.mark.parametrize("body", ["", "   \n\t ", "x" * 2001])
def test_empty_or_too_long_messages_are_rejected(chat, client, as_user, body):
    response = send(client, as_user(chat["buyer"]), chat["id"], body)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_only_the_two_participants_can_use_a_conversation(
    chat, client, make_user, as_user
):
    # FR-SI-01 acceptance: only the two participants can read it through the API.
    send(client, as_user(chat["buyer"]), chat["id"], "Private")
    intruder = as_user(make_user())
    base = f"{API}/conversations/{chat['id']}"
    for response in (
        client.get(f"{base}/messages", headers=intruder),
        client.post(f"{base}/messages", json={"body": "hi"}, headers=intruder),
        client.post(f"{base}/read", headers=intruder),
    ):
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "FORBIDDEN"
    assert conversations(client, intruder)["total"] == 0


def test_missing_conversation_is_not_found(client, make_user, as_user):
    response = client.get(
        f"{API}/conversations/987654321/messages", headers=as_user(make_user())
    )
    assert response.status_code == 404


def test_new_message_moves_conversation_to_top_with_one_unread(
    chat, client, make_user, make_listing, as_user
):
    # FR-SI-02 acceptance criterion.
    seller = as_user(chat["seller"])
    other_buyer = make_user("Mimi T.")
    later = open_chat(client, as_user(other_buyer), make_listing(chat["seller"]))
    send(client, as_user(chat["buyer"]), chat["id"], "First thread")
    send(client, as_user(other_buyer), later.json()["id"], "Second thread")
    assert conversations(client, seller)["items"][0]["id"] == later.json()["id"]

    send(client, as_user(chat["buyer"]), chat["id"], "Is it still available?")
    items = conversations(client, seller)["items"]
    assert items[0]["id"] == chat["id"]
    assert items[0]["unread_count"] == 2
    assert items[0]["other_user"]["display_name"] == "Abel K."
    assert items[0]["last_message"]["body"] == "Is it still available?"
    assert items[1]["unread_count"] == 1


def test_conversation_list_is_paginated(chat, client, make_listing, as_user):
    buyer = as_user(chat["buyer"])
    send(client, buyer, chat["id"], "one")
    second = open_chat(client, buyer, make_listing(chat["seller"])).json()["id"]
    send(client, buyer, second, "two")

    page = conversations(client, buyer, page=2, page_size=1)
    assert page["total"] == 2
    assert [c["id"] for c in page["items"]] == [chat["id"]]


def test_conversations_without_messages_are_not_listed(chat, client, as_user):
    assert conversations(client, as_user(chat["seller"]))["total"] == 0
    assert conversations(client, as_user(chat["buyer"]))["total"] == 0


def test_my_own_messages_are_not_unread_for_me(chat, client, as_user):
    send(client, as_user(chat["buyer"]), chat["id"], "Hello")
    (mine,) = conversations(client, as_user(chat["buyer"]))["items"]
    assert mine["unread_count"] == 0


def test_opening_marks_messages_read(chat, client, db, as_user):
    # FR-SI-04 acceptance: the unread count drops to zero after opening.
    buyer, seller = as_user(chat["buyer"]), as_user(chat["seller"])
    send(client, buyer, chat["id"], "one")
    send(client, buyer, chat["id"], "two")
    send(client, seller, chat["id"], "reply")
    assert conversations(client, seller)["items"][0]["unread_count"] == 2

    response = client.post(f"{API}/conversations/{chat['id']}/read", headers=seller)
    assert response.status_code == 204
    assert conversations(client, seller)["items"][0]["unread_count"] == 0
    # The seller's own reply stays unread for the buyer.
    assert conversations(client, buyer)["items"][0]["unread_count"] == 1
    messages = client.get(
        f"{API}/conversations/{chat['id']}/messages", headers=seller
    ).json()["items"]
    assert all(m["read_at"] for m in messages if m["sender_id"] == chat["buyer"])


def test_new_messages_notify_the_recipient_once_per_unread_thread(
    chat, client, db, as_user
):
    # FR-SI-09: relevant new messages raise a notification.
    buyer, seller = as_user(chat["buyer"]), as_user(chat["seller"])
    send(client, buyer, chat["id"], "one")
    send(client, buyer, chat["id"], "two")
    assert service.unread_notification_count(db, chat["seller"]) == 1
    assert service.unread_notification_count(db, chat["buyer"]) == 0

    (notification,) = client.get(f"{API}/notifications", headers=seller).json()["items"]
    assert notification["type"] == "message"
    assert notification["link"] == f"/messages/{chat['id']}"

    # Opening the conversation also clears its message notification.
    client.post(f"{API}/conversations/{chat['id']}/read", headers=seller)
    assert service.unread_notification_count(db, chat["seller"]) == 0

    send(client, buyer, chat["id"], "three")
    assert service.unread_notification_count(db, chat["seller"]) == 1


def test_responses_never_expose_email(chat, client, as_user):
    send(client, as_user(chat["buyer"]), chat["id"], "Hello")
    for headers in (as_user(chat["buyer"]), as_user(chat["seller"])):
        assert "@" not in client.get(f"{API}/conversations", headers=headers).text


def test_removed_listing_is_hidden_from_existing_conversation(
    chat, client, db, as_user
):
    send(client, as_user(chat["buyer"]), chat["id"], "Hello")
    db.execute(
        text("UPDATE listings SET removed = true WHERE id = :id"),
        {"id": chat["listing"]},
    )
    (item,) = conversations(client, as_user(chat["seller"]))["items"]
    assert item["listing"] is None


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/conversations"),
        ("post", "/conversations"),
        ("get", "/conversations/1/messages"),
        ("post", "/conversations/1/messages"),
        ("post", "/conversations/1/read"),
    ],
)
def test_signed_out_requests_are_rejected(client, method, path):
    kwargs = {"json": {"listing_id": 1, "body": "hi"}} if method == "post" else {}
    response = getattr(client, method)(f"{API}{path}", **kwargs)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
