"""Business rules for messaging and notifications (FR-SI-01..04, FR-SI-09).

Public entry points for other modules:

* ``notify(db, user_id, type, link)``: the shared notification service
  (implementation brief, section 7). Frozen signature.
* ``conversation_link(conversation_id)``: the in-app path of a conversation.

Services receive the session and never commit (NFR-RE-03).
"""

from collections.abc import Iterable
from typing import Any

from sqlalchemy import and_, case, exists, func, or_, select, true, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from . import refs
from .errors import Forbidden, InvalidInput, NotFound, UserNotAvailable
from .integration import media_url
from .models import NOTIFICATION_TYPES, Conversation, Message, Notification
from .schemas import ConversationOut, ListingCard, MessageOut, OwnerCard

MAX_LINK_LENGTH = 500
# Largest number of messages returned by one poll. A client that receives a
# full batch asks again with the last id it saw until it is up to date.
MAX_POLL_BATCH = 200

# ---------------------------------------------------------------------------
# Notifications (Y2, FR-SI-09)
# ---------------------------------------------------------------------------


def _check_notification(type: str, link: str) -> None:
    if type not in NOTIFICATION_TYPES:
        raise ValueError(f"unknown notification type: {type!r}")
    if not isinstance(link, str) or not link.startswith("/") or link.startswith("//"):
        raise ValueError("notification link must be an in-app path such as /x/1")
    if len(link) > MAX_LINK_LENGTH:
        raise ValueError("notification link is too long")


def notify(db: Session, user_id: int, type: str, link: str) -> Notification:
    """Create an unread notification for ``user_id``. Never commits.

    ``type`` is one of ``NOTIFICATION_TYPES``. ``link`` is the in-app path the
    notification opens, for example ``/listings/42`` or ``/messages/7``.
    Raises ``ValueError`` for an unknown type or a link that is not an in-app
    path; those are programming errors in the caller.
    """
    _check_notification(type, link)
    notification = Notification(recipient_id=user_id, type=type, link=link)
    db.add(notification)
    db.flush()
    return notification


