# Local benchmark

Windows AMD64, Python 3.12.10, Docker Desktop, PostgreSQL 16. 120 devices. 4 threads, 20 requests per path, persistent HTTP connections, loopback API. P95 uses nearest rank. Login excluded.

| Path | Mean ms | P95 ms | Requests/s | Errors |
|---|---:|---:|---:|---:|
| dashboard/overview | 28.34 | 42.73 | 136.03 | 0.0% |
| devices | 18.46 | 23.20 | 202.81 | 0.0% |
| alerts | 24.90 | 31.55 | 156.59 | 0.0% |
| metrics/history?minutes=60 | 25.51 | 33.71 | 153.13 | 0.0% |

Device 1 hourly latency average took 0.302 ms in PostgreSQL (EXPLAIN ANALYZE, single query). Last simulator batch wrote 120 rows in 30.01 ms (3998.4 rows/s during batch, before commit, excluding sleep). Configured interval 5 s. This short warm local run includes virtualization overhead and does not estimate sustained capacity.