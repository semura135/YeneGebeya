"""ORM mappings for the messaging tables in ``database/schema.sql``.

The tables are created by the Alembic migration, never by ``create_all``.
Foreign keys to other modules' tables are enforced by the database; they are
not declared here so that this module does not depend on other modules'
models (implementation brief, section 4).
"""

from datetime import datetime
from typing import Final

from sqlalchemy import BigInteger, Boolean, DateTime, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class MessagingBase(DeclarativeBase):
    pass


# Must match the CHECK constraint on notifications.type and NotificationOut.type.
NOTIFICATION_TYPES: Final[tuple[str, ...]] = (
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
)


class Notification(MessagingBase):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    recipient_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    type: Mapped[str] = mapped_column(Text, nullable=False)
    link: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Conversation(MessagingBase):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    # Always stored as (lower id, higher id): CHECK ordered_participants (BR-06).
    user_a_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    user_b_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    listing_id: Mapped[int | None] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    # Kept current by the message_valid trigger on every new message.
    last_message_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    def other_participant(self, user_id: int) -> int:
        return self.user_b_id if self.user_a_id == user_id else self.user_a_id

    def has_participant(self, user_id: int) -> bool:
        return user_id in (self.user_a_id, self.user_b_id)


class Message(MessagingBase):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sender_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    body: Mapped[str] = mapped_column(String(2000), nullable=False)
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
