from app.db import engine, fields, query
from app.main import snapshot
from app.sim import sample


def test_outage_recovers():
    readings = [sample(5, i, {}) for i in range(433)]
    assert any(v.get("offline") and v["loss"] == 100 for v in readings)
    assert any(v["bandwidth"] > 0 for v in readings)


def test_correlated():
    for device in [1, 26, 51]:
        v = sample(device, 101, {})
        assert v["latency"] > 100 and v["loss"] >= 2


def test_all_metrics():
    assert set(fields) <= set(sample(1, 1, {}))


def test_snapshot(admin):
    result = snapshot(admin.cookies.get("access"), "metrics")
    assert result["step"] > 0 and len(result["devices"]) == 120


def test_lock():
    with engine.begin() as a, engine.begin() as b:
        assert query(a, "select pg_try_advisory_xact_lock(72482) ok").one().ok
        assert not query(b, "select pg_try_advisory_xact_lock(72482) ok").one().ok
