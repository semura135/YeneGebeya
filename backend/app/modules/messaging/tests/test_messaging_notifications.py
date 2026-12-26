"""Y2: shared notify() service and notification endpoints (FR-SI-09)."""

import pytest

from app.modules.messaging import service
from app.modules.messaging.models import NOTIFICATION_TYPES


def unread(client, headers) -> int:
    response = client.get("/api/v1/notifications/unread-count", headers=headers)
    assert response.status_code == 200
    return response.json()["count"]


def test_proposal_raises_unread_count_by_one_and_read_lowers_it(
    client, db, make_user, as_user
):
    # SRS FR-SI-09 acceptance: receiving a proposal raises the unread count by
    # one; marking it read lowers the count by one.
    owner = make_user()
    headers = as_user(owner)
    service.notify(db, owner, "message", "/messages/1")
    before = unread(client, headers)

    created = service.notify(db, owner, "exchange_proposed", "/exchanges/9")
    assert unread(client, headers) == before + 1

    response = client.post(f"/api/v1/notifications/{created.id}/read", headers=headers)
    assert response.status_code == 204
    assert unread(client, headers) == before


def test_notify_never_commits(db, make_user, monkeypatch):
    user = make_user()

    def forbidden_commit():
        raise AssertionError("notify() must not commit")

    monkeypatch.setattr(db, "commit", forbidden_commit)
    notification = service.notify(db, user, "comment", "/listings/3")
    assert notification.id is not None
    assert notification.is_read is False


@pytest.mark.parametrize("bad_type", ["", "unknown", "MESSAGE"])
def test_notify_rejects_unknown_types(db, make_user, bad_type):
    with pytest.raises(ValueError):
        service.notify(db, make_user(), bad_type, "/listings/1")


@pytest.mark.parametrize(
    "bad_link", ["", "listings/1", "https://evil.example", "//evil.example", "/" * 501]
)
def test_notify_rejects_links_outside_the_app(db, make_user, bad_link):
    with pytest.raises(ValueError):
        service.notify(db, make_user(), "comment", bad_link)


def test_every_contract_type_is_accepted_by_the_database(db, make_user):
    user = make_user()
    for kind in NOTIFICATION_TYPES:
        service.notify(db, user, kind, "/x")
    assert service.unread_notification_count(db, user) == len(NOTIFICATION_TYPES)


def test_list_is_newest_first_paginated_and_private(client, db, make_user, as_user):
    me, other = make_user(), make_user()
    ids = [service.notify(db, me, "comment", f"/listings/{i}").id for i in range(3)]
    service.notify(db, other, "comment", "/listings/99")

    response = client.get(
        "/api/v1/notifications", params={"page_size": 2}, headers=as_user(me)
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert body["page"] == 1
    assert body["page_size"] == 2
    assert [n["id"] for n in body["items"]] == [ids[2], ids[1]]
    assert set(body["items"][0]) == {"id", "type", "link", "is_read", "created_at"}

    second = client.get(
        "/api/v1/notifications",
        params={"page": 2, "page_size": 2},
        headers=as_user(me),
    ).json()
    assert [n["id"] for n in second["items"]] == [ids[0]]


def test_cannot_read_someone_elses_notification(client, db, make_user, as_user):
    owner, intruder = make_user(), make_user()
    notification = service.notify(db, owner, "comment", "/listings/1")

    response = client.post(
        f"/api/v1/notifications/{notification.id}/read", headers=as_user(intruder)
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert service.unread_notification_count(db, owner) == 1


def test_reading_a_missing_notification_is_not_found(client, make_user, as_user):
    response = client.post(
        "/api/v1/notifications/987654321/read", headers=as_user(make_user())
    )
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "NOT_FOUND", "message": "Notification not found."}
    }


def test_marking_read_twice_is_harmless(client, db, make_user, as_user):
    user = make_user()
    notification = service.notify(db, user, "comment", "/listings/1")
    url = f"/api/v1/notifications/{notification.id}/read"
    assert client.post(url, headers=as_user(user)).status_code == 204
    assert client.post(url, headers=as_user(user)).status_code == 204
    assert unread(client, as_user(user)) == 0


def test_read_all_only_touches_my_notifications(client, db, make_user, as_user):
    me, other = make_user(), make_user()
    for _ in range(3):
        service.notify(db, me, "comment", "/listings/1")
    service.notify(db, other, "comment", "/listings/1")

    response = client.post("/api/v1/notifications/read-all", headers=as_user(me))
    assert response.status_code == 204
    assert unread(client, as_user(me)) == 0
    assert unread(client, as_user(other)) == 1


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/api/v1/notifications"),
        ("get", "/api/v1/notifications/unread-count"),
        ("post", "/api/v1/notifications/read-all"),
        ("post", "/api/v1/notifications/1/read"),
    ],
)
def test_signed_out_requests_are_rejected(client, method, path):
    response = getattr(client, method)(path)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_invalid_paging_uses_the_error_envelope(client, make_user, as_user):
    response = client.get(
        "/api/v1/notifications",
        params={"page_size": 101},
        headers=as_user(make_user()),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
