from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class InterestIn(BaseModel):
    note: str | None = Field(default=None, max_length=300)


class OwnerCard(BaseModel):
    id: int
    display_name: str
    photo_url: str | None
    area: str | None


class InterestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    note: str | None
    selected: bool
    created_at: datetime
    user: OwnerCard


class SelectIn(BaseModel):
    user_id: int


class ListingStatusOut(BaseModel):
    id: int
    status: Literal["available", "reserved", "unavailable"]
    closed_reason: Literal[
        "sold",
        "given_away",
        "exchanged",
        "withdrawn",
    ] | None