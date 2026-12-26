# API guide

Open [Swagger](http://localhost:8000/docs) or [ReDoc](http://localhost:8000/redoc) for request bodies and parameters. Use /api/v1 except for health, readiness and WebSockets. Sign in with POST /auth/login using email and password in JSON. Keep the response cookies. POST /auth/refresh rotates the refresh credential, GET /auth/me returns the role and POST /auth/logout revokes the session. Browser writes must use the configured origin. Cookies are HttpOnly and SameSite Strict.

| Resource | Operations |
|---|---|
| /devices | GET with q, location, status, page, limit, sort and desc, POST inventory |
| /devices/{id} | GET, PUT and DELETE. GET suffixes /metrics, /history and /alerts |
| /metrics | GET /latest, /history, /summary |
| /dashboard | GET /overview, /performance, /device-status, /top-devices |
| /alerts | GET list with state, q, page and limit. GET /statistics or /{id}. PATCH /{id}/acknowledge or /{id}/resolve |
| /alert-rules | GET and POST. PUT or DELETE /{id} |
| /notifications | GET most recent 50. PATCH /{id}/read only for current user |
| /reports | GET /devices, /alerts or /metrics for CSV |
| /health and /ready | GET process health and database initialization respectively |
| /ws/metrics and /ws/alerts | Authenticated WebSocket snapshots and heartbeat JSON |

Inventory and rule writes, incident changes and CSV require Administrator. Viewer can read monitoring resources and mark their own notifications. Invalid input returns 422, missing records 404, duplicate identities 409, invalid sessions 401, unauthorized roles 403 and excessive login attempts 429. Collection limits reach 250 per page. Supply minutes from 1 to 10080 or ISO 8601 start and end with time zones. Default range is one hour. Reports export inventory, selected time buckets or up to 50,000 incidents. The UI exports seven days of incidents and all devices irrespective of table filters.