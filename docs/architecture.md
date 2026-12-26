# Architecture and networking

Nginx serves the Vite build on port 8080 inside Compose and proxies same-origin HTTP and WebSocket upgrades to api:8000. Compose DNS resolves db to the PostgreSQL service. Only the web and API loopback ports are published. Uvicorn runs FastAPI. Middleware checks write origins and logs path, status and method. Pydantic checks input, dependencies check signed cookies and current sessions, then synchronous handlers use pooled database connections in FastAPI's thread pool. Mutations and audit entries commit together.

## Simulation

The init job migrates and atomically claims a singleton row before creating the inventory and 24 hours of minute samples using generate_series. The live process takes a session advisory lock. Each tick uses a repeatable per-device pseudo-random stream, a bounded walk, device offsets and incident windows. Groups share periodic latency and loss events. An outage records 100% loss, zero latency and zero utilization until recovery. Uptime advances by the configured interval per successful tick. These are synthetic measurements. No network packets are sent to inventory addresses.

Latency measures delay in ms. Bandwidth utilization represents the fraction of available link capacity in use. Packet loss represents undelivered packets. CPU and memory pressure can coincide with congestion but are separate utilization measurements. Private addresses model internal routing, MACs model link-layer identifiers. The simulator does not implement routing protocols.

## Alerts

Default warning/critical pairs are 100/200 ms latency, 80/95% bandwidth and CPU, 2/5% loss and 85/95% memory. Offline is binary and uses 0/0.5. Device status changes immediately. Two consecutive readings strictly above warning open an incident, and two above critical escalate it. Severity stays elevated until resolution. Two samples at or below 95% of warning clear the episode. Manual resolution suppresses reopening until a new breach sequence. The database also enforces deduplication. Rule changes reset counters and close the rule's active incidents. Notifications track creation, escalation and automatic recovery. Acknowledgements and manual resolution are recorded in the audit log.

## Live delivery

The worker commits COPY batches and state changes in one transaction. Authenticated WebSocket handlers read committed snapshots every three seconds using asyncio thread offload. A change sends a snapshot, otherwise clients receive a heartbeat. The metrics channel includes status and readings, and alerts includes the latest 50 changes. The UI refreshes related active queries, backs off up to 30 seconds after disconnect, and polls REST every 30 seconds. Historical queries return roughly 100 buckets. This model can skip intermediate transitions between snapshots. REST history is authoritative. For many clients replace per-connection reads with a shared listener and fan-out.

## Aggregation

Charts use PostgreSQL date_bin anchored to the requested start, with a minimum five-second width. Empty buckets are omitted. Network availability is 100 times the fraction of recorded samples marked available, with each sample weighted equally. Overview uses the latest reading per device. Missing samples are excluded. Historical minute data has less weight per hour than five-second data. Latency statistics include offline zeros. P95 uses percentile_cont(0.95) with linear interpolation at zero-based rank 0.95 × (n − 1). Highest-loss devices are ranked by average packet loss.