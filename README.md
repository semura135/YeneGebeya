# YeneGebeya Community Marketplace

A mobile-first community marketplace for AAU students to sell, give away, or exchange items. The planned platform also includes private messaging, comments, a community feed, and admin moderation.

## Project status

This repository contains the initial development scaffold. Feature implementation is not in place yet. The [SRS](docs/SRS%20Document.md) is the requirements source of truth. The [implementation brief](docs/Implementation%20and%20Task%20Allocation.md) defines the build approach, task ownership, and binding decisions. The API contract is in [docs/openapi.json](docs/openapi.json).

## Planned stack

- **Frontend:** React SPA with Vite, JavaScript, mobile-first layout
- **Backend:** FastAPI, Python 3.11+, Pydantic v2, SQLAlchemy 2.x
- **Database:** PostgreSQL 15+ with Alembic migrations
- **Authentication:** JWT bearer tokens with 24-hour expiry
- **Local infrastructure:** Docker Compose
- **Tests:** Pytest for the backend; Jest and React Testing Library for the frontend

## Repository layout

```text
backend/
  alembic/                 Database migrations
  app/
    core/                  Shared configuration, database, security, storage, and transaction services
    modules/               Feature modules, each with a tests/ directory
      users/               Profiles and authentication
      listings/            Listing management
      marketplace/         Browse and listing details
      giveaways/           Giveaway interests and handover
      exchanges/           Exchange proposals and completion
      messaging/           Conversations, messages, notifications
      social/              Feed and comments
      admin/                Reports and moderation
  tests/                   Cross-module and concurrency tests
frontend/
  src/
    api/                   Generated API client
    ui/                    Shared design-system components
    features/              Feature-specific frontend code
    pages/                 Page components
    app/                   Application shell and routing
docs/                      SRS, implementation brief, and API contract
  openapi.json             Authoritative API contract
database/
  schema.sql               Initial PostgreSQL schema baseline
```

## Development

### Local development

1. Copy `.env.example` to `.env` and set local values for `POSTGRES_PASSWORD` and `JWT_SECRET_KEY`.
2. Start the services with `docker compose up --build`.
3. Apply the initial schema to the local database with `docker compose run --rm api python -m alembic upgrade head`.
4. Open the frontend at `http://localhost:5173`; the API health endpoint is `http://localhost:8000/health`.

The API currently exposes only a health endpoint; feature routes are still being implemented. The initial database schema and Alembic migration are in place. The shared Render development database has the initial migration applied; production database hosting remains subject to the deployment decision. Do not commit `.env` or real credentials.



