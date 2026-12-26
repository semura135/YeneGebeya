# Implementation and Task Allocation: Community Marketplace Platform

## 0. How to use this document

- You are working as ONE named owner at a time. Only edit files inside that owner’s module folders (section 4) unless a task says otherwise.
- Never change a table, schema or service signature owned by someone else. Open a GitHub issue tagged `contract-change` instead.
- Every task lists its requirement IDs. Implement exactly those, with the acceptance criteria from the SRS, and write the tests listed.
- If something is ambiguous, follow section 2 (Binding decisions). If still unclear, stop and ask; do not invent behavior.

## 1. Product and stack

Web app where users sell, give away, or exchange items, with private messaging, comments, a community feed and admin moderation. Pilot users: AAU students, mostly on phones.

| Layer | Choice |
| --- | --- |
| Frontend languages and libraries | JavaScript; React single-page application built with Vite. Jest and React Testing Library for frontend tests. Mobile-first (360 px minimum). |
| Backend languages and libraries | Python 3.11+; FastAPI, Pydantic v2, SQLAlchemy 2.x ORM. Pytest for backend tests. |
| Database | PostgreSQL 15+; Alembic for database migrations. |
| Auth | JWT bearer token, 24 h expiry, bcrypt or Argon2 hashing |
| Local development | Docker Compose to run the local stack. Team members should install Docker Desktop or Docker Engine with the Compose plugin. |
| Planned deployment | Vercel for the frontend and Render for the backend. This is the current plan and may be reconsidered as deployment constraints and requirements become clearer. |

The shared development and integration database is currently hosted on Render. The production database host and service tier are still to be confirmed. The deployment plan may change if provider limits, availability, cost, or other constraints affect the project.

Out of scope (do not build): payments, delivery, WebSockets (use polling), email or SMS, valuation, recommendations, native apps, multi-party exchanges. We will proceed to these and other selected features in phase II

## 2. Binding decisions (resolve open issues; change only via Solomon)

1. **Area** is a fixed list in table `areas`
2. **Images**: local volume in dev; Cloudflare R2 Standard in production behind `storage.save(file) -> path` and `storage.url(path)` in `core/storage.py`. Its current free allowance is 10 GB-month, enough for the SRS's estimated 3 GB pilot requirement; Solomon must configure the account and bucket before production deployment. (OI-03)
3. **Exchange completion needs both parties’ confirmation.** Each side sets its confirm flag; when both are true the proposal becomes Completed. Either party may Cancel while Accepted. (OI-04)
4. **In-app notifications are a Must** (a minimal list plus unread count). Every “inform the user” in the SRS means a call to `notify()`.
5. **Reserved listings cannot be set back to Available manually.** Only the giveaway cancel flow or exchange cancel flow may do that, through `set_listing_status`.
6. **Sale completion:** the owner marks a Sale listing sold. Listings carry `closed_reason` (`sold`, `given_away`, `exchanged`, `withdrawn`). Profile activity counts (FR-UM-08) are computed from `closed_reason` on Unavailable listings.
7. **Deleting a listing** is a soft delete (`removed = true`). It is blocked while Reserved. If it has Pending proposals or giveaway interests, those are closed and the affected users notified, in one transaction.
8. **Filters (FR-MP-05) are Must**, not Should.
9. **Categories** seeded: Books, Electronics, Clothing, Shoes, Beauty and Personal Care, Appliances, Other.
10. Prices are ETB, informational only. Email is never exposed through any public endpoint.

## 3. Roles and ownership

