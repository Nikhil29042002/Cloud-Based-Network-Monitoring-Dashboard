# Verification

Run `docker compose -p netpulseqa -f compose.test.yml run --build --rm test` from the root. This creates a separate ephemeral PostgreSQL service on a project-specific network. The suite truncates only its dedicated pulse_test database. Never point it at a shared database. Remove it with `docker compose -p netpulseqa -f compose.test.yml down`.

From frontend run `npm ci`, `npm run lint`, `npm test`, `npm run build`. With the local stack running and .env available, run `npx playwright install chromium` and `npx playwright test`. The browser test takes over the local admin session. The benchmark uses the viewer session. Run `python scripts/benchmark.py` with backend development dependencies installed.

CI uses an isolated PostgreSQL service on the runner, applies Alembic, runs Ruff, Pytest with an 80% floor, stores coverage XML, then checks ESLint, TypeScript, Vitest, Vite and Compose image builds. No publishing or deployment steps.