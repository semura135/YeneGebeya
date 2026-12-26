"""Fixtures for messaging tests.

The tests need PostgreSQL 15+ because the schema relies on triggers and
``UNIQUE NULLS NOT DISTINCT``. Point ``TEST_DATABASE_URL`` at an empty or
disposable database; the schema from ``database/schema.sql`` is applied when
it is missing. Every test runs inside a transaction that is rolled back, so
the database is left unchanged. Without ``TEST_DATABASE_URL`` the database
tests are skipped.
"""

import os
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace

import pytest

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")

# app.core.database reads DATABASE_URL at import time; give it a value so the
# tests can be collected (CI runs --collect-only) without a real database.
os.environ.setdefault(
    "DATABASE_URL", TEST_DATABASE_URL or "postgresql+psycopg://test@localhost/test"
)

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, inspect, text  # noqa: E402
from sqlalchemy.engine import Connection, Engine  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.database import _database_url, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.messaging.integration import current_user  # noqa: E402

SCHEMA_SQL = Path(__file__).resolve().parents[5] / "database" / "schema.sql"
TEST_USER_HEADER = "X-Test-User-Id"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    if not TEST_DATABASE_URL:
        pytest.skip("Set TEST_DATABASE_URL to a PostgreSQL 15+ test database")
    engine = create_engine(_database_url(TEST_DATABASE_URL))
    with engine.begin() as conn:
        if not inspect(conn).has_table("conversations"):
            sql = SCHEMA_SQL.read_text(encoding="utf-8").replace("%", "%%")
            conn.exec_driver_sql(sql)
    yield engine
    engine.dispose()


@pytest.fixture
def connection(engine: Engine) -> Iterator[Connection]:
    with engine.connect() as conn:
        outer = conn.begin()
        yield conn
        outer.rollback()


@pytest.fixture
def db(connection: Connection) -> Iterator[Session]:
    # Router-level commits only release a savepoint; the outer transaction
    # is rolled back after the test.
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        autoflush=False,
        expire_on_commit=False,
    )
    yield session
    session.close()


def _test_user(request_user_id: str | None) -> SimpleNamespace:
    from app.modules.messaging.errors import NotAuthenticated

    if not request_user_id:
        raise NotAuthenticated()
    return SimpleNamespace(id=int(request_user_id))


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    from fastapi import Header

    def override_db() -> Iterator[Session]:
        # Data arranged by the test already exists when a request starts, as
        # it would in production; a rollback inside the request cannot undo it.
        db.commit()
        yield db

    def override_user(
        x_test_user_id: str | None = Header(default=None),
    ) -> SimpleNamespace:
        return _test_user(x_test_user_id)

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[current_user] = override_user
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def as_user() -> Callable[[int], dict[str, str]]:
    """Request headers that sign the test client in as a given user id."""
    return lambda user_id: {TEST_USER_HEADER: str(user_id)}


@pytest.fixture
def reference_data(db: Session) -> SimpleNamespace:
    area_id = db.execute(
        text("INSERT INTO areas (name) VALUES ('Test Area') RETURNING id")
    ).scalar_one()
    category_id = db.execute(
        text("INSERT INTO categories (name) VALUES ('Test Category') RETURNING id")
    ).scalar_one()
    return SimpleNamespace(area_id=area_id, category_id=category_id)


@pytest.fixture
def make_user(db: Session, reference_data: SimpleNamespace) -> Callable[..., int]:
    counter = iter(range(1, 10_000))

    def factory(display_name: str | None = None, status: str = "active") -> int:
        n = next(counter)
        name = display_name or f"User {n}"
        return db.execute(
            text(
                """
                INSERT INTO users (full_name, display_name, email, password_hash,
                                   area_id, status, suspension_reason)
                VALUES (:name, :name, :email, 'x', :area, :status, :reason)
                RETURNING id
                """
            ),
            {
                "name": name,
                "email": f"messaging-test-{n}@example.com",
                "area": reference_data.area_id,
                "status": status,
                "reason": "test" if status == "suspended" else None,
            },
        ).scalar_one()

    return factory


@pytest.fixture
def make_listing(db: Session, reference_data: SimpleNamespace) -> Callable[..., int]:
    def factory(
        owner_id: int,
        title: str = "Winter jacket",
        type: str = "sale",
        removed: bool = False,
        thumb: str | None = None,
    ) -> int:
        listing_id = db.execute(
            text(
                """
                INSERT INTO listings (owner_id, title, description, category_id,
                                      condition, type, price, wanted_description,
                                      area_id, removed)
                VALUES (:owner, :title, 'A description long enough', :category,
                        'good', :type, :price, :wanted, :area, :removed)
                RETURNING id
                """
            ),
            {
                "owner": owner_id,
                "title": title,
                "category": reference_data.category_id,
                "type": type,
                "price": 1500 if type == "sale" else None,
                "wanted": "Books" if type == "exchange" else None,
                "area": reference_data.area_id,
                "removed": removed,
            },
        ).scalar_one()
        if thumb:
            db.execute(
                text(
                    """
                    INSERT INTO listing_images (listing_id, file_path, thumb_path,
                                                position)
                    VALUES (:id, 'full.jpg', :thumb, 1)
                    """
                ),
                {"id": listing_id, "thumb": thumb},
            )
        return listing_id

    return factory
