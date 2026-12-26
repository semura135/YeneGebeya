"""Tests for set_listing_status (L3, FR-LM-07, NFR-RE-03)."""

from concurrent.futures import ThreadPoolExecutor, TimeoutError

import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.modules.listings.models import Listing
from app.modules.listings.service import (
    InvalidTransition,
    ListingNotFound,
    set_listing_status,
)


def state(db: Session, listing_id: int) -> tuple[str, str | None]:
    row = db.execute(
        select(Listing.status, Listing.closed_reason).where(Listing.id == listing_id)
    ).one()
    return row.status, row.closed_reason


def force_state(db: Session, listing_id: int, status: str, reason: str | None = None):
    db.execute(
        text("UPDATE listings SET status = :s, closed_reason = :r WHERE id = :id"),
        {"s": status, "r": reason, "id": listing_id},
    )


@pytest.mark.parametrize(
    ("type", "start", "new", "reason"),
    [
        ("sale", "available", "reserved", None),
        ("sale", "available", "unavailable", "sold"),
        ("sale", "available", "unavailable", "withdrawn"),
        ("giveaway", "available", "unavailable", "withdrawn"),
        ("giveaway", "reserved", "available", None),
        ("giveaway", "reserved", "unavailable", "given_away"),
        ("exchange", "reserved", "unavailable", "exchanged"),
    ],
)
def test_allowed_transitions(db, make_listing, type, start, new, reason):
    listing_id = make_listing(type)
    force_state(db, listing_id, start)

    set_listing_status(db, listing_id, new, reason)

    assert state(db, listing_id) == (new, reason)


@pytest.mark.parametrize(
    ("type", "start", "start_reason", "new", "reason"),
    [
        # same status, unknown status, and leaving unavailable
        ("sale", "available", None, "available", None),
        ("sale", "reserved", None, "reserved", None),
        ("sale", "available", None, "deleted", None),
        ("sale", "unavailable", "sold", "available", None),
        ("sale", "unavailable", "sold", "reserved", None),
        # missing, unexpected or unknown reason
        ("sale", "available", None, "unavailable", None),
        ("sale", "available", None, "reserved", "sold"),
        ("sale", "available", None, "unavailable", "lost"),
        # reason does not fit the listing type
        ("giveaway", "available", None, "unavailable", "sold"),
        ("sale", "reserved", None, "unavailable", "exchanged"),
        # reason does not fit the move
        ("sale", "reserved", None, "unavailable", "sold"),
        ("sale", "reserved", None, "unavailable", "withdrawn"),
        ("giveaway", "available", None, "unavailable", "given_away"),
    ],
)
def test_refused_transitions_change_nothing(
    db, make_listing, type, start, start_reason, new, reason
):
    listing_id = make_listing(type)
    force_state(db, listing_id, start, start_reason)

    with pytest.raises(InvalidTransition):
        set_listing_status(db, listing_id, new, reason)

    assert state(db, listing_id) == (start, start_reason)


def test_missing_listing(db):
    with pytest.raises(ListingNotFound):
        set_listing_status(db, -1, "reserved")


def test_removed_available_listing_is_not_found(db, make_listing):
    with pytest.raises(ListingNotFound):
        set_listing_status(db, make_listing(removed=True), "reserved")


def test_removed_reserved_listing_can_be_released(db, make_listing):
    listing_id = make_listing(removed=True)
    force_state(db, listing_id, "reserved")

    set_listing_status(db, listing_id, "available")

    assert state(db, listing_id) == ("available", None)


def test_does_not_commit(db, make_listing):
    listing_id = make_listing()
    db.commit()

    set_listing_status(db, listing_id, "reserved")
    db.rollback()

    assert state(db, listing_id) == ("available", None)


def test_reads_fresh_state_not_the_cached_object(db, make_listing):
    listing_id = make_listing()
    cached = db.get(Listing, listing_id)
    force_state(db, listing_id, "reserved")
    assert cached.status == "available"

    with pytest.raises(InvalidTransition):
        set_listing_status(db, listing_id, "reserved")


def test_keeps_callers_unflushed_changes(db, make_listing):
    listing_id = make_listing()
    listing = db.get(Listing, listing_id)
    listing.title = "New title"

    set_listing_status(db, listing_id, "reserved")

    assert listing.title == "New title"


def test_second_reservation_waits_for_the_lock_then_fails(engine, committed_listing):
    def reserve_in_second_session() -> None:
        with Session(engine) as second:
            second.execute(text("SET LOCAL lock_timeout = '10s'"))
            set_listing_status(second, committed_listing, "reserved")
            second.commit()

    with ThreadPoolExecutor(max_workers=1) as pool:
        with Session(engine) as first:
            set_listing_status(first, committed_listing, "reserved")
            future = pool.submit(reserve_in_second_session)
            with pytest.raises(TimeoutError):
                future.result(timeout=0.5)  # blocked by the first session's lock
            first.commit()

        with pytest.raises(InvalidTransition):
            future.result(timeout=10)