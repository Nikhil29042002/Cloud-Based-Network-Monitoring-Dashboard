# NetPulse — Cloud-Based Network Monitoring Dashboard

NetPulse monitors **120 simulated devices across five Indian cities**. Run a private operations dashboard with live telemetry, historical analytics, incident workflows and two access roles. All data originates in the simulator. No network discovery or external credentials are required.

![Live dashboard](docs/screenshots/overview.png)

[Mobile screenshot](docs/screenshots/mobile.png) · [Architecture](docs/architecture.md) · [API](docs/api-documentation.md) · [Testing](docs/testing.md) · [EC2 deployment](docs/deployment.md) · [Interview guide](INTERVIEW_PREPARATION.md)

## Start locally

Use Docker Desktop with Linux containers on Windows or Docker Engine with Compose v2+ on Linux. Python 3.12 generates the initial secrets. Run from this repository root.

**PowerShell**
```powershell
if (!(Test-Path .env)) { py -3.12 scripts/setup.py }
docker compose up --build -d
docker compose ps
Get-Content .env | Select-String '^(ADMIN|VIEWER)_(EMAIL|PASSWORD)='
```

**Linux**
```bash
umask 077
test -f .env || python3 scripts/setup.py
docker compose up --build -d
docker compose ps
grep -E '^(ADMIN|VIEWER)_(EMAIL|PASSWORD)=' .env
```

Open [NetPulse](http://localhost:3000) using localhost so the origin matches. Sign in with the generated password for admin@netpulse.example or viewer@netpulse.example. Keep the output private. Administrators manage devices and rules, acknowledge and resolve alerts and export CSV. Viewers inspect data and manage their own message read state. First launch initializes 172,800 rows. Allow two live ticks for incidents to appear.

[FastAPI](http://localhost:8000/docs) · [ReDoc](http://localhost:8000/redoc) · [Health](http://localhost:8000/health) · [Readiness](http://localhost:8000/ready)

## How it works

```mermaid
flowchart LR
 B[React browser] <-->|HTTP and WebSockets| N[Nginx]
 N <-->|Compose network| A[FastAPI]
 A <--> P[(PostgreSQL 16)]
 S[Python simulator] -->|COPY and alerts| P
 I[Alembic and seed] --> P
```

- Python 3.12, FastAPI, Uvicorn, SQLAlchemy Core, psycopg, Alembic and Pydantic. Argon2 hashes passwords. Signed JWTs use HttpOnly cookies and server-side revocation.
- React, TypeScript, Vite, Tailwind, Lucide, React Router, Axios, TanStack Query, Recharts, React Hook Form and Zod.
- Inventory includes 25 routers, 35 switches, 30 servers, 15 firewalls and 15 wireless access points across Bengaluru, Hyderabad, Chennai, Mumbai and Pune.
- Explore latency, utilization, loss, CPU, memory and availability from 15 minutes through seven days. Use Analytics for date selection, P95 and location comparisons. See [aggregation definitions](docs/architecture.md).
- The versioned API covers auth, devices, metrics, dashboard, alerts, rules, notifications and reports. OpenAPI exposes 33 HTTP operations including probes and one parameterized report operation. Authenticated /ws/metrics and /ws/alerts streams send committed snapshots or heartbeat messages every three seconds. The UI reconnects with backoff and polls REST.

### Database

```mermaid
erDiagram
    DEVICES ||--o{ NETWORK_METRICS : produces
    DEVICES ||--o{ ALERTS : triggers
    ALERT_RULES o|--o{ ALERTS : classifies
    ALERTS ||--o{ NOTIFICATIONS : generates
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ AUDIT_LOGS : performs
    DEVICES {
      int id PK
      inet ip UK
      macaddr mac UK
      jsonb state
    }
    NETWORK_METRICS {
      int device_id PK,FK
      timestamptz ts PK
      boolean available
    }
    ALERTS {
      int id PK
      int rule_id FK
      int device_id FK
      timestamptz resolved
    }
```

See [schema notes](docs/database-schema.md) for indexes, cascades and retention.

## Configuration

The setup script exclusively creates .env. [.env.example](.env.example) documents keys. POSTGRES_USER, POSTGRES_DB and POSTGRES_PASSWORD configure the database. JWT_SECRET signs tokens. ADMIN_EMAIL, ADMIN_PASSWORD, VIEWER_EMAIL and VIEWER_PASSWORD seed accounts on first initialization. ORIGIN configures the permitted site. Set SECURE=true for HTTPS. INTERVAL defaults to 5 seconds, SEED to 42 and RETENTION to 7 days. Recreate services after configuration changes. Existing database users and application passwords are independent of subsequent seed edits.

## Verification

Docker Desktop on Windows with PostgreSQL 16 and Python 3.12 passed 54 Pytest cases with **95.68% backend line coverage**. Vitest passed 12 component tests. Chromium passed one end-to-end workflow including live refresh, navigation, device search, incident details and a mobile viewport. Ruff, ESLint, TypeScript, the Vite production build and Docker Compose startup passed locally. CI repeats automated checks and builds images on pushes and pull requests. Remote CI has not been run.

```sh
docker compose -p netpulseqa -f compose.test.yml run --build --rm test
cd frontend
npm ci
npm run lint
npm test
npm run build
npx playwright install chromium
npx playwright test
```

Use Node 22 for development. [Testing guide](docs/testing.md) explains isolation. [Local measurements](docs/benchmark-results.md) recorded 28.34 ms mean and 42.73 ms P95 for overview requests with four threads. All 80 requests succeeded. Results apply to this run only.

## Troubleshooting and limits

- Use `docker compose logs --tail 100 init api simulator web`. The init job should exit successfully. If readiness fails, check database health and credentials. If port binding fails, free localhost ports 3000 and 8000.
- For cookie failures check the exact origin, HTTPS setting and browser clock. Signing in again replaces the previous session for that account. Use separate browser profiles for simultaneous admin and viewer demos.
- Use `docker compose stop` to pause. The database uses a named volume. Avoid deleting it unless intentionally discarding all data. The raw history fills out to seven days as the simulator runs.
- Single-host demo with process-local throttling, one session per account and per-socket database polling. Long historical ranges may be expensive. No physical telemetry, external notifications or multi-host failover. Next steps include daily partitions, shared event fan-out, distributed throttling and longer load tests. See [EC2 guide](docs/deployment.md) before exposing any service.

## Repository

backend contains app, alembic and tests. frontend contains src, e2e and Nginx configuration. scripts holds setup and benchmarks. docs includes screenshots and operational guides. Compose and GitHub Actions coordinate builds. MIT licensed.