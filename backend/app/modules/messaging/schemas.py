"""Request and response models. They mirror ``docs/openapi.json``."""

from datetime import datetime
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")

NotificationType = Literal[
    "message",
    "giveaway_interest",
    "giveaway_selected",
    "giveaway_handed_over",
    "exchange_proposed",
    "exchange_accepted",
    "exchange_rejected",
    "exchange_withdrawn",
    "exchange_closed",
    "exchange_completed",
    "exchange_cancelled",
    "comment",
    "content_removed",
    "account_suspended",
    "account_reinstated",
]


class Page(BaseModel, Generic[T]):
    items: list[T]
    page: int
    page_size: int
    total: int


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: NotificationType
    link: str
    is_read: bool
    created_at: datetime


class UnreadCount(BaseModel):
    count: int


# ---------------------------------------------------------------------------
# Conversations and messages (FR-MP-07, FR-SI-01..04)
# ---------------------------------------------------------------------------


class OwnerCard(BaseModel):
    """Small public user reference used everywhere a person appears."""

    id: int
    display_name: str
    photo_url: str | None
    area: str | None


class ListingCard(BaseModel):
    id: int
    title: str
    type: Literal["sale", "giveaway", "exchange"]
    price: str | None = Field(description="ETB, sale listings only")
    status: Literal["available", "reserved", "unavailable"]
    area: str
    category: str
    thumb_url: str | None
    created_at: datetime


class ConversationCreate(BaseModel):
    listing_id: int


class MessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    sender_id: int
    body: str
    sent_at: datetime
    read_at: datetime | None


class MessageList(BaseModel):
    items: list[MessageOut]


class ConversationOut(BaseModel):
    id: int
    other_user: OwnerCard
    listing: ListingCard | None
    last_message: MessageOut | None
    unread_count: int
    last_message_at: datetime
