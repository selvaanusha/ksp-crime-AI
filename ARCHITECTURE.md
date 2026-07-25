# Architecture — KSP Intelligent Conversational AI

## High-level overview

```
┌─────────────────────┐        HTTPS/JSON        ┌──────────────────────────┐
│   Next.js Frontend    │ ────────────────────────▶│      FastAPI Backend      │
│  (chat, dashboard,    │◀──────────────────────── │  (auth, CRUD, analytics,  │
│   records, admin UI)  │        JWT bearer         │   RBAC, audit logging)    │
└─────────────────────┘                           └───────────┬──────────────┘
                                                                │
                                       ┌────────────────────────┼─────────────────────────┐
                                       │                        │                         │
                              ┌────────▼────────┐     ┌─────────▼─────────┐     ┌─────────▼─────────┐
                              │   PostgreSQL      │     │   FAISS Vector      │     │   Claude API        │
                              │  (system of        │     │   Store (semantic   │     │  (NL→SQL, RAG        │
                              │   record — users,   │     │   search over FIR/  │     │   answer synthesis,  │
                              │   FIRs, crimes,      │     │   crime text)        │     │   summarization)     │
                              │   audit logs...)     │     └─────────────────────┘     └─────────────────────┘
                              └────────────────────┘
```

## Request lifecycle for a chatbot query

1. User submits a question in the chat UI (typed or via voice input).
2. `POST /api/chat/query` authenticates the JWT and resolves the caller's role/district.
3. **NL2SQL attempt**: Claude is prompted with a *whitelisted, read-only* schema
   description and asked to produce a single `SELECT` statement, or `NO_QUERY`.
   The statement is validated (single statement, `SELECT`-only, whitelisted tables,
   no DDL/DML keywords) before execution against Postgres with a row cap.
4. **RAG fallback**: if NL2SQL can't answer (fuzzy/descriptive questions, "similar
   cases", etc.), the query is embedded (SentenceTransformers) and matched against
   the FAISS index of FIR/crime text, filtered to the caller's authorized district.
5. **Answer synthesis**: Claude receives *only* the retrieved rows/snippets — never
   raw DB access — plus recent conversation history, and is instructed to ground
   every claim in that context, separate facts from analysis, refuse when the
   context is insufficient, and reply in the requested language (EN/KN/HI).
6. The response is tagged `database_fact`, `ai_summary`, or `refusal` so the UI can
   visually distinguish grounded facts from AI summarization, and every turn is
   persisted (ChatSession/ChatMessage) plus written to the audit log.

## Authorization model

- Roles: `admin`, `supervisor`, `analyst` (state-wide access), `investigator`
  (own district, read/write), `public_liaison` (very restricted read-only).
- Every list/detail endpoint applies a district filter unless the caller's role is
  state-wide, at the query layer — not just at the UI layer — so a non-admin token
  cannot retrieve another district's records even by calling the API directly.
- The NL2SQL prompt is given the same district restriction and instructed to filter
  by it; the generated SQL is still executed through the same SQLAlchemy session
  used by the rest of the app, so Postgres-level row visibility stays consistent.

## Why NL2SQL *and* RAG (not just one)?

- Structured, factual questions ("how many cybercrime cases in 2025", "who is
  investigating FIR 4587") are answered exactly and cheaply via SQL — no
  hallucination risk on numbers or names.
- Descriptive, fuzzy, or cross-document questions ("find cases similar to this
  FIR", "summarize what happened in this complaint") need semantic retrieval over
  free text, which SQL can't do well. RAG covers that gap.
- Keeping them as two distinct paths (rather than one blended prompt) makes it easy
  to audit *why* an answer was produced — the response always carries either the
  SQL used or the retrieved document references.

## Data model summary

| Table                  | Purpose |
|-------------------------|---------|
| `users`                  | Officer accounts, RBAC role, district |
| `crime_records`          | Master incident records |
| `firs`                   | Formal FIRs, optionally linked to a crime record |
| `missing_persons`        | Missing-person cases |
| `stolen_vehicles`        | Stolen/recovered vehicle tracking |
| `investigation_updates`  | Timeline entries against an FIR |
| `audit_logs`             | Immutable action trail |
| `chat_sessions` / `chat_messages` | Conversational memory for the AI assistant |

## Security layers

1. **Transport/auth**: JWT access + refresh tokens (bcrypt-hashed passwords).
2. **Authorization**: role + district scoping enforced per-endpoint via FastAPI
   dependencies (`app/dependencies.py`), not just in the frontend.
3. **Input validation**: Pydantic schemas on every write; NL2SQL output validated
   against a SQL whitelist/blacklist before execution (`app/utils/validators.py`).
4. **Field encryption**: sensitive columns (e.g. complainant contact numbers) are
   encrypted at rest with Fernet symmetric encryption and never exposed to the
   NL2SQL schema surface.
5. **Audit logging**: logins, CRUD writes, AI queries, exports, and admin actions
   are all recorded with actor, resource, and timestamp.

## Extending the system

- **Migrations**: the demo uses `Base.metadata.create_all()` for convenience;
  wire in Alembic (`alembic init`) for production schema evolution.
- **Vector store at scale**: swap `IndexFlatIP` for a FAISS `IndexIVFFlat`/HNSW or
  move to a managed Chroma/pgvector deployment once record counts grow beyond
  what a flat index can search quickly.
- **GIS**: `/api/analytics/hotspots` already returns lat/lng + severity; wire it
  into Google Maps, Mapbox, or Karnataka's GIS layer in the dashboard's map card.
- **Real-time notifications**: the current `/api/notifications` endpoint derives
  a feed on read; move to WebSockets/Server-Sent Events + a dedicated table for
  push-style alerts in production.
