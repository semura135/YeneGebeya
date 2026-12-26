"""Integration seams with shared services that are not merged yet.

Every function here stands in for a shared service owned by someone else
(implementation brief, section 7). When the real one is merged, replace the
body of the matching function with a call to it (or re-export it) and leave
the messaging services untouched:

* ``current_user``  -> ``require_user`` from the users module (N2, Natnael).
  It must reject missing or expired tokens (401) and suspended users (403).
* ``transaction``   -> ``core.tx.transaction`` (S2, Solomon).
* ``media_url``     -> ``core.storage.url`` (S2, Solomon).
* ``EnvelopeRoute`` -> the global error handlers in ``core/errors`` (S2).
"""

import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any, Protocol

from fastapi import Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from sqlalchemy.orm import Session

from .errors import MessagingError, NotAuthenticated


class CurrentUser(Protocol):
    """The messaging module only needs the signed-in user's id."""

    id: int


def current_user() -> CurrentUser:
    """Placeholder for ``require_user`` (N2).

    Until the users module publishes its dependency, every protected messaging
    endpoint answers 401. Tests replace this dependency through
    ``app.dependency_overrides``.
    """
    raise NotAuthenticated()


@contextmanager
def transaction(db: Session) -> Iterator[Session]:
    """Commit once at the end, roll back on any error (NFR-RE-03)."""
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


def media_url(path: str | None) -> str | None:
    """Public URL for a stored file path, or ``None`` when there is no file."""
    if not path:
        return None
    base = os.environ.get("PUBLIC_STORAGE_BASE_URL", "/media").rstrip("/")
    return f"{base}/{path.lstrip('/')}"


def error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}},
    )


def _validation_message(exc: RequestValidationError) -> str:
    errors = exc.errors()
    if not errors:
        return "The input is not valid."
    first = errors[0]
    field = ".".join(str(part) for part in first.get("loc", ())[1:]) or "input"
    return f"{field}: {first.get('msg', 'is not valid')}"


class EnvelopeRoute(APIRoute):
    """Return every messaging error in the shared error envelope.

    Covers errors raised by dependencies, request validation and services, so
    the module honours the contract before the global handlers exist.
    """

    def get_route_handler(self) -> Callable[[Request], Any]:
        handler = super().get_route_handler()

        async def envelope_handler(request: Request) -> Response:
            try:
                return await handler(request)
            except MessagingError as exc:
                return error_response(exc.status_code, exc.code, exc.message)
            except RequestValidationError as exc:
                return error_response(422, "VALIDATION_ERROR", _validation_message(exc))

        return envelope_handler
