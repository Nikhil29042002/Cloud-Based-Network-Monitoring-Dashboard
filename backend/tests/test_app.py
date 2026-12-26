import jwt
import pytest
from conftest import login
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from starlette.websockets import WebSocketDisconnect

from app.auth import decode
from app.db import engine, env, fields, query, rows
from app.seed import seed
from app.sim import evaluate, sample

p = "/api/v1/"
device = dict(
    name="TestRouter",
    ip="10.99.99.1",
    mac="02:ff:01:01:01:01",
    type="Router",
    location="Delhi",
    manufacturer="Cisco",
)


def test_seed():
    seed()
    assert rows("select count(*) n from network_metrics")[0]["n"] == 120 * 1441


def test_bad_password(client):
    assert (
        client.post(
            p + "auth/login", json=dict(email=env["ADMIN_EMAIL"], password="wrong")
        ).status_code
        == 401
    )


def test_expiry():
    with pytest.raises(HTTPException):
        decode(jwt.encode({"exp": 1}, env["JWT_SECRET"]))


def test_rotation(admin):
    token = admin.cookies.get("refresh")
    assert admin.post(p + "auth/refresh").status_code == 200
    assert admin.cookies.get("refresh") != token
    admin.cookies.clear()
    assert (
        admin.post(
            p + "auth/refresh", headers={"Cookie": "refresh=" + token}
        ).status_code
        == 401
    )


def test_logout(admin):
    assert admin.post(p + "auth/logout").is_success
    assert admin.get(p + "auth/me").status_code == 401


def test_origin(admin):
    assert (
        admin.post(
            p + "devices", json=device, headers={"Origin": "https://example.org"}
        ).status_code
        == 403
    )


@pytest.mark.parametrize(
    "method,path",
    [
        ("post", "devices"),
        ("delete", "devices/1"),
        ("patch", "alerts/1/resolve"),
        ("get", "reports/devices"),
        ("delete", "alert-rules/1"),
    ],
)
def test_viewer(client, method, path):
    assert login(client, "VIEWER").json()["role"] == "Viewer"
    assert client.request(method, p + path, json=device).status_code == 403


def test_crud(admin):
    path = p + "devices"
    r = admin.post(path, json=device)
    assert r.status_code == 201, r.text
    url = path + "/" + str(r.json()["id"])
    assert admin.get(url).json()["ip"] == device["ip"]
    assert (
        admin.post(
            path, json=dict(device, name="other", mac="02:aa:11:11:11:11")
        ).status_code
        == 409
    )
    assert admin.put(url, json=dict(device, name="edited")).json()["name"] == "edited"
    assert admin.delete(url).is_success
    assert admin.get(url).status_code == 404


@pytest.mark.parametrize(
    "url,key",
    [
        ("auth/me", "role"),
        ("devices/1", "mac"),
        ("devices/1/metrics", "latency"),
        ("metrics/latest", "bandwidth"),
        ("devices/1/history", "availability"),
        ("metrics/history", "ts"),
        ("metrics/summary", "p95"),
        ("dashboard/performance", "memory"),
        ("dashboard/overview", "locations"),
        ("dashboard/device-status", "total"),
        ("dashboard/top-devices", "bandwidth"),
        ("alerts/statistics", "critical"),
        ("alert-rules", "warning"),
    ],
)
def test_response(admin, url, key):
    r = admin.get(p + url)
    assert r.status_code == 200, r.text
    data = r.json()
    assert key in (data[0] if isinstance(data, list) else data)


def test_summary(admin):
    data = admin.get(p + "metrics/summary").json()
    assert data["minimum"] <= data["p95"] <= data["maximum"]
    assert len(data["location"]) == 5


def test_search(admin):
    assert admin.get(p + "devices?q=router").json()["total"] == 25


def test_filter(admin):
    assert admin.get(p + "devices?location=Pune").json()["total"] == 24


def test_page(admin):
    assert admin.get(p + "devices?page=2&limit=3").json()["items"][0]["id"] == 4


@pytest.mark.parametrize(
    "path",
    [
        "devices?page=0",
        "devices?sort=hello",
        "metrics/history?minutes=0",
        "metrics/summary?start=2025-01-01",
        "devices?limit=9999",
    ],
)
def test_validation(admin, path):
    assert admin.get(p + path).status_code == 422


@pytest.mark.parametrize("ip", ["8.8.8.8", "bad", "224.0.0.1"])
def test_ip(admin, ip):
    assert admin.post(p + "devices", json=dict(device, ip=ip)).status_code == 422


def test_rules(admin):
    rule = dict(name="Custom", metric="cpu", warning=70, critical=90)
    path = p + "alert-rules"
    r = admin.post(path, json=rule)
    assert r.status_code == 201
    url = path + "/" + str(r.json()["id"])
    assert not admin.put(url, json=dict(rule, enabled=False)).json()["enabled"]
    assert admin.delete(url).is_success
    assert admin.post(path, json=dict(rule, critical=50)).status_code == 422


def test_alert_cycle(admin):
    with engine.begin() as c:
        d = query(c, "select id,name,state from devices where id=1").one()
        r = query(c, "select * from alert_rules where metric='cpu'").one()

        def send(x):
            active = {
                (a.device_id, a.rule_id): a
                for a in query(c, "select * from alerts where resolved is null")
            }
            evaluate(c, d, [r], active, {"cpu": x})
            return query(
                c,
                "select * from alerts where device_id=1 and metric='cpu' and resolved is null",
            ).one_or_none()

        assert send(85) is None
        a = send(85)
        assert a.severity == "Warning"
        assert send(99).id == a.id
        assert send(99).severity == "Critical"
        assert send(78)
        assert send(60)
        assert not send(60)
        send(99)
        aid = send(99).id
    path = p + "alerts/" + str(aid)
    assert admin.get(path).json()["device_id"] == 1
    assert admin.get(p + "devices/1/alerts").json()
    assert admin.get(p + "alerts?state=Critical").json()
    assert admin.patch(path + "/acknowledge").json()["acknowledged"]
    assert admin.patch(path + "/resolve").json()["resolved"]
    n = admin.get(p + "notifications").json()[0]
    assert admin.patch(p + f"notifications/{n['id']}/read").json()["seen"]


def test_socket_denied(client):
    with pytest.raises(WebSocketDisconnect), client.websocket_connect("/ws/metrics"):
        pass


@pytest.mark.parametrize("channel", ["metrics", "alerts"])
def test_socket(admin, channel):
    with admin.websocket_connect("/ws/" + channel) as ws:
        data = ws.receive_json()
        if channel == "metrics":
            assert len(data["devices"]) == 120
        else:
            assert isinstance(data, list)


@pytest.mark.parametrize("kind", ["devices", "metrics", "alerts"])
def test_export(admin, kind):
    r = admin.get(p + "reports/" + kind + "?minutes=1440")
    assert r.headers["content-type"].startswith("text/csv")
    if kind != "alerts":
        assert "," in r.text


@pytest.mark.parametrize("path", ["/health", "/ready"])
def test_health(client, path):
    assert client.get(path).json()["ok"]


def test_ranges():
    for i in range(1, 121):
        v = sample(i, 5, {})
        assert v == sample(i, 5, {})
        assert all(0 <= v[k] <= 100 for k in fields[1:])


def test_constraint():
    with pytest.raises(IntegrityError), engine.begin() as c:
        query(c, "insert into network_metrics values(1,now(),1,101,0,0,0,true)")
