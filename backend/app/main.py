import asyncio
import csv
import io
import json
import logging
from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    HTTPException,
    Query,
    Request,
    Response,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from . import analytics, auth
from .db import engine, query, rows
from .models import fetch_latest
from .schemas import Device, Rule

app = FastAPI(title="NetPulse", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[auth.origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def protect(request: Request, call_next):
    if (
        request.method not in ("GET", "HEAD", "OPTIONS")
        and request.headers.get("origin", auth.origin) != auth.origin
    ):
        return JSONResponse({"detail": "Untrusted origin"}, 403)
    res = await call_next(request)
    logging.getLogger("uvicorn.error").info(
        json.dumps(
            dict(path=request.url.path, status=res.status_code, method=request.method)
        )
    )
    res.headers["Cache-Control"] = "no-store"
    return res


@app.exception_handler(RequestValidationError)
async def invalid(req, exc):
    return JSONResponse(
        {"detail": str(exc.errors()[0]["loc"][-1]) + " " + exc.errors()[0]["msg"]}, 422
    )


@app.exception_handler(IntegrityError)
async def conflict(req, exc):
    return JSONResponse({"detail": "Duplicate or invalid record"}, 409)


@app.exception_handler(SQLAlchemyError)
async def unavailable(req, exc):
    logging.error("Database error %s", type(exc).__name__)
    return JSONResponse({"detail": "Database unavailable"}, 503)


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/ready")
def ready() -> dict:
    if not rows("select id from simulation"):
        raise HTTPException(503)
    return health()


app.include_router(auth.router)
app.include_router(analytics.router)
api = APIRouter(prefix="/api/v1", dependencies=[Depends(auth.user)])


def one(items):
    if not items:
        raise HTTPException(404, "Record not found")
    return dict(items[0])


def mutate(u, sql, **args):
    with engine.begin() as c:
        result = one(query(c, sql, **args).all())
        auth.audit(
            c,
            u,
            sql.split(" where")[0].split(" returning")[0] + " #" + str(result["id"]),
        )
        result.pop("state", None)
        return result


@api.get("/devices")
def devices(
    q: str = "",
    status: str = "",
    location: str = "",
    sort: Literal[
        "id",
        "name",
        "latency",
        "bandwidth",
        "status",
        "ip",
        "cpu",
        "loss",
        "memory",
        "location",
        "type",
        "last_seen",
    ] = "id",
    desc: bool = False,
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=250),
) -> dict:
    data = rows(
        "select *,count(*) over() matched from current_devices where concat_ws(' ',name,ip,type,location) ilike :q and (:s='' or status=:s) and (:l='' or location=:l) order by "
        + sort
        + (" desc" if desc else "")
        + ",id limit :n offset :o",
        q="%" + q + "%",
        s=status,
        l=location,
        n=limit,
        o=(page - 1) * limit,
    )
    return dict(items=data, total=data[0]["matched"] if data else 0)


@api.get("/devices/{id}")
def device(id: int) -> dict:
    return one(rows("select * from current_devices where id=:id", id=id))


@api.post("/devices", status_code=201)
def create_device(body: Device, u=Depends(auth.admin)) -> dict:
    return mutate(
        u,
        "insert into devices(name,type,location,manufacturer,ip,mac) values(:name,:type,:location,:manufacturer,:ip,:mac) returning *",
        **body.model_dump(mode="json"),
    )


@api.put("/devices/{id}")
def edit_device(id: int, body: Device, u=Depends(auth.admin)) -> dict:
    return mutate(
        u,
        "update devices set name=:name,type=:type,location=:location,manufacturer=:manufacturer,ip=:ip,mac=:mac,updated=now() where id=:id returning *",
        id=id,
        **body.model_dump(mode="json"),
    )


@api.delete("/devices/{id}")
def delete_device(id: int, u=Depends(auth.admin)) -> dict:
    return mutate(u, "delete from devices where id=:id returning id", id=id)


@api.get("/metrics/latest")
def latest() -> list[dict]:
    return rows("select * from current_devices order by id limit 500")


@api.get("/devices/{id}/metrics")
def metrics(id: int) -> list[dict]:
    return fetch_latest(id)


incidents = "select a.*,d.name from alerts a join devices d on a.device_id=d.id "


@api.get("/devices/{id}/alerts")
def device_alerts(id: int) -> list[dict]:
    return rows(incidents + "where device_id=:id order by a.id desc limit 100", id=id)


@api.get("/alerts/statistics")
def stats() -> dict:
    return rows(
        "select count(*) filter(where resolved is null) active,count(*) filter(where resolved is not null) resolved,count(*) filter(where acknowledged is not null and resolved is null) acknowledged,count(*) filter(where severity='Critical' and resolved is null) critical,count(*) filter(where severity='Warning' and resolved is null) warning from alerts"
    )[0]


@api.get("/alerts")
def alerts(
    q: str = "",
    state: Literal[
        "All", "Active", "Resolved", "Acknowledged", "Critical", "Warning"
    ] = "All",
    limit: int = Query(100, ge=1, le=250),
    page: int = Query(1, ge=1),
) -> list[dict]:
    clause = {
        "All": "true",
        "Active": "resolved is null",
        "Resolved": "resolved is not null",
        "Acknowledged": "acknowledged is not null and resolved is null",
    }.get(state, "severity=:state and resolved is null")
    return rows(
        incidents
        + "where concat_ws(' ',d.name,metric) ilike :q and "
        + clause
        + " order by a.id desc limit :n offset :o",
        state=state,
        q="%" + q + "%",
        n=limit,
        o=(page - 1) * limit,
    )


@api.get("/alerts/{id}")
def alert(id: int) -> dict:
    return one(rows(incidents + "where a.id=:id", id=id))


@api.patch("/alerts/{id}/acknowledge")
def acknowledge(id: int, u=Depends(auth.admin)) -> dict:
    return mutate(
        u,
        "update alerts set acknowledged=now(),updated=now() where id=:id and resolved is null returning *",
        id=id,
    )


@api.patch("/alerts/{id}/resolve")
def resolve(id: int, u=Depends(auth.admin)) -> dict:
    return mutate(
        u,
        "update alerts set resolved=now(),updated=now() where id=:id and resolved is null returning *",
        id=id,
    )


@api.get("/alert-rules")
def rules() -> list[dict]:
    return rows("select * from alert_rules order by id")


@api.post("/alert-rules", status_code=201)
def add_rule(body: Rule, u=Depends(auth.admin)) -> dict:
    return mutate(
        u,
        "insert into alert_rules(name,metric,warning,critical,enabled) values(:name,:metric,:warning,:critical,:enabled) returning *",
        **body.model_dump(),
    )


def change_rule(id, u, body=None):
    with engine.begin() as c:
        query(c, "select id from devices order by id for update")
        if body:
            result = query(
                c,
                "update alert_rules set name=:name,metric=:metric,warning=:warning,critical=:critical,enabled=:enabled where id=:id returning *",
                id=id,
                **body.model_dump(),
            ).all()
        else:
            result = query(c, "select id from alert_rules where id=:id", id=id).all()
        query(
            c,
            "update alerts set resolved=now(),updated=now() where rule_id=:id and resolved is null",
            id=id,
        )
        query(c, "update devices set state=state-cast(:key as text)", key=str(id))
        if not body:
            query(c, "delete from alert_rules where id=:id", id=id)
        auth.audit(c, u, ("edit" if body else "delete") + f" rule {id}")
        return one(result)


@api.put("/alert-rules/{id}")
def edit_rule(id: int, body: Rule, u=Depends(auth.admin)) -> dict:
    return change_rule(id, u, body)


@api.delete("/alert-rules/{id}")
def delete_rule(id: int, u=Depends(auth.admin)) -> dict:
    return change_rule(id, u)


@api.get("/notifications")
def notifications(u=Depends(auth.user)) -> list[dict]:
    return rows(
        "select * from notifications where user_id=:id order by id desc limit 50", **u
    )


@api.patch("/notifications/{id}/read")
def read(id: int, u=Depends(auth.user)) -> dict:
    return mutate(
        u,
        "update notifications set seen=true where id=:id and user_id=:uid returning *",
        id=id,
        uid=u["id"],
    )


@api.get("/reports/{kind}")
def report(
    kind: Literal["alerts", "devices", "metrics"],
    w=Depends(analytics.window),
    u=Depends(auth.admin),
):
    data = (
        analytics.chart(w)
        if kind == "metrics"
        else rows(
            "select * from current_devices"
            if kind == "devices"
            else incidents
            + "where a.created between :start and :end order by a.id desc limit 50000",
            **w,
        )
    )
    out = io.StringIO()
    writer = csv.writer(out)
    if data:
        writer.writerow(data[0])
    for item in data:
        writer.writerow(
            [
                "'" + v
                if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                else v
                for v in item.values()
            ]
        )
    return Response(
        out.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={kind}.csv"},
    )


app.include_router(api)


def snapshot(token, channel):
    auth.identify(token)
    if channel == "metrics":
        return rows(
            "select step,updated,(select json_agg(t) from (select id,status,latency,bandwidth,loss,cpu,memory from current_devices)t) devices from simulation"
        )[0]
    return rows(
        "select id,device_id,severity,acknowledged,resolved,updated from alerts order by updated desc limit 50"
    )


@app.websocket("/ws/{channel}")
async def stream(ws: WebSocket, channel: Literal["metrics", "alerts"]):
    if ws.headers.get("origin", auth.origin) != auth.origin:
        return await ws.close(code=1008)
    token = ws.cookies.get("access")
    last = ""
    try:
        while True:
            data = await asyncio.to_thread(snapshot, token, channel)
            if not last:
                await ws.accept()
            msg = json.dumps(data, default=str)
            await ws.send_text(msg if msg != last else '{"heartbeat":true}')
            last = msg
            await asyncio.sleep(3)
    except HTTPException:
        await ws.close(code=4401)
    except (WebSocketDisconnect, OSError):
        pass
