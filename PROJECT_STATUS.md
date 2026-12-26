# Verification record

## Completed locally

- Docker Compose configuration validated. Built and ran PostgreSQL 16, Alembic and seed job, single simulator, FastAPI and Nginx with React.
- SQL confirmed inventory by type, five locations and 172,800 initial history rows. Paused ingestion and restarted PostgreSQL. All 192,960 rows and both timestamp bounds were unchanged. Resumed ingestion.
- OpenAPI exposed 33 HTTP operations. Two WebSocket channels passed authenticated snapshot tests. API tests covered roles, JWT rotation, device CRUD, filters, aggregation, alerts, rules, notifications and CSV.
- 54 Pytest passes with 421 of 440 backend lines covered (95.68%). One Starlette test-client dependency deprecation warning. 12 Vitest passes. Ruff, ESLint, strict TypeScript, Vite production build passed. Vite reported a large JS chunk.
- Chromium smoke passed including login, live timestamp change, time filter, search, device details, incident inspection, analytics, mobile layout and logout. Screenshots in docs/screenshots. Incident mutations tested via API.
- Local benchmark completed with 80 successful requests. See docs/benchmark-results.md. Git ignores secret and dependency files. QA database stopped. Local app stack left running.

## Pending external or longer-running verification

GitHub Actions has not run remotely. AWS and Linux host deployment, public TLS, prolonged retention, multi-user load and browsers beyond Chromium remain unverified. No cloud resources, remote repository or external publication created.