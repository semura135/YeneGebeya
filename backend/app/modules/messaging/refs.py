"""Read-only references to tables owned by other modules.

The messaging module reads users, listings and reference data to build
conversation summaries. Brief section 4 allows reading another module's tables
but never writing them, so these are lightweight ``table()`` constructs with
only the columns used here. Never use them in INSERT, UPDATE or DELETE.
"""

from sqlalchemy import column, table

users = table(
    "users",
    column("id"),
    column("display_name"),
    column("photo_path"),
    column("area_id"),
    column("status"),
)

listings = table(
    "listings",
    column("id"),
    column("owner_id"),
    column("title"),
    column("type"),
    column("price"),
    column("status"),
    column("area_id"),
    column("category_id"),
    column("removed"),
    column("created_at"),
)

listing_images = table(
    "listing_images",
    column("listing_id"),
    column("thumb_path"),
    column("position"),
)

areas = table("areas", column("id"), column("name"))

categories = table("categories", column("id"), column("name"))
