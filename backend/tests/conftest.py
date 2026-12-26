import os
import secrets

import pytest
from sqlalchemy.engine import make_url

url = make_url(os.environ["DATABASE_URL"])
if url.database != "pulse_test" or url.host not in ("localhost", "127.0.0.1", "pgtest"):
    raise RuntimeError("Dedicated local pulse_test required")
for key in ["JWT_SECRET", "ADMIN_PASSWORD", "VIEWER_PASSWORD"]:
    os.environ[key] = secrets.token_urlsafe(36)
os.environ.update(
    ADMIN_EMAIL="admin@netpulse.example", VIEWER_EMAIL="viewer@netpulse.example"
)


@pytest.fixture(scope="session", autouse=True)
def setup():
    from app.db import engine, query
    from app.seed import seed
    from app.sim import tick

    with engine.begin() as c:
        query(
            c, "truncate users,devices,alert_rules,simulation restart identity cascade"
        )
    seed()
    with engine.begin() as c:
        tick(c)


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test:
        yield test


@pytest.fixture
def admin(client):
    assert login(client).status_code == 200
    return client


def login(client, role="ADMIN"):
    return client.post(
        "/api/v1/auth/login",
        json=dict(
            email=os.environ[role + "_EMAIL"], password=os.environ[role + "_PASSWORD"]
        ),
    )
