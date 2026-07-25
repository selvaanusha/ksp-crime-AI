# API Documentation — KSP Crime Intelligence Backend

Base URL (local): `http://localhost:8000`
Interactive Swagger docs: `http://localhost:8000/docs`
ReDoc: `http://localhost:8000/redoc`

All endpoints except `/api/auth/login` and `/health` require a JWT bearer token:

```
Authorization: Bearer <access_token>
```

## Authentication (`/api/auth`)

| Method | Path              | Access        | Description                          |
|--------|-------------------|---------------|---------------------------------------|
| POST   | `/register`       | Admin only    | Create a new officer account          |
| POST   | `/login`           | Public        | Returns access + refresh JWT tokens   |
| POST   | `/refresh`         | Public        | Exchange a refresh token for a new pair |
| GET    | `/me`              | Authenticated | Returns the current user's profile    |

## Crime Records (`/api/crime-records`)

| Method | Path        | Access                        | Description |
|--------|-------------|--------------------------------|--------------|
| GET    | ``          | Authenticated (district-scoped)| List/filter by district, crime_type, status |
| GET    | `/{id}`     | Authenticated (district-scoped)| Get single record |
| POST   | ``          | Investigator+                  | Create record |
| PUT    | `/{id}`     | Investigator+                  | Update status/severity/description |
| DELETE | `/{id}`     | Admin only                     | Delete record |

## FIR Management (`/api/firs`)

| Method | Path                       | Access          | Description |
|--------|----------------------------|-----------------|--------------|
| GET    | ``                         | Authenticated   | List FIRs (district-scoped) |
| GET    | `/{fir_number}`             | Authenticated   | Fuzzy-match lookup, e.g. "who is investigating FIR 4587" |
| POST   | ``                         | Investigator+   | Register new FIR (contact number encrypted at rest) |
| PUT    | `/{fir_id}`                 | Investigator+   | Update status / assign officer |
| POST   | `/{fir_id}/upload-pdf`      | Investigator+   | Upload scanned/typed FIR PDF, extracts text, indexes for RAG |
| POST   | `/{fir_id}/summarize`       | Authenticated   | Claude-generated concise summary (`?language=en|kn|hi`) |
| GET    | `/{fir_id}/similar-cases`   | Authenticated   | Semantic nearest-neighbor FIRs/crime records |

## Missing Persons (`/api/missing-persons`)
`GET` (list/filter), `POST` (Investigator+), `PUT /{id}/status` (Investigator+).

## Stolen Vehicles (`/api/stolen-vehicles`)
`GET` (list/filter incl. registration number), `POST` (Investigator+), `PUT /{id}/status` (Investigator+).

## Crime Analytics (`/api/analytics`)

| Path                        | Description |
|------------------------------|--------------|
| `/summary`                   | Headline KPI counts |
| `/crime-type-distribution`   | Pie-chart-ready counts by crime type |
| `/monthly-trends`            | Line-chart-ready counts by month |
| `/district-comparison`       | Bar-chart-ready counts by district |
| `/hotspots`                  | Lat/lng + severity for map overlay |
| `/investigation-status`      | Pie-chart-ready counts by FIR status |

All analytics are automatically scoped to the caller's district unless they hold
`admin`, `supervisor`, or `analyst` roles.

## AI Chatbot (`/api/chat`)

### `POST /query`
```json
{
  "session_id": "optional-uuid-to-continue-a-conversation",
  "message": "Show theft cases in Bengaluru",
  "language": "en"
}
```
Response:
```json
{
  "session_id": "uuid",
  "answer": "…",
  "answer_type": "database_fact | ai_summary | refusal",
  "sources": [{"type": "sql_query", "reference": "SELECT …", "snippet": "12 row(s) returned"}],
  "sql_used": "SELECT … (if NL2SQL path was used)"
}
```

**Pipeline:** the message is first attempted as a natural-language-to-SQL query against
a whitelisted, read-only schema view. If that fails or isn't applicable, the system falls
back to semantic (FAISS) retrieval over indexed FIR/crime text, then Claude composes an
answer grounded strictly in the retrieved context. Responses are tagged so the UI can
visually distinguish hard database facts from AI-generated summaries, and the system
refuses (rather than guesses) when nothing relevant is found or the user lacks access.

### `GET /sessions` / `GET /sessions/{id}/messages`
Chat history for the "Search History" sidebar.

## Admin Dashboard (`/api/admin`) — admin only
`GET /users`, `PUT /users/{id}/activate|deactivate`, `GET /audit-logs`,
`POST /reindex-vector-store` (rebuilds the FAISS index from current DB content).

## Notifications (`/api/notifications`)
`GET` — recent FIRs / missing-person alerts relevant to the caller's district.

## Reports (`/api/reports`)
`GET /crime-records/export` — CSV download (Investigator+).

## Security Notes
- All mutating and sensitive-read actions are written to `audit_logs`.
- NL2SQL only ever executes a single validated read-only `SELECT`; DDL/DML keywords,
  multiple statements, and non-whitelisted tables are rejected before execution.
- Complainant contact numbers are encrypted at rest (Fernet/AES) and never exposed
  through the NL2SQL schema surface.
- Role-based access control is enforced at the dependency layer on every router.
