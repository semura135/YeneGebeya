from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.listings.integration import (
    CurrentUser,
    EnvelopeRoute,
    current_user,
    transaction,
)

from . import service
from .schemas import (
    InterestIn,
    InterestOut,
    ListingStatusOut,
    SelectIn,
)

router = APIRouter(
    prefix="/listings/{listing_id}",
    tags=["giveaways"],
    route_class=EnvelopeRoute,
)

Db = Annotated[Session, Depends(get_db)]
User = Annotated[CurrentUser, Depends(current_user)]


@router.post(
    "/interest",
    response_model=InterestOut,
    status_code=status.HTTP_201_CREATED,
)
def express_interest(
    listing_id: int,
    payload: InterestIn,
    db: Db,
    user: User,
):
    with transaction(db):
        return service.express_interest(
            db,
            listing_id,
            user.id,
            payload.note,
        )


@router.delete(
    "/interest",
    status_code=status.HTTP_204_NO_CONTENT,
)
def withdraw_interest(
    listing_id: int,
    db: Db,
    user: User,
):
    with transaction(db):
        service.withdraw_interest(db, listing_id, user.id)

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/interests",
    response_model=list[InterestOut],
)
def list_interests(
    listing_id: int,
    db: Db,
    user: User,
):
    return service.list_interests(db, listing_id, user.id)


@router.post(
    "/select-recipient",
    response_model=ListingStatusOut,
)
def select_recipient(
    listing_id: int,
    payload: SelectIn,
    db: Db,
    user: User,
):
    with transaction(db):
        return service.select_recipient(
            db,
            listing_id,
            user.id,
            payload.user_id,
        )


@router.post(
    "/handover",
    response_model=ListingStatusOut,
)
def mark_handed_over(
    listing_id: int,
    db: Db,
    user: User,
):
    with transaction(db):
        return service.mark_handed_over(
            db,
            listing_id,
            user.id,
        )


@router.post(
    "/cancel-selection",
    response_model=ListingStatusOut,
)
def cancel_selection(
    listing_id: int,
    db: Db,
    user: User,
):
    with transaction(db):
        return service.cancel_selection(
            db,
            listing_id,
            user.id,
        )