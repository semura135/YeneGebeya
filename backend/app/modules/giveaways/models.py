from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class GiveawayBase(DeclarativeBase):
    pass


class GiveawayInterest(GiveawayBase):
    __tablename__ = "giveaway_interests"

    __table_args__ = (
        UniqueConstraint(
            "listing_id",
            "user_id",
            name="giveaway_interests_listing_id_user_id_key",
        ),
        Index(
            "giveaway_one_selected_idx",
            "listing_id",
            unique=True,
            postgresql_where=text("selected"),
        ),
        Index("giveaway_user_idx", "user_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    listing_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    selected: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("false"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )