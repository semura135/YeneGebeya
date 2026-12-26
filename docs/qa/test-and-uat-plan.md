# YeneGebeya Test & User Acceptance Testing (UAT) Plan

- **Task ID:** `E6`
- **Owner:** Zufan Fekadie (`exchanges/` & QA)
- **Backup Reviewer:** Yostina Abera
- **Requirements Covered:** `NFR-US-01`, `NFR-RE-03` (plus cross-module verification against `docs/SRS Document.md`)
- **API Contract:** `docs/openapi.json`
- **Schema Baseline:** `database/schema.sql`

---

## 1. Objectives

1. Verify that every **Must** functional requirement across all 7 feature groups meets its SRS acceptance criterion.
2. Verify critical non-functional targets, especially transactional integrity (`NFR-RE-03`), security/privacy (`NFR-SE-*`, `NFR-PR-*`), mobile responsiveness at 360 px (`NFR-US-02`), and performance (`NFR-PE-01..03`).
3. Validate usability with 5–10 first-time AAU student testers (`NFR-US-01`: at least 80% complete each of 4 core tasks within 3 minutes without help).
4. Ensure release `v1.0` has **zero open Critical defects** (`NFR-RE-01`).

## 2. Scope

### In scope
- Backend unit & integration tests (`pytest`) for all modules (`users`, `listings`, `marketplace`, `giveaways`, `exchanges`, `messaging`, `social`, `admin`).
- Cross-module & concurrency tests (`backend/tests/`), including simultaneous exchange acceptance and giveaway recipient selection.
- Frontend component tests (`Jest` + `React Testing Library`) and responsive checks at `360px` width.
- API contract verification against `docs/openapi.json` (see [`api-examples.md`](api-examples.md)).
- User Acceptance Testing (UAT) with 5–10 AAU students (see [`uat-scoring-sheet.md`](uat-scoring-sheet.md)).
- Defect triage & tracking (see [`defect-tracking.md`](defect-tracking.md)).

### Out of scope (per SRS Section 3.5)
- Payments, card/mobile-money storage
- Delivery arrangement or tracking
- Automated valuation / AI recommendations
- WebSockets / audio / video calls
- Multi-party (3+ user) exchanges
- Email/SMS delivery
- Native Android/iOS apps

## 3. Test Environments & Tools

| Layer | Environment / Tool | Notes |
| --- | --- | --- |
| Local stack | Docker Compose (`postgres`, `api`, `frontend`) | Primary dev/integration testing (`NFR-PO-02`) |
| Backend tests | `pytest` (inside `backend/`) | Module tests + `backend/tests/` concurrency tests |
| Frontend tests | `Jest` + React Testing Library | Component & interaction tests |
| API testing | `curl` / Postman / Swagger UI (`/docs`) | Examples in [`api-examples.md`](api-examples.md) |
| Load testing | Locust (optional/T15) | Target: p95 < 1 s at 50 concurrent users (`NFR-PE-01`) |
| Browsers | Chrome, Firefox, Edge, Safari (latest 2) | Desktop + mobile viewport at `360px` (`NFR-PO-01`, `NFR-US-02`) |
| Staging / Alpha | Render (backend) + Vercel (frontend) | Wake 10 min before testing (`NFR-AV-02`); local Docker fallback (`NFR-AV-03`) |

## 4. Test Levels & Entry/Exit Criteria

### Entry criteria
- Feature PR passes linting (`PEP 8` / `ESLint` + `Prettier`) and module unit tests.
- API routes match `docs/openapi.json` and migrations are applied cleanly.
- Seed data (`S4`: areas, categories, 1 admin, demo users, demo listings) is loaded.

### Exit criteria (v1.0 release)
- 100% of **Must** functional requirements have at least one passing automated test (`NFR-MA-02`).
- Simultaneous exchange acceptance & giveaway selection concurrency tests pass with zero partial updates (`NFR-RE-03`).
- `NFR-US-01` UAT threshold met (>= 80% per core task within 3 minutes without assistance).
- Zero open **Critical** defects (`NFR-RE-01`).
- No sensitive data (`email`, `password_hash`, stack traces) leaked in any public API response (`NFR-PR-01`, `NFR-RE-04`).

---

## 5. Master Test Case Matrix

### 5.1 User Management (`users/`)
| TC ID | Req ID | Priority | Scenario | Expected Result |
| --- | --- | --- | --- | --- |
| TC-UM-01 | FR-UM-01 | Must | Register with valid name, unique email, valid password | `201 Created`; account created |
| TC-UM-02 | FR-UM-01 | Must | Register with an already-registered email | Rejected with clear duplicate-email error |
| TC-UM-03 | FR-UM-02 | Must | Register with weak password (<8 chars, no letter, or no digit) | `422` rejected before creating account |
| TC-UM-04 | FR-UM-03 | Must | Login with valid credentials / wrong password | Valid returns JWT (24 h expiry); wrong returns single generic message |
| TC-UM-05 | NFR-SE-07 | Should | 6 failed logins within 15 minutes for same email | Further login attempts blocked for 15 minutes |
| TC-UM-06 | FR-UM-04 | Must | Logout and call protected route | Redirects to login / rejects missing token (`401`) |
| TC-UM-07 | FR-UM-05 | Must | Edit display name, photo, bio, area | Saved changes visible on public profile immediately |
| TC-UM-08 | FR-UM-06, NFR-PR-01 | Must | Guest views public profile via UI & `GET /api/v1/users/{id}` | Shows public fields; **never** exposes `email` or `password_hash` |
| TC-UM-09 | FR-UM-07 | Should | Change password with correct current password | Old password fails; new password works |
| TC-UM-10 | FR-UM-08 | Should | Complete a giveaway/sale/exchange and check profile activity | Matching counter increments by 1 |
| TC-UM-11 | FR-UM-09 | Must | Suspended user attempts login and protected API calls | Blocked with suspension reason (`403`) |

### 5.2 Listing Management (`listings/`)
| TC ID | Req ID | Priority | Scenario | Expected Result |
| --- | --- | --- | --- | --- |
| TC-LM-01 | FR-LM-01 | Must | Create complete listing / submit with missing required field | Valid appears in browse; missing shows inline error |
| TC-LM-02 | FR-LM-02 | Must | Sale without price; Giveaway or Exchange with price | Sale rejected without price; Giveaway/Exchange store no price |
| TC-LM-03 | FR-LM-03 | Must | Create Exchange listing without `wanted_description` | Rejected; valid listing displays wanted text on detail page |
| TC-LM-04 | FR-LM-04, NFR-SE-05, NFR-PE-03 | Must | Upload 1–5 valid images; try 6th, PDF, >5 MB, or `.exe` renamed `.jpg` | Invalid rejected; valid resized to <=1280 px, thumb <=100 KB, random filename |
| TC-LM-05 | FR-LM-05 | Must | Edit Available listing title/description; attempt changing `type` | Allowed fields update; `type` remains immutable (`BR-01`) |
| TC-LM-06 | FR-LM-06 | Must | Delete Available listing vs. Reserved listing | Available soft-deleted (`removed=true`) & pending offers/interests closed + notified; Reserved blocked (`409`) |
| TC-LM-07 | FR-LM-07 | Must | Mark Sale as sold; try manually setting Reserved -> Available | Sold removes from browse (`closed_reason='sold'`); manual Reserved->Available blocked |
| TC-LM-08 | FR-LM-08, NFR-SE-03 | Must | Non-owner calls `PUT` or `DELETE` on another user's listing | Returns `403 Forbidden` |

### 5.3 Marketplace (`marketplace/`)
| TC ID | Req ID | Priority | Scenario | Expected Result |
| --- | --- | --- | --- | --- |
| TC-MP-01 | FR-MP-01 | Must | Guest browses `GET /api/v1/listings?page=1` | Shows up to 20 newest Available listings |
| TC-MP-02 | FR-MP-02 | Must | Case-insensitive keyword search (e.g., `"calculus"`) | Matches Available listings by title or description |
| TC-MP-03 | FR-MP-03 | Must | Open detail page for Sale, Giveaway, and Exchange | Shows matching CTA ("Message seller", "I'm interested", "Propose exchange") |
| TC-MP-04 | FR-MP-04 | Must | Inspect listing cards & detail pages | Type shown with **both** text label and color |
| TC-MP-05 | FR-MP-05 | Must | Combined filters (`type=giveaway&category=books&area=...`) | Returns only matching Available items |
| TC-MP-06 | FR-MP-06 | Must | Guest clicks "I'm interested" / "Propose exchange" | Redirected to login, then returned to same listing |
| TC-MP-07 | FR-MP-07 | Must | Logged-in user clicks "Message seller" on listing | Opens/reuses conversation linked to that listing |

### 5.4 Giveaways (`giveaways/`)
| TC ID | Req ID | Priority | Scenario | Expected Result |
| --- | --- | --- | --- | --- |
| TC-GA-01 | FR-GA-01 | Must | Express interest once; repeat interest on same listing | First succeeds; second rejected |
| TC-GA-02 | FR-GA-02 | Must | Non-owner requests `GET /api/v1/listings/{id}/interests` | Returns `403 Forbidden` |
| TC-GA-03 | FR-GA-03 | Must | Owner selects recipient | Listing -> `reserved`, recipient notified (`giveaway_selected`) |
| TC-GA-04 | FR-GA-04 | Must | Owner marks handover complete | Listing -> `unavailable` (`closed_reason='given_away'`), leaves browse |
| TC-GA-05 | FR-GA-05 | Should | Owner cancels recipient selection before handover | Listing returns to `available`; another user can be selected |
| TC-GA-06 | FR-GA-06 | Should | User withdraws interest before selection | Removed from owner's interest list |
| TC-GA-07 | FR-GA-07 | Must | Owner expresses interest in own giveaway | Button hidden; API rejects |
| TC-GA-08 | NFR-RE-03 | Must | Two concurrent recipient selections on same giveaway | Exactly one succeeds; the other gets conflict error (`409`) |

### 5.5 Exchanges (`exchanges/` — Primary QA Focus)
| TC ID | Req ID | Priority | Scenario | Expected Result |
| --- | --- | --- | --- | --- |
| TC-EX-01 | FR-EX-01 | Must | Propose exchange offering 1–5 own Available items | `201 Created`; status `pending`; appears in owner's Received & proposer's Sent |
| TC-EX-02 | FR-EX-01 | Must | Propose exchange with 0 or 6 offered items | `422` validation error |
| TC-EX-03 | FR-EX-02 | Must | Offer another user's item, a Reserved item, or target listing itself | Rejected with `400/409/422` |
| TC-EX-04 | FR-EX-02 | Must | Propose exchange on own listing | Rejected (`BR-05`) |
| TC-EX-05 | FR-EX-02 | Must | Submit second `pending` proposal by same proposer on same target | Rejected (DB unique index `exchange_one_pending_idx`) |
| TC-EX-06 | FR-EX-03 | Must | View `GET /api/v1/exchanges?box=sent` and `?box=received` | Shows involved listings, counterparty, `my_role`, and current status |
| TC-EX-07 | FR-EX-04 | Must | Owner rejects a `pending` proposal | Status -> `rejected`; proposer notified (`exchange_rejected`) |
| TC-EX-08 | FR-EX-05 | Must | Owner accepts `pending` proposal when competing proposals exist | Target + offered items -> `reserved`; competing `pending` proposals touching any involved item -> `closed` in **one transaction**; affected users notified |
| TC-EX-09 | FR-EX-06 | Must | Proposer withdraws `pending` proposal | Status -> `withdrawn`; owner can no longer accept |
| TC-EX-10 | FR-EX-06 | Must | Non-proposer attempts withdraw; non-owner attempts accept/reject | Returns `403 Forbidden` |
| TC-EX-11 | FR-EX-07 | Must | Only proposer confirms handover (not owner yet) | `proposer_confirmed=true`, `owner_confirmed=false`; status **stays** `accepted` |
| TC-EX-12 | FR-EX-07 | Must | Second party confirms handover | Both true; status -> `completed`; all involved listings -> `unavailable` (`closed_reason='exchanged'`) |
| TC-EX-13 | FR-EX-07 | Must | Either party cancels an `accepted` exchange | Status -> `cancelled`; all involved listings return to `available` |
| TC-EX-14 | NFR-RE-03 | Must | **Concurrency:** Two owners accept competing proposals involving a shared listing simultaneously | Exactly one succeeds (`200`); the other rolls back cleanly (`409`); no partial `reserved`/`closed` state |
| TC-EX-15 | NFR-RE-03 | Must | **Atomicity:** Error forced mid-accept (e.g., notification failure) | Entire transaction rolls back; listings remain `available`, proposal remains `pending` |

### 5.6 Social Interaction (`messaging/` & `social/`)
| TC ID | Req ID | Priority | Scenario | Expected Result |
| --- | --- | --- | --- | --- |
| TC-SI-01 | FR-SI-01 | Must | Third user calls `GET /api/v1/conversations/{id}/messages` | Returns `403 Forbidden` |
| TC-SI-02 | FR-SI-02 | Must | Send message to user B | Conversation moves to top with unread count 1 |
| TC-SI-03 | FR-SI-03 | Must | Send message from browser B while browser A has conversation open | Appears in browser A within <=10 s without reload |
| TC-SI-04 | FR-SI-04 | Must | Recipient opens conversation | Unread count drops to 0 |
| TC-SI-05 | FR-SI-05 | Should | Comment on listing; delete own comment; owner deletes comment | Appears for all viewers; disappears after delete |
| TC-SI-06 | FR-SI-06..08 | Should | Guest reads feed; user creates post + comment & deletes own | Guests read-only; new post appears at top |
| TC-SI-07 | FR-SI-09 | Must | Receive exchange/giveaway/message event and mark notification read | Unread badge increments by 1, then decrements by 1 |
| TC-SI-08 | NFR-SE-08 | Must | Submit `<script>alert(1)</script>` in message/comment/description | Rendered as escaped plain text; script never executes |

### 5.7 Administration (`admin/`)
| TC ID | Req ID | Priority | Scenario | Expected Result |
| --- | --- | --- | --- | --- |
| TC-AD-01 | FR-AD-01 | Must | Report a listing or user; submit duplicate open report | First creates `open` report; duplicate rejected |
| TC-AD-02 | FR-AD-03 | Must | Regular user requests `GET /api/v1/admin/reports` | Returns `403 Forbidden` |
| TC-AD-03 | FR-AD-04 | Must | Admin removes reported content | Content hidden (`404` to others), owner notified, report `resolved` |
| TC-AD-04 | FR-AD-05 | Must | Admin suspends user with reason, then reinstates | Suspended user blocked (`403`); reinstated can log in again |
| TC-AD-05 | FR-AD-06 | Must | Admin dismisses report | Status `dismissed`, removed from open queue |
| TC-AD-06 | FR-AD-07 | Should | Admin adds/renames/deactivates category | Deactivated category unavailable for new listings |
| TC-AD-07 | FR-AD-08 | Could | Admin views `GET /api/v1/admin/actions` | Shows who took each action and when |

### 5.8 Cross-Cutting Non-Functional Tests
| TC ID | Req ID | Check | Target |
| --- | --- | --- | --- |
| TC-NF-01 | NFR-PE-01 | 50 concurrent users hitting key endpoints | p95 < 1.0 s |
| TC-NF-02 | NFR-PE-02 | Browse page load at 10 Mbps throttling | Cards + filters usable in <= 3 s |
| TC-NF-03 | NFR-RE-04 | Trigger unexpected server error | Standard JSON error envelope; no stack trace |
| TC-NF-04 | NFR-SE-02 | Call protected route with expired JWT | `401 Unauthorized` |
| TC-NF-05 | NFR-SE-04 | SQL injection strings in search/filter params | Safely handled by parameterized ORM queries |
| TC-NF-06 | NFR-US-02 | Inspect all screens at `360px` width | Zero horizontal scrolling |
| TC-NF-07 | NFR-US-04 | Lighthouse accessibility audit on main screens | Score >= 85; contrast >= 4.5:1; alt text |

---

## 6. User Acceptance Testing (UAT) Plan (`NFR-US-01`)

- **Participants:** 5–10 AAU students (recruited by Kedist under `K4`) who have not used the app before.
- **Window:** December 22–26, 2026 (or scheduled pilot window prior to final submission).
- **Device:** Participant's own smartphone browser (primary) or laptop resized to mobile width (`360–412px`).
- **Pre-session checklist:**
  - [ ] Wake Render backend at least 10 minutes before session (`NFR-AV-02`).
  - [ ] Verify local Docker fallback is ready (`NFR-AV-03`).
  - [ ] Reset/prepare demo accounts and seed listings (at least 1 Sale, 1 Giveaway, 1 Exchange).
  - [ ] Give participants only the scenario prompt — **no UI hints** during timing.

### Four core timed tasks (`NFR-US-01`)
| Task | Prompt given to participant | Success condition | Time limit |
| --- | --- | --- | --- |
| **UAT-1: List an item** | "Post a used textbook for sale at 350 ETB with a photo." | Listing created and visible in Browse / My Listings | <= 3:00 min |
| **UAT-2: Give one away** | "Find a free item and express interest with a short note." | Interest saved; confirmation visible | <= 3:00 min |
| **UAT-3: Propose an exchange** | "Find an exchange listing and propose swapping one of your items." | Proposal appears under Sent as Pending | <= 3:00 min |
| **UAT-4: Send a message** | "Message a seller about one of their listings." | Message appears in conversation view | <= 3:00 min |

- **Pass threshold:** For **each** task, at least **80%** of participants finish unaided within 3 minutes.
- **Record results in:** [`uat-scoring-sheet.md`](uat-scoring-sheet.md).
- **Log any issues found in:** [`defect-tracking.md`](defect-tracking.md).
