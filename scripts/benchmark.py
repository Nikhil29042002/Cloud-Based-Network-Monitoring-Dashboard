import httpx, time, platform, statistics, subprocess, json, math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from dotenv import dotenv_values


def sql(query):
    return subprocess.check_output(
        [
            "docker",
            "compose",
            "exec",
            "-T",
            "db",
            "psql",
            "-At",
            "-U",
            cfg["POSTGRES_USER"],
            "-d",
            cfg["POSTGRES_DB"],
            "-c",
            query,
        ],
        text=True,
    ).strip()


def p95(vals):
    return sorted(vals)[math.ceil(0.95 * len(vals)) - 1]


cfg = dotenv_values(".env")
assert sql("select count(*) from devices") == "120"
report = [
    "# Local benchmark",
    f"{platform.system()} {platform.machine()}, Python {platform.python_version()}, Docker Desktop, PostgreSQL 16. 120 devices. 4 threads, 20 requests per path, persistent HTTP connections, loopback API. P95 uses nearest rank. Login excluded.",
    "| Path | Mean ms | P95 ms | Requests/s | Errors |",
    "|---|---:|---:|---:|---:|",
]
with (
    httpx.Client(
        base_url="http://127.0.0.1:8000/api/v1/", trust_env=False, timeout=30
    ) as client,
    ThreadPoolExecutor(4) as pool,
):
    client.post(
        "auth/login",
        json={"email": cfg["VIEWER_EMAIL"], "password": cfg["VIEWER_PASSWORD"]},
    ).raise_for_status()

    def fetch(path):
        start = time.perf_counter()
        response = client.get(path)
        return (time.perf_counter() - start) * 1000, not response.is_success

    for path in [
        "dashboard/overview",
        "devices",
        "alerts",
        "metrics/history?minutes=60",
    ]:
        t = time.perf_counter()
        results = list(pool.map(fetch, [path] * 20))
        elapsed = time.perf_counter() - t
        times, errors = zip(*results)
        report.append(
            f"| {path} | {statistics.mean(times):.2f} | {p95(times):.2f} | {20 / elapsed:.2f} | {statistics.mean(errors):.1%} |"
        )
    client.post("auth/logout")
plan = json.loads(
    sql(
        "explain (analyze,format json) select avg(latency) from network_metrics where device_id=1 and ts>now()-interval '1 hour'"
    )
)[0]
dur = float(sql("select duration from simulation"))
report.append(
    f"\nDevice 1 hourly latency average took {plan['Execution Time']} ms in PostgreSQL (EXPLAIN ANALYZE, single query). Last simulator batch wrote 120 rows in {dur * 1000:.2f} ms ({120 / dur:.1f} rows/s during batch, before commit, excluding sleep). Configured interval {cfg['INTERVAL']} s. This short warm local run includes virtualization overhead and does not estimate sustained capacity."
)
Path("docs/benchmark-results.md").write_text(
    "\n\n".join(report[:2]) + "\n\n" + "\n".join(report[2:])
)
print("\n".join(report))
