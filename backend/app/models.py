"""SQLAlchemy Core mappings reflected from the active Alembic schema."""

from functools import lru_cache

from sqlalchemy import MetaData, Table, select

from .db import engine


@lru_cache
def models() -> MetaData:
    metadata = MetaData()
    metadata.reflect(
        engine,
        only=[
            "users",
            "devices",
            "alerts",
            "network_metrics",
            "notifications",
            "audit_logs",
            "alert_rules",
            "simulation",
        ],
    )
    return metadata


def fetch_latest(device_id: int) -> list[dict]:
    metrics: Table = models().tables["network_metrics"]
    statement = (
        select(metrics)
        .where(metrics.c.device_id == device_id)
        .order_by(metrics.c.ts.desc())
        .limit(120)
    )
    with engine.connect() as c:
        return [dict(row) for row in c.execute(statement).mappings()]
