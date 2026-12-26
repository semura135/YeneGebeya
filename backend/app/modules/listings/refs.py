"""Read-only references to tables this module reads but does not write here.

``listing_images`` is owned by listings; writes arrive with L2.
"""

from sqlalchemy import column, table

users = table(
    "users",
    column("id"),
    column("display_name"),
    column("photo_path"),
    column("area_id"),
)
areas = table("areas", column("id"), column("name"), column("is_active"))
categories = table("categories", column("id"), column("name"), column("is_active"))
listing_images = table(
    "listing_images",
    column("id"),
    column("listing_id"),
    column("file_path"),
    column("thumb_path"),
    column("position"),
)
giveaway_interests = table("giveaway_interests", column("listing_id"))