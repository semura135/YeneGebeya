"""HTTP routes for listings. Thin: validate, call the service, return."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db

from . import service
from .integration import CurrentUser, EnvelopeRoute, current_user, transaction
from .schemas import (
    CloseIn,
    ErrorResponse,
    ListingCard,
    ListingCreate,
    ListingDetail,
    ListingUpdate,
    Page,
    Status,
)

ERROR_RESPONSES = {
    401: {"model": ErrorResponse, "description": "Unauthorized"},
    403: {"model": ErrorResponse, "description": "Forbidden"},
    404: {"model": ErrorResponse, "description": "Not Found"},
    409: {"model": ErrorResponse, "description": "Conflict"},
    422: {"model": ErrorResponse, "description": "Unprocessable Entity"},
}

router = APIRouter(
    tags=["listings"], route_class=EnvelopeRoute, responses=ERROR_RESPONSES
)

Db = Annotated[Session, Depends(get_db)]
User = Annotated[CurrentUser, Depends(current_user)]


@router.post(
    "/listings",
    operation_id="create_listing",
    status_code=status.HTTP_201_CREATED,
    response_model=ListingDetail,
)
def create_listing(db: Db, user: User, payload: ListingCreate) -> ListingDetail:
    with transaction(db):
        listing = service.create_listing(db, user.id, payload)
        result = service.owner_detail(db, listing)
    return result


@router.put(
    "/listings/{listing_id}",
    operation_id="update_listing",
    response_model=ListingDetail,
)
def update_listing(
    db: Db, user: User, listing_id: int, payload: ListingUpdate
) -> ListingDetail:
    with transaction(db):
        listing = service.update_listing(db, user.id, listing_id, payload)
        result = service.owner_detail(db, listing)
    return result


@router.post(
    "/listings/{listing_id}/close",
    operation_id="close_listing",
    response_model=ListingDetail,
)
def close_listing(
    db: Db, user: User, listing_id: int, payload: CloseIn
) -> ListingDetail:
    with transaction(db):
        listing = service.close_listing(db, user.id, listing_id, payload.reason)
        result = service.owner_detail(db, listing)
    return result


@router.get(
    "/me/listings",
    operation_id="list_my_listings",
    response_model=Page[ListingCard],
)
def list_my_listings(
    db: Db,
    user: User,
    status_filter: Annotated[Status | None, Query(alias="status")] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Page[ListingCard]:
    items, total = service.list_my_listings(db, user.id, status_filter, page, page_size)
    return Page[ListingCard](items=items, page=page, page_size=page_size, total=total)