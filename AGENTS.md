# Repository guidance

## Source documents

- `docs/SRS Document.md` is the functional and non-functional requirements baseline.
- `docs/Implementation and Task Allocation.md` defines the build approach, ownership, API contracts, and binding decisions. Where it resolves an SRS open issue, follow the brief and update the SRS through the assigned documentation task.
- `docs/openapi.json` is the authoritative API path, method, request, response, and authentication contract. Keep the implementation brief's API section as guidance, not a competing endpoint list.

## Team workflow

- Work on one task ID at a time and include it in the PR title.
- Start task branches from `dev`, named `feature/<task-id>-<short-name>`, and target pull requests to `dev`. Solomon coordinates release merges from `dev` to `main`.
- Keep edits within the task owner's module and shared `tests/`, except for tasks that explicitly own shared files.
- Do not change another module's schema, table, or service signature. Raise a `contract-change` issue first.
- Services receive the database session and do not commit. Use the shared transaction helper.
- Every PR needs review from the backup reviewer listed in the implementation brief.
- Do not commit credentials, local `.env` files, uploaded files, or generated build output.
- Reuse the existing directory layout, dependency manifests, workflows, and Docker setup instead of creating duplicate project setup.
- Copy `.env.example` to a local `.env`; do not commit it. Backend dependencies are in `backend/pyproject.toml`; frontend dependencies are in `frontend/package.json`. Do not add `uv.lock` while dependencies are unsettled.
- Put frontend-specific docs in `frontend/`, backend-specific docs in `backend/`, and cross-stack or database docs in `docs/`.
- Docker Desktop or Docker Engine with Compose is recommended when available, but not required if the device cannot run Docker.

## Completion

- Meet the task's SRS acceptance criteria and include the required tests.
- Keep API schemas consistent with the implementation brief and published OpenAPI contract.
- Include a migration for schema changes; do not edit a migration after it has merged.
- Validate ownership, roles, and input on the server.