| Owner | Module | Requirements |
| --- | --- | --- |
| **Solomon** (lead) | `core/`, DB schema and migrations, seed, Docker, CI, deployment, integration, API client | NFR-PO, NFR-RE-02/03, NFR-SE-06 |
| **Natnael** | `users/`, `admin/` | FR-UM-01..09, FR-AD-01..08 |
| **Simretemedhn** | `listings/` | FR-LM-01..08 |
| **Lawgaw** | `marketplace/` | FR-MP-01..07 |
| **Semira** | `giveaways/`, `frontend/src/ui/` (design system) | FR-GA-01..07, NFR-US-02/04 |
| **Zufan** | `exchanges/`, test plan and QA | FR-EX-01..07 |
| **Yostina** | `messaging/` (incl. notifications) | FR-SI-01..04, FR-SI-09 |
| **Kedist** | `social/` (comments, feed), docs, coordination | FR-SI-05..08 |

Backup reviewer for each module is the next person in this table (Natnael is backed up by Simretemedhn, and so on; Kedist is backed up by Solomon). Every PR needs the backup’s review.

## 4. Repository layout

```
repo/
  docker-compose.yml  .env.example  README.md  AGENTS.md
  backend/
    alembic/  alembic.ini
    app/
      main.py
      core/        # Solomon: config, db, security, errors, storage, tx
      modules/
        users/      listings/   marketplace/   giveaways/
        exchanges/  messaging/  social/        admin/
          # each: models.py schemas.py router.py service.py tests/
    tests/         # cross-module and concurrency tests
    seed.py
  frontend/
    src/
      api/          # Solomon: generated client from OpenAPI
      ui/           # Semira: shared components
      features/     # one folder per module, owned by that module's owner
      pages/  app/
  docs/
```

Layer rules inside a module:

- `models.py`: SQLAlchemy tables. Only the owner edits.
- `schemas.py`: Pydantic request/response models. This is the API contract.
- `router.py`: thin; validates, calls service, returns schema. No business logic.
- `service.py`: business rules. The only file other modules may import from.
- Other modules may read another module’s tables (foreign keys, joins) but must NEVER write to them. Call that module’s service function.

## 5. Database schema

`database/schema.sql` is the initial PostgreSQL DDL baseline. The initial Alembic revision is `backend/alembic/versions/20261220_0001_initial_schema.py`; it has been applied to the shared Render development database. The SQL file defines 15 application tables and the `user_activity` view. The SRS lists 13 logical product entities; `areas` and `admin_actions` are supporting tables in the physical schema.

The SQL file is the source for table names, column types, defaults, foreign keys, constraints, indexes, triggers, and the view. It also records module ownership. The schema uses integer identity keys for `areas` and `categories`, bigint identity keys for user and activity records, `timestamptz` timestamps, and soft deletion for public content where specified.

Treat the initial migration and its SQL baseline as immutable after application. Schema changes require a new Alembic revision and a `contract-change` issue when they affect an owned table or shared service contract. Apply migrations with `python -m alembic upgrade head` from `backend/`.

The Python setup files for the database connection and Alembic migrations (`backend/app/core/database.py`, `backend/alembic/env.py`, and the migration revision) are an initial working setup. Solomon will improve them as part of the shared foundation and integration work. Other members can focus on their assigned tasks and do not need to refactor these files.

## 6. State machines (enforce in services, never in the UI only)

**Listing status:** `available` to `reserved` (giveaway recipient selected, or exchange accepted); `reserved` to `unavailable` (handed over, or exchange completed); `reserved` to `available` (giveaway selection cancelled, or exchange cancelled); `available` to `unavailable` (owner marks sold or withdrawn). The owner may not move a Reserved listing manually (decision 5).

**Exchange proposal:** `pending` to `accepted`, `rejected`, `withdrawn` (by proposer), or `closed` (another proposal on the same items was accepted). `accepted` to `completed` (both confirmed) or `cancelled` (either party).

**Reports:** `open` to `resolved` or `dismissed`.

## 7. Shared services (signatures are frozen; callers never reimplement)

