
import os
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")

os.environ.setdefault(
    "DATABASE_URL",
    TEST_DATABASE_URL or "postgresql+psycopg://test@localhost/test",
)

from fastapi import Header  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, inspect, text  # noqa: E402
from sqlalchemy.engine import Engine  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.database import _database_url, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.listings.integration import current_user  # noqa: E402

SCHEMA_SQL = Path(__file__).resolve().parents[5] / "database" / "schema.sql"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    if not TEST_DATABASE_URL:
        pytest.skip(
            "Set TEST_DATABASE_URL to a disposable PostgreSQL database"
        )

    test_engine = create_engine(_database_url(TEST_DATABASE_URL))

    with test_engine.begin() as conn:
        if not inspect(conn).has_table("giveaway_interests"):
            sql = SCHEMA_SQL.read_text(encoding="utf-8").replace("%", "%%")
            conn.exec_driver_sql(sql)

    yield test_engine
    test_engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    with engine.connect() as conn:
        outer = conn.begin()

        session = Session(
            bind=conn,
            join_transaction_mode="create_savepoint",
            autoflush=False,
            expire_on_commit=False,
        )

        yield session

        session.close()
        outer.rollback()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    def override_db():
        db.commit()
        yield db

    def override_user(
        x_test_user_id: str | None = Header(default=None),
    ):
        from app.modules.listings.errors import NotAuthenticated

        if not x_test_user_id:
            raise NotAuthenticated()

        return SimpleNamespace(id=int(x_test_user_id))

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[current_user] = override_user

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def as_user() -> Callable[[int], dict[str, str]]:
    return lambda user_id: {"X-Test-User-Id": str(user_id)}


@pytest.fixture
def make_user(db: Session) -> Callable[..., int]:
    def factory(display_name: str | None = None) -> int:
        tag = uuid4().hex
        name = display_name or f"User {tag[:8]}"

        area_id = db.execute(
            text("INSERT INTO areas (name) VALUES (:name) RETURNING id"),
            {"name": f"user-area-{tag[:12]}"},
        ).scalar_one()

        return db.execute(
            text(
                """
                INSERT INTO users (
                    full_name,
                    display_name,
                    email,
                    password_hash,
                    area_id,
                    status,
                    suspension_reason
                )
                VALUES (
                    :name,
                    :name,
                    :email,
                    'test',
                    :area_id,
                    'active',
                    NULL
                )
                RETURNING id
                """
            ),
            {
                "name": name,
                "email": f"{tag}@example.com",
                "area_id": area_id,
            },
        ).scalar_one()

    return factory


@pytest.fixture
def make_giveaway(
    db: Session,
    make_user: Callable[..., int],
) -> Callable[..., int]:
    def factory(owner_id: int | None = None) -> int:
        tag = uuid4().hex[:12]

        area_id = db.execute(
            text("INSERT INTO areas (name) VALUES (:name) RETURNING id"),
            {"name": f"listing-area-{tag}"},
        ).scalar_one()

        category_id = db.execute(
            text("INSERT INTO categories (name) VALUES (:name) RETURNING id"),
            {"name": f"category-{tag}"},
        ).scalar_one()

        actual_owner = (
            owner_id if owner_id is not None else make_user("Giveaway Owner")
        )

        return db.execute(
            text(
                """
                INSERT INTO listings (
                    owner_id,
                    title,
                    description,
                    category_id,
                    condition,
                    type,
                    area_id
                )
                VALUES (
                    :owner,
                    'Test giveaway',
                    'A description long enough',
                    :category,
                    'good',
                    'giveaway',
                    :area
                )
                RETURNING id
                """
            ),
            {
                "owner": actual_owner,
                "category": category_id,
                "area": area_id,
            },
        ).scalar_one()

    return factory
