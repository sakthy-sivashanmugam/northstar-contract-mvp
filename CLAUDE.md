# CLAUDE.md — Northstar Supplier Contract Management MVP

Guidance for AI coding agents and humans working in this repo. Read together with:
- [PRODUCT.md](PRODUCT.md): scope and acceptance criteria (**source of truth for scope**)
- [DESIGN.md](DESIGN.md): UX direction

## Project purpose

An internal MVP that gives **Procurement Users** and **Business Owners** a single view of supplier contracts, their expiry status (Active / Expiring Soon / Expired, with 0–30 / 31–60 / 61–90 buckets), and a **one-time 90-day expiry alert** with catch-up, shared-mailbox fallback, a long-notice-period flag and an audit trail. It is built by a 2-person Forward Deployed Engineering team on sample data.

## Technology stack

| Layer | Choice |
|---|---|
| Backend | Python + FastAPI (served locally with uvicorn) |
| Validation | Pydantic (+ pydantic-settings for configuration) |
| ORM | SQLAlchemy 2.x (psycopg 3 driver) |
| Database | PostgreSQL |
| Authentication | JWT (PyJWT, HS256) with bcrypt password hashing; seeded local accounts only |
| Frontend | React + TypeScript + Vite, with React Router; Public Sans via @fontsource |
| Backend/API tests | pytest (FastAPI TestClient via httpx) |
| End-to-end tests | Playwright |
| Notifications | Email sandbox/mock only |
| Collaboration | Git + GitHub |

Do not add frameworks, services or infrastructure beyond this list without team agreement.

## Architecture approach

- **API-first.** The FastAPI backend is the single source of business logic. The React frontend only consumes the API.
- **Derived, not stored, status.** Expiry status and bucket are calculated from the end date and the current date, in one tested backend module. The frontend does not recalculate them.
- **Injectable "today".** All date-dependent logic takes the current date as an input (or through an injectable clock), so tests can pin dates.
- **Idempotent alert job.** The 90-day alert job can be run any number of times. "Alert once" and catch-up are enforced by persisted alert state (backed by a database constraint), not by the exact run date.
- **Notification behind an interface.** Email sending goes through an adapter. The MVP uses only the sandbox/mock implementation.
- **Audit trail is append-only** through the application.
- Follow the team's approved database and API designs. Do not redesign the schema or endpoints without agreement.

## Implementation sequence (do not skip ahead)

1. PostgreSQL schema + sample seed data
2. FastAPI endpoints + business logic (status/buckets, alert job, fallback, flag, audit)
3. Backend/API tests (pytest)
4. React frontend
5. Frontend ↔ API integration
6. Playwright E2E tests

Each step should be working and tested before the next one is built on top of it.

## Coding and testing expectations

- Keep code small, readable and typed: Python type hints, Pydantic models at API boundaries, TypeScript `strict`.
- Business rules live in the backend service layer, not in route handlers or React components.
- **Test-first for business rules.** At a minimum, tests must cover:
  - status/bucket boundaries (days 0, 30, 31, 60, 61, 90, 91, and the past)
  - alert-once and re-run idempotency
  - catch-up after a missed run
  - shared-mailbox fallback when the Procurement Owner is missing
  - the notice-period flag (> 90 flagged, ≤ 90 not flagged)
  - audit records written for each alert
- API tests cover success paths, validation errors and not-found cases.
- Playwright covers the primary journey: list → search/filter → details → status → alert history.
- Tests must not depend on the real current date or on real email.
- Every acceptance criterion in PRODUCT.md §6 should map to at least one test.

## Security expectations

- No secrets in the repo. Use environment variables, and commit only a `.env.example` with placeholder values.
- Use only sample/representative data. Never commit real contract, supplier or personal data.
- Validate all API input with Pydantic, and use SQLAlchemy parameterised queries (no string-built SQL).
- Do not leak stack traces or internal errors in API responses.
- Restrict CORS to the local frontend origin.
- Never send real email. The notification adapter must point at the sandbox/mock.
- Keep dependencies minimal and pinned.

## Git workflow

- `main` is always working. Do the work on short-lived feature branches (e.g. `feat/alert-job`, `test/status-boundaries`).
- Small, focused commits with clear messages.
- Open a pull request for every change. The other team member reviews it before merging.
- Tests must pass before merging.
- Do not commit generated files, `.env`, local databases or `node_modules`.
- Do not push or merge without a human asking for it.

## Scope boundaries

Build only what is in [PRODUCT.md §4](PRODUCT.md). In particular, **do not implement**: contract creation or upload, supplier onboarding, renewal or approval workflows, SAP/ERP integration, document management/versioning, real Outlook/Teams integration, or production deployment.

If a task seems to need something out of scope, stop and ask. Do not quietly widen the scope.

## Rules for future AI / RAG / MCP work

- AI/LLM, RAG, MCP and vector databases are **out of scope for the core MVP**. Do not add them, their dependencies or "placeholder" hooks for them.
- Do not add AI-shaped abstractions in anticipation of future work. A clean API-first design is enough for later extension.
- Any future AI/RAG/MCP work must be proposed separately, approved by the team, and built as a separate, optional component that the core MVP does not depend on.
