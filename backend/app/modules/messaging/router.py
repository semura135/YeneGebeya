"""HTTP routes for messaging and notifications. Thin: validate, call, return."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db

from . import service
from .integration import CurrentUser, EnvelopeRoute, current_user, transaction
from .schemas import (
    ConversationCreate,
    ConversationOut,
    ErrorResponse,
    MessageIn,
    MessageList,
    MessageOut,
    NotificationOut,
    Page,
    UnreadCount,
)

ERROR_RESPONSES = {
    401: {"model": ErrorResponse, "description": "Unauthorized"},
    403: {"model": ErrorResponse, "description": "Forbidden"},
    404: {"model": ErrorResponse, "description": "Not Found"},
    409: {"model": ErrorResponse, "description": "Conflict"},
    422: {"model": ErrorResponse, "description": "Unprocessable Entity"},
}

router = APIRouter(
    tags=["messaging and notifications"],
    route_class=EnvelopeRoute,
    responses=ERROR_RESPONSES,
)

Db = Annotated[Session, Depends(get_db)]
User = Annotated[CurrentUser, Depends(current_user)]
PageNo = Annotated[int, Query(ge=1)]
PageSize = Annotated[int, Query(ge=1, le=100)]
ConversationId = Annotated[int, Path()]
AfterId = Annotated[
    int, Query(ge=0, description="Return messages with id greater than this")
]


# ---------------------------------------------------------------------------
# Conversations and messages (FR-MP-07, FR-SI-01..04)
# ---------------------------------------------------------------------------


@router.get(
    "/conversations",
    operation_id="list_conversations",
    summary="List Conversations",
    description="Most recent first.",
    response_model=Page[ConversationOut],
)
def list_conversations(
    db: Db, user: User, page: PageNo = 1, page_size: PageSize = 20
) -> Page[ConversationOut]:
    items, total = service.list_conversations(db, user.id, page, page_size)
    return Page[ConversationOut](
        items=items, page=page, page_size=page_size, total=total
    )


@router.post(
    "/conversations",
    operation_id="open_conversation",
    summary="Open Conversation",
    description=(
        "Get-or-create the conversation with the listing's owner. "
        "Errors: FORBIDDEN (403, your own listing),\n"
        "USER_NOT_AVAILABLE (403, owner suspended)."
    ),
    response_model=ConversationOut,
)
def open_conversation(
    db: Db, user: User, payload: ConversationCreate
) -> ConversationOut:
    with transaction(db):
        conversation = service.open_conversation(db, user.id, payload.listing_id)
    return conversation


@router.get(
    "/conversations/{conversation_id}/messages",
    operation_id="poll_messages",
    summary="Poll Messages",
    description=(
        "Participants only. Poll every 10 s or less while the conversation is "
        "open. Read-only: it does NOT mark messages read."
    ),
    response_model=MessageList,
)
def poll_messages(
    db: Db, user: User, conversation_id: ConversationId, after_id: AfterId = 0
) -> MessageList:
    messages = service.list_messages(db, user.id, conversation_id, after_id)
    return MessageList(items=[MessageOut.model_validate(m) for m in messages])


@router.post(
    "/conversations/{conversation_id}/messages",
    operation_id="send_message",
    summary="Send Message",
    description="Errors: USER_NOT_AVAILABLE (403, other user suspended).",
    status_code=status.HTTP_201_CREATED,
    response_model=MessageOut,
)
def send_message(
    db: Db, user: User, conversation_id: ConversationId, payload: MessageIn
) -> MessageOut:
    with transaction(db):
        message = service.send_message(db, user.id, conversation_id, payload.body)
        result = MessageOut.model_validate(message)
    return result


@router.post(
    "/conversations/{conversation_id}/read",
    operation_id="mark_conversation_read",
    summary="Mark Read",
    description=(
        "Call when the user opens the conversation (separate from polling so "
        "prefetching cannot mark messages read)."
    ),
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def mark_conversation_read(
    db: Db, user: User, conversation_id: ConversationId
) -> Response:
    with transaction(db):
        service.mark_conversation_read(db, user.id, conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Notifications (FR-SI-09)
# ---------------------------------------------------------------------------


@router.get(
    "/notifications",
    operation_id="list_notifications",
    summary="List Notifications",
    response_model=Page[NotificationOut],
)
def list_notifications(
    db: Db, user: User, page: PageNo = 1, page_size: PageSize = 20
) -> Page[NotificationOut]:
    items, total = service.list_notifications(db, user.id, page, page_size)
    return Page[NotificationOut](
        items=[NotificationOut.model_validate(n) for n in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get(
    "/notifications/unread-count",
    operation_id="unread_notification_count",
    summary="Unread Count",
    description="Poll every 30 s for the badge.",
    response_model=UnreadCount,
)
def unread_notification_count(db: Db, user: User) -> UnreadCount:
    return UnreadCount(count=service.unread_notification_count(db, user.id))


@router.post(
    "/notifications/read-all",
    operation_id="read_all_notifications",
    summary="Read All",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def read_all_notifications(db: Db, user: User) -> Response:
    with transaction(db):
        service.mark_all_notifications_read(db, user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/notifications/{notification_id}/read",
    operation_id="read_notification",
    summary="Read One",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def read_notification(db: Db, user: User, notification_id: int) -> Response:
    with transaction(db):
        service.mark_notification_read(db, user.id, notification_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
