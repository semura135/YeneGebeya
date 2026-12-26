from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.listings.errors import Forbidden, ListingNotFound
from app.modules.listings.integration import media_url
from app.modules.listings.models import Listing
from app.modules.listings.refs import areas, users
from app.modules.listings.service import set_listing_status
from app.modules.messaging.service import notify

from .errors import (
    AlreadyExpressedInterest,
    InvalidGiveaway,
    InvalidGiveawayAction,
    ItemNotAvailable,
)
from .models import GiveawayInterest


def _get_listing(db: Session, listing_id: int) -> Listing:
    listing = db.scalar(
        select(Listing)
        .where(Listing.id == listing_id)
        .with_for_update()
    )

    if listing is None or listing.removed:
        raise ListingNotFound()

    if listing.type != "giveaway":
        raise InvalidGiveaway()

    return listing


def _require_owner(listing: Listing, user_id: int) -> None:
    if listing.owner_id != user_id:
        raise Forbidden()


def _require_available(listing: Listing) -> None:
    if listing.status != "available":
        raise ItemNotAvailable()


def _get_user_card(db: Session, user_id: int) -> dict:
    statement = (
        select(
            users.c.id,
            users.c.display_name,
            users.c.photo_path,
            areas.c.name.label("area"),
        )
        .select_from(users.outerjoin(areas, users.c.area_id == areas.c.id))
        .where(users.c.id == user_id)
    )

    profile = db.execute(statement).mappings().one_or_none()

    if profile is None:
        raise ListingNotFound()

    return {
        "id": profile["id"],
        "display_name": profile["display_name"],
        "photo_url": media_url(profile["photo_path"]),
        "area": profile["area"],
    }


def _interest_response(db: Session, interest: GiveawayInterest) -> dict:
    return {
        "id": interest.id,
        "note": interest.note,
        "selected": interest.selected,
        "created_at": interest.created_at,
        "user": _get_user_card(db, interest.user_id),
    }


def express_interest(
    db: Session,
    listing_id: int,
    user_id: int,
    note: str | None = None,
) -> dict:
    listing = _get_listing(db, listing_id)
    _require_available(listing)

    if listing.owner_id == user_id:
        raise Forbidden("You cannot express interest in your own giveaway.")

    existing = db.scalar(
        select(GiveawayInterest).where(
            GiveawayInterest.listing_id == listing_id,
            GiveawayInterest.user_id == user_id,
        )
    )

    if existing is not None:
        raise AlreadyExpressedInterest()

    interest = GiveawayInterest(
        listing_id=listing_id,
        user_id=user_id,
        note=note,
    )

    try:
        with db.begin_nested():
            db.add(interest)
            db.flush()
    except IntegrityError:
        existing = db.scalar(
            select(GiveawayInterest).where(
                GiveawayInterest.listing_id == listing_id,
                GiveawayInterest.user_id == user_id,
            )
        )

        if existing is not None:
            raise AlreadyExpressedInterest() from None

        raise

    notify(
        db,
        listing.owner_id,
        "giveaway_interest",
        f"/listings/{listing_id}",
    )

    db.refresh(interest)
    return _interest_response(db, interest)


def withdraw_interest(
    db: Session,
    listing_id: int,
    user_id: int,
) -> None:
    listing = _get_listing(db, listing_id)

    interest = db.scalar(
        select(GiveawayInterest)
        .where(
            GiveawayInterest.listing_id == listing_id,
            GiveawayInterest.user_id == user_id,
        )
        .with_for_update()
    )

    if interest is None:
        raise InvalidGiveawayAction(
            "You have not expressed interest in this giveaway."
        )

    if interest.selected or listing.status == "reserved":
        raise InvalidGiveawayAction(
            "You cannot withdraw after a recipient has been selected."
        )

    if listing.status != "available":
        raise ItemNotAvailable()

    db.delete(interest)
    db.flush()


def list_interests(
    db: Session,
    listing_id: int,
    user_id: int,
) -> list[dict]:
    listing = _get_listing(db, listing_id)
    _require_owner(listing, user_id)

    interests = db.scalars(
        select(GiveawayInterest)
        .where(GiveawayInterest.listing_id == listing_id)
        .order_by(GiveawayInterest.created_at.desc())
    ).all()

    return [
        _interest_response(db, interest)
        for interest in interests
    ]


def select_recipient(
    db: Session,
    listing_id: int,
    owner_id: int,
    recipient_id: int,
) -> dict:
    listing = _get_listing(db, listing_id)
    _require_owner(listing, owner_id)
    _require_available(listing)

    interest = db.scalar(
        select(GiveawayInterest)
        .where(
            GiveawayInterest.listing_id == listing_id,
            GiveawayInterest.user_id == recipient_id,
        )
        .with_for_update()
    )

    if interest is None:
        raise InvalidGiveawayAction(
            "That user has not expressed interest in this giveaway."
        )

    if interest.selected:
        raise InvalidGiveawayAction(
            "A recipient has already been selected."
        )

    interest.selected = True
    db.flush()

    updated = set_listing_status(db, listing_id, "reserved")

    notify(
        db,
        recipient_id,
        "giveaway_selected",
        f"/listings/{listing_id}",
    )

    return {
        "id": updated.id,
        "status": updated.status,
        "closed_reason": updated.closed_reason,
    }


def mark_handed_over(
    db: Session,
    listing_id: int,
    owner_id: int,
) -> dict:
    listing = _get_listing(db, listing_id)
    _require_owner(listing, owner_id)

    if listing.status != "reserved":
        raise InvalidGiveawayAction(
            "Select a recipient before marking the giveaway as handed over."
        )

    selected = db.scalar(
        select(GiveawayInterest).where(
            GiveawayInterest.listing_id == listing_id,
            GiveawayInterest.selected.is_(True),
        )
    )

    if selected is None:
        raise InvalidGiveawayAction(
            "No recipient has been selected for this giveaway."
        )

    updated = set_listing_status(
        db,
        listing_id,
        "unavailable",
        "given_away",
    )

    notify(
        db,
        selected.user_id,
        "giveaway_handed_over",
        f"/listings/{listing_id}",
    )

    return {
        "id": updated.id,
        "status": updated.status,
        "closed_reason": updated.closed_reason,
    }


def cancel_selection(
    db: Session,
    listing_id: int,
    owner_id: int,
) -> dict:
    listing = _get_listing(db, listing_id)
    _require_owner(listing, owner_id)

    if listing.status != "reserved":
        raise InvalidGiveawayAction(
            "There is no active recipient selection to cancel."
        )

    selected = db.scalar(
        select(GiveawayInterest)
        .where(
            GiveawayInterest.listing_id == listing_id,
            GiveawayInterest.selected.is_(True),
        )
        .with_for_update()
    )

    if selected is None:
        raise InvalidGiveawayAction(
            "No selected recipient was found."
        )

    selected.selected = False
    db.flush()

    updated = set_listing_status(db, listing_id, "available")

    return {
        "id": updated.id,
        "status": updated.status,
        "closed_reason": updated.closed_reason,
    }
