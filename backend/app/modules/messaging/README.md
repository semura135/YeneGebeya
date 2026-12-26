# Messaging and notifications module

Owner: Yostina. Backup reviewer: Kedist. Requirements: FR-MP-07, FR-SI-01 to 04, FR-SI-09.

## For other modules: sending a notification

Every "inform the user" in the SRS is a call to `notify()` (implementation brief, decision 4). Call it inside your own transaction. It never commits, so the notification is saved or discarded together with your change.

```python
from app.modules.messaging.service import notify

notify(db, user_id=proposal.owner_id, type="exchange_proposed", link=f"/exchanges/{proposal.id}")
```

- `type` must be one of `NOTIFICATION_TYPES` in `models.py`; it matches the database CHECK constraint and `NotificationOut.type` in `docs/openapi.json`. Unknown types raise `ValueError`.
- `link` is the in-app path the notification opens. It must start with `/`; external URLs raise `ValueError`. Use the frontend route of the item, for example `/listings/42`, `/exchanges/7` or `/posts/3`. Conversations use `conversation_link(id)`, which returns `/messages/{id}`.

## Endpoints

The nine operations tagged `messaging and notifications` in `docs/openapi.json`. `tests/test_messaging_contract.py` fails if the routes or schemas drift from the contract.

Behaviour that the contract leaves open:

- Opening a conversation needs a listing that is not removed and an owner who is not suspended (`USER_NOT_AVAILABLE`). There is one conversation per pair of users per listing (BR-06).
- The conversation list leaves out conversations without messages, so a buyer who opens a chat and leaves does not create an empty thread for the seller. A removed listing appears as `listing: null`.
- Polling (`GET .../messages?after_id=`) returns at most 200 messages per call, oldest first. It never marks messages read; `POST .../read` does that and also clears the conversation's unread `message` notification.
- A new message creates a `message` notification only when the recipient has no unread one for that conversation.
- Sending to a suspended user returns `USER_NOT_AVAILABLE`. The history stays readable.

## Temporary integration seams

`integration.py` stands in for shared services that are not merged yet. When they are, change only that file:

| Seam | Replace with |
| --- | --- |
| `current_user` (answers 401 for now) | `require_user` from the users module (N2) |
| `transaction` | `core/tx.py` `transaction()` (S2) |
| `media_url` | `core/storage.py` `storage.url()` (S2) |
| `EnvelopeRoute` | global error handlers in `core/` (S2) |

`refs.py` holds read-only references to the users, listings, listing images, areas and categories tables. The module never writes to them.

## Running the tests

The tests need PostgreSQL 15 or later; the schema uses triggers and `UNIQUE NULLS NOT DISTINCT`. Point `TEST_DATABASE_URL` at a disposable database. The schema is applied if it is missing, and every test is rolled back.

```bash
cd backend
TEST_DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/yenegebeya_test \
  python -m pytest app/modules/messaging
```

Without `TEST_DATABASE_URL` the database tests are skipped, which keeps CI's `pytest --collect-only` step working.
