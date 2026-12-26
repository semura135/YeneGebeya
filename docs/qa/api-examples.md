# YeneGebeya API Examples

- **Task ID:** `E6`
- **Source of Truth:** `docs/openapi.json` (OpenAPI 3.1)
- **Base URL (local Docker):** `http://localhost:8000/api/v1`
- **Auth:** `Authorization: Bearer <access_token>` (JWT, 24 h expiry)

> Always check `docs/openapi.json` for authoritative field constraints and status codes. This file provides copy-ready QA test payloads covering the standard error envelope and key flows (with complete coverage of `exchanges`).

---

## 1. Standard Error Envelope

All non-2xx responses return:

```json
{
  "error": {
    "code": "STRING",
    "message": "Plain English explanation"
  }
}
```

Example `409 Conflict`:

```json
{
  "error": {
    "code": "INVALID_TRANSITION",
    "message": "This proposal has already been accepted."
  }
}
```

---

## 2. Authentication (`auth and users`)

### Register — `POST /api/v1/auth/register`
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "full_name": "Abebe Kebede",
    "email": "abebe.test@aau.edu.et",
    "password": "Password1"
  }'
```

### Login — `POST /api/v1/auth/login`
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "abebe.test@aau.edu.et",
    "password": "Password1"
  }'
```

---

## 3. Exchanges Lifecycle (`exchanges`)

### 3.1 Create Proposal — `POST /api/v1/exchanges` (`201 Created`)
```bash
curl -X POST http://localhost:8000/api/v1/exchanges \
  -H "Authorization: Bearer $PROPOSER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "target_listing_id": 12,
    "offered_listing_ids": [34, 35],
    "message": "Happy to swap both textbooks for your calculator."
  }'
```

Validation rules (`ProposalCreate` / `FR-EX-01..02`):
- `offered_listing_ids`: **1 to 5** integer IDs, all owned by proposer, status `available`, never equal to `target_listing_id`.
- `target_listing_id`: must be an `available` listing of type `exchange` owned by another user.
- `message`: optional, max 500 characters.

Expected `201` response shape (`ProposalOut`):
```json
{
  "id": 7,
  "status": "pending",
  "message": "Happy to swap both textbooks for your calculator.",
  "target_listing": { "id": 12, "title": "Casio FX-991ES", "type": "exchange", "status": "available" },
  "offered_listings": [
    { "id": 34, "title": "Calculus I", "type": "exchange", "status": "available" },
    { "id": 35, "title": "Linear Algebra", "type": "exchange", "status": "available" }
  ],
  "proposer": { "id": 2, "display_name": "Abebe", "area": "6 Kilo" },
  "owner": { "id": 5, "display_name": "Hanna", "area": "4 Kilo" },
  "my_role": "proposer",
  "proposer_confirmed": false,
  "owner_confirmed": false,
  "created_at": "2026-12-24T07:00:00Z",
  "updated_at": "2026-12-24T07:00:00Z"
}
```

### 3.2 List Proposals — `GET /api/v1/exchanges` (`200 OK`)
`box` is **required** (`sent` or `received`). Optional: `listing_id`, `page`, `page_size`.
```bash
curl "http://localhost:8000/api/v1/exchanges?box=received&page=1&page_size=20" \
  -H "Authorization: Bearer $OWNER_TOKEN"
```

### 3.3 Get Proposal Detail — `GET /api/v1/exchanges/{proposal_id}` (`200 OK`)
```bash
curl "http://localhost:8000/api/v1/exchanges/7" \
  -H "Authorization: Bearer $OWNER_TOKEN"
```

### 3.4 Accept Proposal — `POST /api/v1/exchanges/{proposal_id}/accept` (`200 OK`)
Owner only. In **one transaction**: sets proposal -> `accepted`, target + offered listings -> `reserved`, competing `pending` proposals -> `closed`.
```bash
curl -X POST "http://localhost:8000/api/v1/exchanges/7/accept" \
  -H "Authorization: Bearer $OWNER_TOKEN"
```

### 3.5 Reject Proposal — `POST /api/v1/exchanges/{proposal_id}/reject` (`200 OK`)
Owner only, while `pending`.
```bash
curl -X POST "http://localhost:8000/api/v1/exchanges/7/reject" \
  -H "Authorization: Bearer $OWNER_TOKEN"
```

### 3.6 Withdraw Proposal — `POST /api/v1/exchanges/{proposal_id}/withdraw` (`200 OK`)
Proposer only, while `pending`.
```bash
curl -X POST "http://localhost:8000/api/v1/exchanges/7/withdraw" \
  -H "Authorization: Bearer $PROPOSER_TOKEN"
```

### 3.7 Confirm Handover — `POST /api/v1/exchanges/{proposal_id}/confirm` (`200 OK`)
Both parties must call this while `accepted`. First call keeps status `accepted`; second call sets status -> `completed` and all involved listings -> `unavailable` (`closed_reason='exchanged'`).
```bash
# Step 1: Proposer confirms (status remains "accepted")
curl -X POST "http://localhost:8000/api/v1/exchanges/7/confirm" \
  -H "Authorization: Bearer $PROPOSER_TOKEN"

# Step 2: Owner confirms (status becomes "completed")
curl -X POST "http://localhost:8000/api/v1/exchanges/7/confirm" \
  -H "Authorization: Bearer $OWNER_TOKEN"
```

### 3.8 Cancel Accepted Exchange — `POST /api/v1/exchanges/{proposal_id}/cancel` (`200 OK`)
Either party while `accepted`. Sets proposal -> `cancelled` and returns all involved listings to `available`.
```bash
curl -X POST "http://localhost:8000/api/v1/exchanges/7/cancel" \
  -H "Authorization: Bearer $OWNER_TOKEN"
```

---

## 4. Related Cross-Module Smoke Checks

### Browse Marketplace — `GET /api/v1/listings`
```bash
curl "http://localhost:8000/api/v1/listings?q=calculus&type=exchange&page=1&page_size=20"
```

### Unread Notifications — `GET /api/v1/notifications/unread-count`
```bash
curl "http://localhost:8000/api/v1/notifications/unread-count" \
  -H "Authorization: Bearer $USER_TOKEN"
```

### Admin Queue (should return `403` for normal users) — `GET /api/v1/admin/reports`
```bash
curl "http://localhost:8000/api/v1/admin/reports" \
  -H "Authorization: Bearer $USER_TOKEN"
```