def list_notifications(
    db: Session, user_id: int, page: int, page_size: int
) -> tuple[list[Notification], int]:
    """The user's notifications, newest first, and the total count."""
    total = db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(Notification.recipient_id == user_id)
    )
    items = db.scalars(
        select(Notification)
        .where(Notification.recipient_id == user_id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total or 0


def unread_notification_count(db: Session, user_id: int) -> int:
    count = db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(Notification.recipient_id == user_id, Notification.is_read.is_(False))
    )
    return count or 0


def mark_notification_read(db: Session, user_id: int, notification_id: int) -> None:
    """Mark one of the user's notifications read. Repeating it is harmless."""
    notification = db.get(Notification, notification_id)
    if notification is None:
        raise NotFound("Notification not found.")
    if notification.recipient_id != user_id:
        raise Forbidden("You can only change your own notifications.")
    notification.is_read = True
    db.flush()


def mark_all_notifications_read(db: Session, user_id: int) -> int:
    """Mark every unread notification of the user read; return how many changed."""
    result = db.execute(
        update(Notification)
        .where(Notification.recipient_id == user_id, Notification.is_read.is_(False))
        .values(is_read=True)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount or 0


# ---------------------------------------------------------------------------
# Conversations (Y1, FR-MP-07, FR-SI-01, 02, 04)
# ---------------------------------------------------------------------------


def conversation_link(conversation_id: int) -> str:
    """In-app path of a conversation, used as the notification link."""
    return f"/messages/{conversation_id}"


def _participant_conversation(
    db: Session, user_id: int, conversation_id: int
) -> Conversation:
    """Load a conversation the user takes part in (FR-SI-01)."""
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise NotFound("Conversation not found.")
    if not conversation.has_participant(user_id):
        raise Forbidden("You are not part of this conversation.")
    return conversation


def _ensure_available(db: Session, user_id: int) -> None:
    """Refuse to start or continue a chat with a suspended user (Y3, BR-08)."""
    status = db.scalar(select(refs.users.c.status).where(refs.users.c.id == user_id))
    if status != "active":
        raise UserNotAvailable()


def _owner_cards(db: Session, user_ids: Iterable[int]) -> dict[int, OwnerCard]:
    ids = set(user_ids)
    if not ids:
        return {}
    rows = db.execute(
        select(
            refs.users.c.id,
            refs.users.c.display_name,
            refs.users.c.photo_path,
            refs.areas.c.name.label("area"),
        )
        .select_from(refs.users)
        .outerjoin(refs.areas, refs.areas.c.id == refs.users.c.area_id)
        .where(refs.users.c.id.in_(ids))
    ).all()
    return {
        row.id: OwnerCard(
            id=row.id,
            display_name=row.display_name,
            photo_url=media_url(row.photo_path),
            area=row.area,
        )
        for row in rows
    }


def _listing_cards(db: Session, listing_ids: Iterable[int]) -> dict[int, ListingCard]:
    """Cards for the linked listings. Removed listings are left out (BR-07)."""
    ids = {listing_id for listing_id in listing_ids if listing_id is not None}
    if not ids:
        return {}
    listing = refs.listings
    thumb = (
        select(refs.listing_images.c.thumb_path)
        .where(refs.listing_images.c.listing_id == listing.c.id)
        .order_by(refs.listing_images.c.position)
        .limit(1)
        .scalar_subquery()
    )
    rows = db.execute(
        select(
            listing.c.id,
            listing.c.title,
            listing.c.type,
            listing.c.price,
            listing.c.status,
            listing.c.created_at,
            refs.areas.c.name.label("area"),
            refs.categories.c.name.label("category"),
            thumb.label("thumb_path"),
        )
        .select_from(listing)
        .join(refs.areas, refs.areas.c.id == listing.c.area_id)
        .join(refs.categories, refs.categories.c.id == listing.c.category_id)
        .where(listing.c.id.in_(ids), listing.c.removed.is_(False))
    ).all()
    return {
        row.id: ListingCard(
            id=row.id,
            title=row.title,
            type=row.type,
            price=None if row.price is None else str(row.price),
            status=row.status,
            area=row.area,
            category=row.category,
            thumb_url=media_url(row.thumb_path),
            created_at=row.created_at,
        )
        for row in rows
    }


def _summaries(
    db: Session,
    user_id: int,
    *conditions: Any,
    include_empty: bool,
    offset: int = 0,
    limit: int | None = None,
) -> list[ConversationOut]:
    """Build ConversationOut rows for the user, most recent first."""
    msg = Message.__table__
    last = (
        select(msg)
        .where(msg.c.conversation_id == Conversation.id)
        .order_by(msg.c.id.desc())
        .limit(1)
        .lateral("last_message")
    )
    unread = (
        select(func.count())
        .select_from(msg)
        .where(
            msg.c.conversation_id == Conversation.id,
            msg.c.sender_id != user_id,
            msg.c.read_at.is_(None),
        )
        .scalar_subquery()
    )
    other_id = case(
        (Conversation.user_a_id == user_id, Conversation.user_b_id),
        else_=Conversation.user_a_id,
    )
    query = (
        select(
            Conversation.id,
            Conversation.listing_id,
            Conversation.last_message_at,
            other_id.label("other_id"),
            unread.label("unread_count"),
            last.c.id.label("m_id"),
            last.c.sender_id.label("m_sender_id"),
            last.c.body.label("m_body"),
            last.c.sent_at.label("m_sent_at"),
            last.c.read_at.label("m_read_at"),
        )
        .join(last, true(), isouter=include_empty)
        .where(*conditions)
        .order_by(
            Conversation.last_message_at.desc(),
            last.c.id.desc().nulls_last(),
            Conversation.id.desc(),
        )
        .offset(offset)
    )
    if limit is not None:
        query = query.limit(limit)
    rows = db.execute(query).all()

    people = _owner_cards(db, (row.other_id for row in rows))
    cards = _listing_cards(db, (row.listing_id for row in rows))
    return [
        ConversationOut(
            id=row.id,
            other_user=people[row.other_id],
            listing=cards.get(row.listing_id),
            last_message=None
            if row.m_id is None
            else MessageOut(
                id=row.m_id,
                conversation_id=row.id,
                sender_id=row.m_sender_id,
                body=row.m_body,
                sent_at=row.m_sent_at,
                read_at=row.m_read_at,
            ),
            unread_count=row.unread_count,
            last_message_at=row.last_message_at,
        )
        for row in rows
    ]


def _involves(user_id: int) -> Any:
    return or_(Conversation.user_a_id == user_id, Conversation.user_b_id == user_id)


def get_conversation(
    db: Session, user_id: int, conversation_id: int
) -> ConversationOut:
    _participant_conversation(db, user_id, conversation_id)
    (summary,) = _summaries(
        db, user_id, Conversation.id == conversation_id, include_empty=True
    )
    return summary


def open_conversation(db: Session, user_id: int, listing_id: int) -> ConversationOut:
    """Get or create the user's conversation with the listing's owner (FR-MP-07).

    There is at most one conversation per pair of users per listing (BR-06);
    a concurrent duplicate is absorbed by the unique constraint.
    """
    listing = db.execute(
        select(refs.listings.c.owner_id, refs.listings.c.removed).where(
            refs.listings.c.id == listing_id
        )
    ).first()
    if listing is None or listing.removed:
        raise NotFound("Listing not found.")
    if listing.owner_id == user_id:
        raise Forbidden("You cannot start a conversation about your own listing.")
    _ensure_available(db, listing.owner_id)

    user_a_id, user_b_id = sorted((user_id, listing.owner_id))
    conversation_id = db.scalar(
        pg_insert(Conversation)
        .values(user_a_id=user_a_id, user_b_id=user_b_id, listing_id=listing_id)
        .on_conflict_do_nothing(constraint="one_conversation_per_pair")
        .returning(Conversation.id)
    )
    if conversation_id is None:
        conversation_id = db.scalar(
            select(Conversation.id).where(
                Conversation.user_a_id == user_a_id,
                Conversation.user_b_id == user_b_id,
                Conversation.listing_id == listing_id,
            )
        )
    return get_conversation(db, user_id, conversation_id)


def list_conversations(
    db: Session, user_id: int, page: int, page_size: int
) -> tuple[list[ConversationOut], int]:
    """The user's conversations, most recent first (FR-SI-02).

    Conversations without any message are left out, so opening a chat and
    leaving without writing does not show an empty thread to the other user.
    """
    has_messages = exists().where(Message.conversation_id == Conversation.id)
    total = db.scalar(
        select(func.count())
        .select_from(Conversation)
        .where(_involves(user_id), has_messages)
    )
    items = _summaries(
        db,
        user_id,
        _involves(user_id),
        include_empty=False,
        offset=(page - 1) * page_size,
        limit=page_size,
    )
    return items, total or 0


def list_messages(
    db: Session, user_id: int, conversation_id: int, after_id: int = 0
) -> list[Message]:
    """Messages with an id greater than ``after_id``, oldest first (FR-SI-03).

    The open conversation polls with the last id it has, so each poll returns
    only new messages; at most ``MAX_POLL_BATCH`` per call. Read-only: it
    never marks messages read. Polling stays allowed when the other user is
    suspended so the history remains visible.
    """
    _participant_conversation(db, user_id, conversation_id)
    return list(
        db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id, Message.id > after_id)
            .order_by(Message.id)
            .limit(MAX_POLL_BATCH)
        )
    )