| Function | Owner | Contract |
| --- | --- | --- |
| `get_current_user`, `require_user`, `require_admin` (FastAPI dependencies) | Natnael | Reject missing or expired tokens (401), suspended users (403), non-admins on admin routes (403) |
| `set_listing_status(db, listing_id, new_status, closed_reason=None)` | Simretemedhn | Locks the row (`FOR UPDATE`), validates against the state machine, raises `InvalidTransition`. Never commits. |
| `notify(db, user_id, type, link)` | Yostina | Inserts a notification. Never commits. |
| `storage.save`, `storage.url`, `images.process_upload(file)` | Solomon (storage), Simretemedhn (image processing) | Validate content type and size, resize to 1280 px long side, thumbnail at most 100 KB, random file names |

**Transaction rule (NFR-RE-03):** services receive the `db` session and never call `commit()`. The router-level handler (or one top-level service function) commits once at the end and rolls back on any exception. Solomon provides `core/tx.py` with a `transaction()` context manager and one worked example. Accepting an exchange and selecting a giveaway recipient must lock every involved listing row with `SELECT ... FOR UPDATE` in ascending id order (avoids deadlocks) before changing anything.

**Errors:** all errors return `{ "error": { "code": "STRING", "message": "plain English" } }`. Never leak stack traces. Generic login failure message only.

## 8. API contract

[`docs/openapi.json`](openapi.json) is the authoritative OpenAPI 3.1 contract. It defines paths and methods, parameters, request and response bodies, status codes, bearer authentication, and the shared error envelope. The base path is `/api/v1`; list endpoints use `page` and `page_size` where specified. The contract is reviewed with the feature owners and changed through a reviewed PR. Do not maintain a second endpoint list here.

Feature ownership follows section 3: Natnael owns users and admin; Simretemedhn owns listings; Lawgaw owns marketplace; Semira owns giveaways; Zufan owns exchanges; Yostina owns messaging and notifications; Kedist owns social features. Each owner implements their assigned operations from the OpenAPI contract and checks ownership and roles on the server. The business state rules in sections 6 and 7 still apply.

The frontend client is generated from `docs/openapi.json` as part of S5. Polling behavior is defined by the contract and SRS; while a conversation is open, fetch new messages every 10 seconds or less and the unread count every 30 seconds.

## 9. Frontend rules

- Mobile first: bottom tab bar on phones, top bar on desktop. No horizontal scroll at 360 px.
- All API calls go through `src/api/` (generated from OpenAPI). Never hand-write `fetch` with your own shapes.
- Use components from `src/ui/` (Button, Badge, FormField, Card, Modal, EmptyState, Layout). No custom CSS for buttons, badges or form fields.
- Listing type is always text plus colour. Destructive actions confirm. Errors appear next to the field in plain English. Empty states say what to do next. Escape all user text (React default; never use `dangerouslySetInnerHTML`).
- The listing detail page shell belongs to Lawgaw. It renders slots: `<GiveawayPanel>` (Semira), `<ExchangePanel>` (Zufan), `<MessageSellerButton>` (Yostina), `<ReportButton>` (Natnael), `<CommentsSection>` (Kedist). Each owner exports their panel from their `features/` folder.
- Guests see a login prompt on any non-read action and return to the same page after login (FR-MP-06).

## 10. Task allocation

Each task has an ID, an owner, a clear result, and any task it depends on. Coding tasks must include the tests required by the SRS. Design and documentation tasks must leave a reviewable design or document.

**Already complete:** the 16-page Figma design set is in `frontend/src/pages/pages_png/`. It is a shared project input, not an assigned team task.

### Solomon: foundation and integration

| ID | Task | Depends on |
| --- | --- | --- |
| S1 | **Complete:** set up the repository layout, local Docker setup, example settings, README, agent guidance, and CI workflow | none |
| S2 | Set up shared backend basics: application settings, database connection, standard error messages, transaction helper, local image storage, and browser access settings | S1 |
| S3 | **Complete:** define the agreed database tables and create and apply the first migration | S1 |
| S4 | Add starter data: areas, categories, one admin account, demo users, and demo listings | S3 |
| S5 | Review the published OpenAPI contract with each owner, provide temporary endpoints, and generate the frontend API client | S2, S3 |
| S6 | Bring the parts together; deploy the alpha; set up HTTPS, daily database backups and a restore rehearsal, an uptime check, and a local Docker demo fallback | all feature and shared-service tasks |

