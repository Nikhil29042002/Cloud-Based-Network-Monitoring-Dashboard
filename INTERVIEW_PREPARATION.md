# NetPulse interview preparation

## Two-minute explanation

I built NetPulse so I could demonstrate a monitoring system on a laptop without credentials for production infrastructure. It starts with 120 synthetic devices spread across five locations. A Python process generates latency, bandwidth utilization, packet loss, CPU and memory readings every five seconds. Each device has its own baseline, and some incidents affect a group at once. That lets me show how a shared degradation appears alongside individual failures.

The hardest design question was how to make ingestion and alerting consistent. A dedicated worker holds a PostgreSQL advisory lock. It bulk loads each batch and changes device status, incident records and notifications in one transaction. Consecutive breaches open an incident. Recovery requires a margin below the threshold, so a noisy signal does not keep opening and closing alerts.

FastAPI handles authenticated requests. PostgreSQL aggregates historical data into time buckets before it reaches React. Two WebSocket connections deliver updates from committed database state. If a connection drops, the client retries and still refreshes through HTTP. Viewers can inspect the network while administrators manage devices, rules and incidents.

I verified the system with an isolated PostgreSQL test service, 54 backend tests and 12 component tests. A Chromium workflow checks login, live updates, device search, incident details, analytics, mobile layout and logout. I also restarted PostgreSQL and verified the sample count and timestamp bounds survived. I would next address scale by sharing one event feed across connections, partitioning historical data and testing longer workloads.

## Design questions

1. **Why simulate devices?** A repeatable private inventory gives predictable failures without touching physical infrastructure.
2. **How is a simulated device identified?** An integer primary key remains stable through edits. IP, MAC and name have separate unique constraints.
3. **What does bandwidth mean here?** It is utilization as a percentage of capacity. Absolute throughput requires a link speed.
4. **Can loss rise without high latency?** Yes. Drops may happen before a queue grows. Observed delay covers responses that arrive.
5. **How do metrics evolve?** The prior deviation decays and a bounded random increment changes it. A seeded schedule overlays incidents.
6. **What creates correlated events?** A common time window raises latency and loss for a deterministic group of IDs.
7. **How do you stop duplicate writers?** One session holds a PostgreSQL advisory lock for the worker lifetime. Disconnecting releases it.
8. **How does initialization survive retries?** A unique singleton insert claims seed ownership inside the transaction. Failed seeds roll back.
9. **Why COPY?** It transfers a batch through one database protocol operation, reducing per-row round trips.
10. **Which index helps device history?** The primary key orders by device then time. A bounded backward scan retrieves recent samples.
11. **Why a second time index?** Global date filters and expiration cannot depend on knowing a device ID.
12. **How is P95 different from the mean?** P95 describes the high-delay tail using an interpolated ordered rank. A mean can hide occasional spikes.
13. **How do you bound chart data?** Choose bucket widths from the selected duration and compute aggregates in PostgreSQL.
14. **How does downtime affect availability?** Recorded outages count as unavailable. Missing telemetry is excluded, which can overstate coverage.
15. **Why two breach samples?** A single fluctuation changes immediate status but does not open an incident.
16. **How does hysteresis work?** Two readings at or below 95% of the warning limit close the incident. This leaves room for noise.
17. **What prevents duplicate incidents?** A partial unique index covers unresolved device and rule pairs.
18. **What is the difference between acknowledgement and resolution?** Acknowledgement records operator attention. Resolution ends the incident.
19. **How do browser sessions work?** Short access JWTs and rotating refresh JWTs travel in HttpOnly cookies. Database session IDs allow revocation.
20. **How do you enforce roles?** Dependencies check the current database role before privileged handlers run. The UI hides unavailable controls.
21. **What happens on socket failure?** Backoff increases to 30 seconds. REST polling continues and a fresh snapshot reconciles state.
22. **Why keep FastAPI separate from the worker?** Adding API processes must not multiply the measurement rate.
23. **How do you test safely?** A separate Compose network hosts an ephemeral test database. The suite checks its name and host before reset.
24. **How would you support many tenants?** Add tenant-scoped keys, policies and authorization checks throughout queries and streams. Partition workers by tenant.
25. **What does the benchmark establish?** It measures a short, local, four-thread run. A capacity claim would require longer runs, larger datasets and resource telemetry.