"""Fixtures for listings tests.

The tests need PostgreSQL 15+ because the schema relies on triggers and row
locks. Point ``TEST_DATABASE_URL`` at a disposable database, never the shared
one. The schema from ``database/schema.sql`` is applied when it is missing.
Without ``TEST_DATABASE_URL`` the database tests are skipped.
"""

import os
from collections.abc import Callable, Iterator
from pathlib import Path
from uuid import uuid4

import pytest

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")

# app.core.database reads DATABASE_URL at import time; give it a value so the
# tests can be collected without a real database.
os.environ.setdefault(
    "DATABASE_URL", TEST_DATABASE_URL or "postgresql+psycopg://test@localhost/test"
)

from sqlalchemy import create_engine, inspect, text  # noqa: E402
from sqlalchemy.engine import Engine  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.database import _database_url  # noqa: E402

SCHEMA_SQL = Path(__file__).resolve().parents[5] / "database" / "schema.sql"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    if not TEST_DATABASE_URL:
        pytest.skip("Set TEST_DATABASE_URL to a PostgreSQL 15+ test database")
    engine = create_engine(_database_url(TEST_DATABASE_URL))
    with engine.begin() as conn:
        if not inspect(conn).has_table("listings"):
            sql = SCHEMA_SQL.read_text(encoding="utf-8").replace("%", "%%")
            conn.exec_driver_sql(sql)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    """A session whose work, including commits, is rolled back after the test."""
    with engine.connect() as conn:
        outer = conn.begin()
        with Session(
            bind=conn,
            join_transaction_mode="create_savepoint",
            autoflush=False,
            expire_on_commit=False,
        ) as session:
            yield session
        outer.rollback()


def insert_listing(db: Session, type: str = "sale", removed: bool = False) -> dict:
    """Insert a listing with its own owner, area and category; return the ids."""
    tag = uuid4().hex[:12]
    area_id = db.execute(
        text("INSERT INTO areas (name) VALUES (:name) RETURNING id"),
        {"name": f"area-{tag}"},
    ).scalar_one()
    category_id = db.execute(
        text("INSERT INTO categories (name) VALUES (:name) RETURNING id"),
        {"name": f"category-{tag}"},
    ).scalar_one()
    owner_id = db.execute(
        text(
            "INSERT INTO users (full_name, display_name, email, password_hash) "
            "VALUES ('Test Owner', 'Owner', :email, 'x') RETURNING id"
        ),
        {"email": f"listings-{tag}@example.com"},
    ).scalar_one()
    listing_id = db.execute(
        text(
            "INSERT INTO listings (owner_id, title, description, category_id, "
            "condition, type, price, wanted_description, area_id, removed) "
            "VALUES (:owner, 'Test item', 'A description long enough', :category, "
            "'good', :type, :price, :wanted, :area, :removed) RETURNING id"
        ),
        {
            "owner": owner_id,
            "category": category_id,
            "type": type,
            "price": 100 if type == "sale" else None,
            "wanted": "Books" if type == "exchange" else None,
            "area": area_id,
            "removed": removed,
        },
    ).scalar_one()
    return {
        "listing_id": listing_id,
        "owner_id": owner_id,
        "category_id": category_id,
        "area_id": area_id,
    }


@pytest.fixture
def make_listing(db: Session) -> Callable[..., int]:
    def factory(type: str = "sale", removed: bool = False) -> int:
        return insert_listing(db, type, removed)["listing_id"]

    return factory


@pytest.fixture
def committed_listing(engine: Engine) -> Iterator[int]:
    """A really committed listing, visible to separate connections."""
    with Session(engine) as session:
        ids = insert_listing(session)
        session.commit()
    yield ids["listing_id"]
    with engine.begin() as conn:
        for table, key in (
            ("listings", "listing_id"),
            ("users", "owner_id"),
            ("categories", "category_id"),
            ("areas", "area_id"),
        ):
            conn.execute(text(f"DELETE FROM {table} WHERE id = :id"), {"id": ids[key]})