### Natnael: users and admin

| ID | Task | Requirements | Depends on |
| --- | --- | --- | --- |
| N1 | Build sign-up, sign-in, and sign-out; require passwords of at least 8 characters with a letter and a number; expire tokens after 24 hours; after 5 failed logins in 15 minutes, block login for 15 minutes; block suspended accounts | FR-UM-01..04, 09, NFR-SE-01/02/07 | S2, S3 |
| N2 | Check every protected request on the server: the user must be signed in, own the item, or be an admin as appropriate. Publish these shared checks early | NFR-SE-03 | N1 |
| N3 | Let users view and edit profiles, change passwords, and see activity counts; never show email on public profiles | FR-UM-05..08, NFR-PR-01/02 | N2 |
| N4 | Let the app show areas and categories, and let admins manage categories | FR-AD-07 | N2 |
| N5 | Let users submit reports; give admins a report queue and actions to remove content, dismiss reports, suspend or reinstate users, and view the action log; add the report entry point | FR-AD-01..06, 08 | N2 |
| N6 | Build the sign-up/sign-in, profile editing, and admin screens, including the report form | FR-UM-01..09, FR-AD-01..08 | N1-N5, S5, D1 |

### Simretemedhn: listings

| ID | Task | Requirements | Depends on |
| --- | --- | --- | --- |
| L1 | Let owners create, edit, and hide/remove listings. Check fields for each listing type. Removing a listing must also close affected interests and offers and notify their users; do not permanently erase the listing | FR-LM-01..03, 05, 06, 08 | N2 |
| L2 | Allow 1 to 5 images per listing; reject unsupported file types, a sixth image, or a file over 5 MB. Resize images to at most 1280 px on the long side, make previews no larger than 100 KB, and use random stored names | FR-LM-04, NFR-PE-03, NFR-SE-05 | S2 |
| L3 | Provide the shared, safe way to change a listing between Available, Reserved, and Unavailable; publish it early | FR-LM-07 | S3 |
| L4 | Let an owner mark a sale as sold or withdraw an available listing | FR-LM-07, decision 6 | L3 |
| L5 | Build the create/edit listing form, image uploader, and My Listings screen. Use the same form for new and edited listings, with fields that match the listing type | FR-LM-01..08 | L1-L4, S5, D1 |

### Lawgaw: marketplace and SRS

| ID | Task | Requirements | Depends on |
| --- | --- | --- | --- |
| M1 | Show available listings, newest first, 20 per page; add keyword search and combined filters | FR-MP-01, 02, 05, NFR-PE-02 | L1 |
| M2 | Return listing details, the owner summary, images, and which actions the current visitor may take | FR-MP-03, 04, 07 | L1 |
| M3 | Build the home/browse and listing detail screens, connect the filter screen, and return guests to the listing after sign-in | FR-MP-01..07 | M1, M2, S5, D1 |
| M4 | Finish and review the SRS updates: initial categories, survey limitations, performance targets, and filters marked Must | none | none |

### Semira: design system and giveaways

| ID | Task | Requirements | Depends on |
| --- | --- | --- | --- |
| D1 | Build shared buttons, forms, cards, badges, dialogs, and layout components from the completed Figma design | NFR-US-02/04 | none (design complete) |
| G1 | Let users show and withdraw interest in a giveaway; let its owner see interested users | FR-GA-01, 02, 06, 07 | L1 |
| G2 | Let an owner choose a recipient, hand over the item, or cancel the choice. Keep the listing and notification updates together so they succeed or fail as one action | FR-GA-03..05, BR-03/04 | L3, Y2 |
| G3 | Build the giveaway panel and interest list, including the selected-recipient, handover, and cancel states | FR-GA-01..07 | G1-G2, M3 |

