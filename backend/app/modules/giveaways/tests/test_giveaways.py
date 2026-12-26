
from sqlalchemy import text


def test_express_interest_and_notify_owner(
    client,
    db,
    make_user,
    make_giveaway,
    as_user,
):
    owner_id = make_user("Owner")
    interested_id = make_user("Interested User")
    listing_id = make_giveaway(owner_id)

    response = client.post(
        f"/api/v1/listings/{listing_id}/interest",
        json={"note": "I would really appreciate this item."},
        headers=as_user(interested_id),
    )

    assert response.status_code == 201
    assert response.json()["note"] == "I would really appreciate this item."
    assert response.json()["selected"] is False
    assert response.json()["user"]["id"] == interested_id

    notification = db.execute(
        text(
            """
            SELECT recipient_id, type, link
            FROM notifications
            WHERE recipient_id = :owner_id
              AND type = 'giveaway_interest'
            """
        ),
        {"owner_id": owner_id},
    ).mappings().one()

    assert notification["recipient_id"] == owner_id
    assert notification["link"] == f"/listings/{listing_id}"


def test_duplicate_interest_is_rejected(
    client,
    make_user,
    make_giveaway,
    as_user,
):
    owner_id = make_user("Owner")
    interested_id = make_user("Interested User")
    listing_id = make_giveaway(owner_id)

    first = client.post(
        f"/api/v1/listings/{listing_id}/interest",
        json={},
        headers=as_user(interested_id),
    )

    second = client.post(
        f"/api/v1/listings/{listing_id}/interest",
        json={},
        headers=as_user(interested_id),
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_owner_cannot_express_interest_in_own_giveaway(
    client,
    make_user,
    make_giveaway,
    as_user,
):
    owner_id = make_user("Owner")
    listing_id = make_giveaway(owner_id)

    response = client.post(
        f"/api/v1/listings/{listing_id}/interest",
        json={},
        headers=as_user(owner_id),
    )

    assert response.status_code == 403


def test_only_owner_can_view_interests(
    client,
    make_user,
    make_giveaway,
    as_user,
):
    owner_id = make_user("Owner")
    interested_id = make_user("Interested User")
    other_id = make_user("Other User")
    listing_id = make_giveaway(owner_id)

    client.post(
        f"/api/v1/listings/{listing_id}/interest",
        json={"note": "Interested"},
        headers=as_user(interested_id),
    )

    owner_response = client.get(
        f"/api/v1/listings/{listing_id}/interests",
        headers=as_user(owner_id),
    )

    other_response = client.get(
        f"/api/v1/listings/{listing_id}/interests",
        headers=as_user(other_id),
    )

    assert owner_response.status_code == 200
    assert len(owner_response.json()) == 1
    assert owner_response.json()[0]["user"]["id"] == interested_id
    assert other_response.status_code == 403


def test_user_can_withdraw_interest(
    client,
    db,
    make_user,
    make_giveaway,
    as_user,
):
    owner_id = make_user("Owner")
    interested_id = make_user("Interested User")
    listing_id = make_giveaway(owner_id)

    client.post(
        f"/api/v1/listings/{listing_id}/interest",
        json={},
        headers=as_user(interested_id),
    )

    response = client.delete(
        f"/api/v1/listings/{listing_id}/interest",
        headers=as_user(interested_id),
    )

    remaining = db.execute(
        text(
            """
            SELECT COUNT(*)
            FROM giveaway_interests
            WHERE listing_id = :listing_id
              AND user_id = :user_id
            """
        ),
        {"listing_id": listing_id, "user_id": interested_id},
    ).scalar_one()

    assert response.status_code == 204
    assert remaining == 0


def test_selected_user_cannot_withdraw(
    client,
    make_user,
    make_giveaway,
    as_user,
):
    owner_id = make_user("Owner")
    interested_id = make_user("Interested User")
    listing_id = make_giveaway(owner_id)

    client.post(
        f"/api/v1/listings/{listing_id}/interest",
        json={},
        headers=as_user(interested_id),
    )

    selection = client.post(
        f"/api/v1/listings/{listing_id}/select-recipient",
        json={"user_id": interested_id},
        headers=as_user(owner_id),
    )

    withdrawal = client.delete(
        f"/api/v1/listings/{listing_id}/interest",
        headers=as_user(interested_id),
    )

    assert selection.status_code == 200
    assert selection.json()["status"] == "reserved"
    assert withdrawal.status_code == 409


def test_owner_can_select_recipient_and_mark_handover(
    client,
    db,
    make_user,
    make_giveaway,
    as_user,
):
    owner_id = make_user("Owner")
    interested_id = make_user("Interested User")
    listing_id = make_giveaway(owner_id)

    client.post(
        f"/api/v1/listings/{listing_id}/interest",
        json={},
        headers=as_user(interested_id),
    )

    selection = client.post(
        f"/api/v1/listings/{listing_id}/select-recipient",
        json={"user_id": interested_id},
        headers=as_user(owner_id),
    )

    assert selection.status_code == 200
    assert selection.json()["status"] == "reserved"

    selected_notification = db.execute(
        text(
            """
            SELECT COUNT(*)
            FROM notifications
            WHERE recipient_id = :user_id
              AND type = 'giveaway_selected'
            """
        ),
        {"user_id": interested_id},
    ).scalar_one()

    assert selected_notification == 1

    handover = client.post(
        f"/api/v1/listings/{listing_id}/handover",
        headers=as_user(owner_id),
    )

    assert handover.status_code == 200
    assert handover.json()["status"] == "unavailable"
    assert handover.json()["closed_reason"] == "given_away"

    handed_over_notification = db.execute(
        text(
            """
            SELECT COUNT(*)
            FROM notifications
            WHERE recipient_id = :user_id
              AND type = 'giveaway_handed_over'
            """
        ),
        {"user_id": interested_id},
    ).scalar_one()

    assert handed_over_notification == 1


def test_owner_can_cancel_selection(
    client,
    db,
    make_user,
    make_giveaway,
    as_user,
):
    owner_id = make_user("Owner")
    interested_id = make_user("Interested User")
    listing_id = make_giveaway(owner_id)

    client.post(
        f"/api/v1/listings/{listing_id}/interest",
        json={},
        headers=as_user(interested_id),
    )

    client.post(
        f"/api/v1/listings/{listing_id}/select-recipient",
        json={"user_id": interested_id},
        headers=as_user(owner_id),
    )

    response = client.post(
        f"/api/v1/listings/{listing_id}/cancel-selection",
        headers=as_user(owner_id),
    )

    selected = db.execute(
        text(
            """
            SELECT selected
            FROM giveaway_interests
            WHERE listing_id = :listing_id
              AND user_id = :user_id
            """
        ),
        {"listing_id": listing_id, "user_id": interested_id},
    ).scalar_one()

    assert response.status_code == 200
    assert response.json()["status"] == "available"
    assert selected is False