def send_message(db: Session, user_id: int, conversation_id: int, body: str) -> Message:
    """Add a text message and notify the other participant (FR-SI-01, 09)."""
    conversation = _participant_conversation(db, user_id, conversation_id)
    text = body.strip()
    if not text:
        raise InvalidInput("Message cannot be empty.")
    recipient_id = conversation.other_participant(user_id)
    _ensure_available(db, recipient_id)

    message = Message(conversation_id=conversation_id, sender_id=user_id, body=text)
    db.add(message)
    db.flush()
    db.refresh(message)

    link = conversation_link(conversation_id)
    # One unread "new message" notification per conversation is enough; more
    # messages in the same thread do not stack up further notifications.
    already_notified = db.scalar(
        select(
            exists().where(
                and_(
                    Notification.recipient_id == recipient_id,
                    Notification.type == "message",
                    Notification.link == link,
                    Notification.is_read.is_(False),
                )
            )
        )
    )
    if not already_notified:
        notify(db, recipient_id, "message", link)
    return message


def mark_conversation_read(db: Session, user_id: int, conversation_id: int) -> None:
    """Mark the other user's messages read when the user opens it (FR-SI-04).

    Also clears the user's unread "new message" notification for it.
    """
    _participant_conversation(db, user_id, conversation_id)
    db.execute(
        update(Message)
        .where(
            Message.conversation_id == conversation_id,
            Message.sender_id != user_id,
            Message.read_at.is_(None),
        )
        .values(read_at=func.now())
        .execution_options(synchronize_session=False)
    )
    db.execute(
        update(Notification)
        .where(
            Notification.recipient_id == user_id,
            Notification.type == "message",
            Notification.link == conversation_link(conversation_id),
            Notification.is_read.is_(False),
        )
        .values(is_read=True)
        .execution_options(synchronize_session=False)
    )
