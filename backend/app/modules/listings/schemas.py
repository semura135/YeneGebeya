"""Request and response models. They mirror ``docs/openapi.json``.

``ErrorResponse``, ``ListingCard``, ``OwnerCard`` and ``Page`` are imported
from messaging, which defined them first. A second class with the same name
would rename both in the generated OpenAPI. They belong in ``core/``.
"""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.messaging.schemas import ErrorResponse, ListingCard, OwnerCard, Page

__all__ = [
    "CloseIn",
    "ErrorResponse",
    "ImageOut",
    "ListingCard",
    "ListingCreate",
    "ListingDetail",
    "ListingUpdate",
    "MyInterest",
    "OwnerCard",
    "Page",
    "Status",
    "ViewerActions",
]

Condition = Literal["new", "like_new", "good", "fair"]
ListingType = Literal["sale", "giveaway", "exchange"]
Status = Literal["available", "reserved", "unavailable"]
ClosedReason = Literal["sold", "given_away", "exchanged", "withdrawn"]


class ListingCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=3, max_length=100)
    description: str = Field(min_length=10, max_length=2000)
    category_id: int
    condition: Condition
    type: ListingType
    area_id: int
    price: Decimal | None = Field(default=None, gt=0, le=1000000)
    wanted_description: str | None = Field(default=None, max_length=500)


class ListingUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=3, max_length=100)
    description: str | None = Field(default=None, min_length=10, max_length=2000)
    category_id: int | None = None
    condition: Condition | None = None
    area_id: int | None = None
    price: Decimal | None = Field(default=None, gt=0, le=1000000)
    wanted_description: str | None = Field(default=None, max_length=500)


class CloseIn(BaseModel):
    reason: Literal["sold", "withdrawn"]


class ImageOut(BaseModel):
    id: int
    url: str
    thumb_url: str
    position: int = Field(ge=1, le=5)


class MyInterest(BaseModel):
    exists: bool
    selected: bool


class ViewerActions(BaseModel):
    can_edit: bool
    can_express_interest: bool
    can_withdraw_interest: bool
    can_propose_exchange: bool
    can_message: bool
    can_comment: bool
    can_report: bool


class ListingDetail(BaseModel):
    id: int
    title: str
    type: ListingType
    price: str | None = Field(description="ETB, sale listings only")
    status: Status
    area: str
    category: str
    thumb_url: str | None
    created_at: datetime
    description: str
    condition: Condition
    wanted_description: str | None
    closed_reason: ClosedReason | None
    images: list[ImageOut]
    owner: OwnerCard
    interest_count: int = Field(description="giveaways only; 0 otherwise")
    viewer_actions: ViewerActions
    my_interest: MyInterest | None