### Zufan: exchanges and QA

| ID | Task | Requirements | Depends on |
| --- | --- | --- | --- |
| E1 | Let a user offer 1 to 5 of their own available listings for another user's available exchange listing; reject invalid or self-directed offers | FR-EX-01, 02 | L1 |
| E2 | Let the listing owner accept or reject an offer, and let its sender withdraw it. When accepted, reserve all involved listings and close competing offers together | FR-EX-04..06, BR-03/04 | L3, Y2 |
| E3 | Let both people confirm the handover before marking the exchange complete; either person can cancel while it is accepted | FR-EX-07 | E2 |
| E4 | Show each user's sent and received offers, the listings involved, and each offer's status | FR-EX-03 | E1 |
| E5 | Build the exchange panel, offer form, and My Exchanges screen | FR-EX-01..07 | E1-E4, M3 |
| E6 | Prepare the test and user-trial plan, API examples, a test for two owners accepting at once, defect tracking, and a scoring sheet | NFR-US-01, NFR-RE-03 | none; continues throughout the project |

### Yostina: messaging and notifications

| ID | Task | Requirements | Depends on |
| --- | --- | --- | --- |
| Y1 | Let two users start or reopen one conversation per listing, exchange messages, and see read/unread counts. Only the two participants may view it | FR-MP-07, FR-SI-01, 02, 04 | N2 |
| Y2 | Add the shared way to notify a user and the notification list/read actions; publish it early | FR-SI-09 | S3 |
| Y3 | Let an open conversation check for new messages every 10 seconds or less; apply account suspension checks | FR-SI-03 | Y1 |
| Y4 | Build the message list and conversation screens, message-seller button, notification list, and unread badge | FR-MP-07, FR-SI-01..04, 09 | Y1-Y3, S5, D1 |

### Kedist: social, docs, coordination

| ID | Task | Requirements | Depends on |
| --- | --- | --- | --- |
| K1 | Let users comment on listings and delete their own comments; let listing owners remove comments on their listings | FR-SI-05 | L1 |
| K2 | Let users publish and remove their own posts, browse the feed, and comment on posts | FR-SI-06..08 | N2 |
| K3 | Build the listing comments and community feed screens, including the post composer, optional image, and post comment thread | FR-SI-05..08 | K1-K2, M3 |
| K4 | Keep the task board, meeting notes, and risk list up to date; recruit 5 to 10 UAT students; reconcile the 333 function-point estimate with the project plan; prepare the final report | none | none |

The page inventory in `frontend/src/pages/README.md` lists additional states that the relevant feature owners should include in their screens; these do not require another Figma task.

## 11. Build order

The arrows below mean “finish the item on the left before starting the item on the right.” Tasks in the same group can proceed at the same time when their listed dependencies are met.

1. **Already complete:** S1 (common repository setup), S3 (initial database schema and migration), and the shared Figma design.
2. **Start in parallel:** Solomon continues S2. Kedist can continue K4; Zufan can start E6; Lawgaw can review M4; Semira can start D1 because the Figma design is complete.
3. **After S2 and S3:** Solomon starts S5 and S4; Natnael starts N1. After S3 alone, Simretemedhn can start L3 and Yostina can start Y2. S5 requires agreeing with each owner on what each API receives and returns.
4. **After N1:** Natnael publishes N2. After N2, Natnael can do N3-N5, Simretemedhn can do L1, Yostina can do Y1, and Kedist can do K2. Simretemedhn can also do L2 after S2. These can proceed in parallel.
5. **After L1:** Lawgaw can do M1 and M2; Semira can do G1; Zufan can do E1; Kedist can do K1. Simretemedhn can do L4 after L3. Semira's G2 and Zufan's E2 can start after both L3 and Y2.
6. **Frontend work:** M3 waits for M1, M2, S5, and D1. N6 waits for N1-N5, S5, and D1. L5 waits for L1-L4, S5, and D1. G3 waits for G1-G2 and M3; E5 waits for E1-E4 and M3; Y4 waits for Y1-Y3, S5, and D1; K3 waits for K1-K2 and M3.
7. **Integration and release:** Solomon coordinates S6 after the feature and shared-service tasks are integrated. Zufan continues E6 testing and user-trial preparation throughout the work.

