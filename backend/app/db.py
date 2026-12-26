import os

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

load_dotenv()
env = os.environ
engine = create_engine(
    env.get("DATABASE_URL")
    or URL.create(
        "postgresql+psycopg",
        env["POSTGRES_USER"],
        env["POSTGRES_PASSWORD"],
        env.get("DB_HOST", "localhost"),
        int(env.get("DB_PORT", 5432)),
        env["POSTGRES_DB"],
    ),
    pool_pre_ping=True,
)


def query(c, sql, **args):
    return c.execute(text(sql), args).mappings()


def rows(sql, **args):
    with engine.begin() as c:
        return [dict(r) for r in query(c, sql, **args)]


fields = ["latency", "bandwidth", "loss", "cpu", "memory"]


def scalar(c, sql, **args):
    return c.execute(text(sql), args).scalar_one()
