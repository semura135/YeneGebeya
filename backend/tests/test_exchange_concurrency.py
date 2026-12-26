"""Concurrency test blueprint for simultaneous exchange acceptance (E6).

Requirements:
    - FR-EX-05: Accepting a proposal reserves target + offered listings and
      closes competing pending proposals in a single database transaction.
    - NFR-RE-03: Multi-step operations run atomically; two concurrent accepts
      touching the same listing must not both succeed or deadlock.
    - BR-03 / BR-04: At most one accepted proposal per target listing; rows
      are locked with SELECT ... FOR UPDATE in ascending listing id order.

Status:
    Skipped until core transactions (S2), set_listing_status (L3), and the
    exchanges service/router (E2) are merged. Remove the skip marker and wire
    the fixtures to the PostgreSQL test database once those modules land.
"""

from concurrent.futures import ThreadPoolExecutor

import pytest


@pytest.mark.skip(
    reason="Pending S2 (core/tx), L3 (set_listing_status), and E2 (exchanges)"
)
def test_concurrent_accept_same_target_only_one_succeeds():
    """Two accepts on competing proposals for the same target listing.

    Setup (PostgreSQL required for SELECT ... FOR UPDATE):
        1. Create users A (owner), B (proposer 1), C (proposer 2).
        2. Create exchange listings: target_a (owner A), item_b (owner B),
           and item_c (owner C).
        3. Create pending proposals:
           - p1: B offers [item_b] for target_a
           - p2: C offers [item_c] for target_a
        4. Use a Barrier(2) inside ThreadPoolExecutor(max_workers=2) so both
           accept calls hit the database concurrently on separate sessions.

    Expected:
        - Exactly one call returns success (status='accepted').
        - The other call fails with a conflict error (HTTP 409) and rolls back.
        - target_a and the winning offered item have status='reserved'.
        - The losing offered item remains status='available'.
        - The losing proposal has status='closed'.
        - Affected users receive the appropriate notifications.
    """
    with ThreadPoolExecutor(max_workers=2):
        raise AssertionError("Wire to real PostgreSQL sessions after E2 merges")


@pytest.mark.skip(
    reason="Pending S2 (core/tx), L3 (set_listing_status), and E2 (exchanges)"
)
def test_concurrent_accept_overlapping_offered_items_no_deadlock():
    """Two owners accept competing proposals that share an offered listing.

    Setup (PostgreSQL required for SELECT ... FOR UPDATE):
        1. Listing order must be acquired in ascending listing.id order to
           prevent deadlocks when proposals lock overlapping sets of listings.
        2. User A owns target_1, User B owns target_2, User C owns shared_item.
        3. p1: C offers [shared_item] for target_1 (accepted by A).
        4. p2: C offers [shared_item] for target_2 (accepted by B).
        5. Execute both accepts concurrently with separate DB sessions.

    Expected:
        - No database deadlock exception occurs.
        - Exactly one proposal becomes 'accepted' and the other is 'closed' or
          rejected with HTTP 409.
        - shared_item is 'reserved'; only the winning target is 'reserved';
          the losing target stays 'available'.
    """
    with ThreadPoolExecutor(max_workers=2):
        raise AssertionError("Wire to real PostgreSQL sessions after E2 merges")