If time runs short, cut in this order: FR-AD-08 dashboard, post and feed (FR-SI-06..08), listing comments, activity counts, then FR-SI-09 extras beyond the minimal list. Never cut a Must.

## 12. Definition of done (per task)

- Start from the shared `dev` branch. Make task branches named `feature/<task-id>-<name>` from `dev` and open reviewed PRs back to `dev`; follow the repository's configured PR rules. Solomon coordinates releases from `dev` to `main`.
- The PR receives the assigned backup review listed in section 3.
- Meets the SRS acceptance criteria for every listed requirement ID.
- Tests written and passing (Pytest or Jest), lint clean.
- Backend routes match `docs/openapi.json`; no schema change without an issue.
- Migration included if the schema changed (one migration at a time, never edit merged ones, rebase before generating).
- No secrets in the repo, input validated server-side, ownership or role check on every protected endpoint.

## 13. Non-functional targets to keep in mind

95% of API calls under 1 s at 50 concurrent users; browse usable in 3 s at 10 Mbps; images resized to 1280 px, thumbnails at most 100 KB; tokens expire in 24 h; five failed logins block an account for 15 minutes; HTTPS only; all screens work at 360 px; v1.0 has no critical open defects.

## 14. Rules for the coding agent

- Work on one task ID at a time and say which one in the PR title.
- Do not touch files outside the task owner’s module and `tests/`.
- Prefer calling the shared services in section 7 over writing similar logic.
- When a task depends on something not yet merged, code against the stub from S5 and do not reimplement the dependency.
- Do not add features, endpoints or tables not listed here. Propose them in an issue.

## 15. Contributor onboarding and shared workflow

1. **Use the existing setup.** The directory layout, dependency manifests, CI workflows, and Docker setup are already in the repository. Read and extend those files instead of creating duplicate setup or competing workflows.
2. **Read `AGENTS.md`.** It contains the current shared instructions for coding agents. Keep shared project context in this brief and `AGENTS.md` so team members and agents work from the same guidance.
3. **Find task details in `docs/`.** The task allocation, API contract, decisions, and project guidance are in this folder.
4. **Use the SRS Markdown baseline.** The exported SRS is `docs/SRS Document.md`. A PDF can be added if someone needs it to inspect diagrams or formatting.
5. **Use the declared dependencies.** Backend dependencies are in `backend/pyproject.toml`; frontend dependencies are in `frontend/package.json`. Do not add `uv.lock` while the dependency set is still changing. Add or update lockfiles when the team settles the dependency-management approach.
6. **Keep local environment settings local.** Copy `.env.example` to `.env`, set local values, and never commit `.env` or credentials.
7. **Document changes where they belong.** Put frontend-specific documentation in `frontend/`, backend-specific documentation in `backend/`, and cross-stack, API, or database documentation in `docs/`.
8. **Docker is recommended, not required.** Docker Desktop or Docker Engine with Compose is useful when supported by a device. If it is unavailable, use the documented local tools for the relevant stack.
9. **Respect module ownership.** Responsibilities overlap and shared contracts are sensitive. Work within the assigned module; coordinate with its owner before touching shared or cross-module code. For schema or service-signature changes, raise a `contract-change` issue.
10. **Integrate through `dev`.** Base task branches on `dev` and target PRs to `dev`. Do not push task work directly to `main`; follow the repository's PR rules. Solomon coordinates release merges from `dev` to `main`.
