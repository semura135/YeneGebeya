"""Create the initial YeneGebeya database schema.

Revision ID: 20261220_0001
Revises:
"""

from pathlib import Path

from alembic import op

revision = "20261220_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    schema_path = Path(__file__).resolve().parents[3] / "database" / "schema.sql"
    schema_sql = schema_path.read_text(encoding="utf-8").replace("%", "%%")
    op.get_bind().exec_driver_sql(schema_sql)


def downgrade() -> None:
    op.get_bind().exec_driver_sql(
        """
        DROP VIEW IF EXISTS user_activity;
        DROP TABLE IF EXISTS admin_actions, reports, comments, posts, notifications,
            messages, conversations, exchange_offer_items, exchange_proposals,
            giveaway_interests, listing_images, listings, users, categories, areas
            CASCADE;
        DROP FUNCTION IF EXISTS message_valid();
        DROP FUNCTION IF EXISTS offer_item_valid();
        DROP FUNCTION IF EXISTS proposal_valid();
        DROP FUNCTION IF EXISTS interest_valid();
        DROP FUNCTION IF EXISTS listings_immutable();
        DROP FUNCTION IF EXISTS set_updated_at();
        """
    )
