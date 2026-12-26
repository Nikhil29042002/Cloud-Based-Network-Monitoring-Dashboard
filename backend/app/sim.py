import json
import random
import signal
import time
from threading import Event

from .db import engine, env, fields, query, scalar

interval = max(1, int(env.get("INTERVAL", 5)))
stop = Event()


def sample(i: int, step: int, state: dict):
    rng = random.Random(int(env.get("SEED", 42)) + i * 1000003 + step)
    wave = state["wave"] = min(
        1, max(-1, state.get("wave", 0) * 0.93 + rng.uniform(-0.25, 0.25))
    )
    values = {
        k: round(base + (i * 13) % 20 + wave * scale, 2)
        for k, base, scale in zip(fields, [19, 41, 0.3, 26, 46], [14, 18, 0.2, 19, 10])
    }
    values["loss"] = round(0.23 + wave * 0.19 + rng.random() * 0.1, 2)
    if step % 240 in range(100, 106) and i % 25 == 1:
        values.update(latency=158, loss=3)
    if (step + 17 * i + int(env.get("SEED", 42))) % 433 < 15:
        key = (fields + ["offline"])[(i + step // 433) % 6]
        values[key] = (
            [140, 89, 3, 88, 90, 1][(fields + ["offline"]).index(key)]
            if step % 12 < 7
            else dict(latency=248, bandwidth=98, loss=7, cpu=99, memory=98, offline=1)[
                key
            ]
        )
    if values.get("offline"):
        values.update(latency=0, loss=100, bandwidth=0, cpu=0, memory=0)
    return values


def evaluate(c, d, rules, active, v):
    status = "Offline" if v.get("offline") else "Online"
    for r in rules:
        key = r.metric
        x = v.get(key, 0)
        a = active.get((d.id, r.id))
        counts = d.state.setdefault(str(r.id), [0, 0, 0])
        for j, cond in enumerate(
            [x > r.warning, x > r.critical, x <= r.warning * 0.95]
        ):
            counts[j] = counts[j] + 1 if cond else 0
        critical = counts[1] >= 2 or bool(a and a.severity == "Critical")
        severity = "Critical" if critical else "Warning"
        threshold = r.critical if critical else r.warning
        args = dict(i=d.id, r=r.id, m=key, s=severity, x=x, t=threshold)
        message = None
        if a:
            if counts[2] >= 2:
                query(
                    c,
                    "update alerts set resolved=now(),updated=now(),value=:x where id=:id",
                    id=a.id,
                    x=x,
                )
                message = "Recovered"
            else:
                query(
                    c,
                    "update alerts set value=:x,severity=:s,threshold=:t,updated=now() where id=:id",
                    id=a.id,
                    **args,
                )
                if severity != a.severity:
                    message = severity
            aid = a.id
        elif counts[0] == 2:
            aid = scalar(
                c,
                "insert into alerts(device_id,rule_id,metric,severity,value,threshold) values(:i,:r,:m,:s,:x,:t) returning id",
                **args,
            )
            message = severity
        if message:
            query(
                c,
                "insert into notifications(user_id,alert_id,message) select id,:a,:msg from users",
                a=aid,
                msg=f"{d.name} · {key} · {message}",
            )
        if status != "Offline" and counts[0] and status != "Critical":
            status = "Critical" if x > r.critical else "Warning"
    return status


def tick(c):
    start = time.monotonic()
    step = scalar(c, "update simulation set step=step+1,updated=now() returning step")
    devices = query(c, "select id,name,state from devices order by id for update").all()
    rules = query(c, "select * from alert_rules where enabled for share").all()
    active = {
        (a.device_id, a.rule_id): a
        for a in query(c, "select * from alerts where resolved is null for update")
    }
    stamp = scalar(c, "select now()")
    with c.connection.driver_connection.cursor().copy(
        "COPY network_metrics FROM STDIN"
    ) as copy:
        batch = []
        for d in devices:
            v = sample(d.id, step, d.state)
            batch.append((d, v))
            copy.write_row((d.id, stamp, *[v[k] for k in fields], not v.get("offline")))
    updates = []
    for d, v in batch:
        status = evaluate(c, d, rules, active, v)
        updates.append(dict(id=d.id, state=d.state, status=status))
    query(
        c,
        """update devices d set state=j.state,status=j.status,updated=now(),last_seen=case when j.status='Offline' then last_seen else now() end,uptime=case when j.status='Offline' then 0 else uptime+:n end from jsonb_to_recordset(cast(:u as jsonb)) as j(id int,state jsonb,status text) where d.id=j.id""",
        n=interval,
        u=json.dumps(updates),
    )
    query(
        c,
        "delete from network_metrics where ctid in (select ctid from network_metrics where ts<now()-:days * interval '1 day' limit 5000)",
        days=max(1, int(env.get("RETENTION", 7))),
    )
    query(c, "update simulation set duration=:t", t=time.monotonic() - start)


def run():
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    with engine.connect() as c:
        with c.begin():
            if not scalar(c, "select pg_try_advisory_lock(72482)"):
                return
        while not stop.is_set():
            with c.begin():
                tick(c)
            stop.wait(interval)


if __name__ == "__main__":
    run()
