from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query

from .auth import user
from .db import fields, rows

router = APIRouter(prefix="/api/v1", dependencies=[Depends(user)])


def window(
    minutes: int = Query(60, ge=1, le=10080),
    start: datetime | None = None,
    end: datetime | None = None,
):
    end = end or datetime.now(timezone.utc)
    start = start or end - timedelta(minutes=minutes)
    if (
        not start.tzinfo
        or not end.tzinfo
        or not timedelta(0) < end - start <= timedelta(days=7)
    ):
        raise HTTPException(422, "Select up to seven days with timezone")
    return dict(
        start=start, end=end, bucket=max(5, int((end - start).total_seconds() / 100))
    )


averages = (
    ", ".join(f"avg({f}) {f}" for f in fields)
    + ",100.0*avg(available::int) availability"
)
period = " from network_metrics m join devices d on device_id=d.id where ts between :start and :end"


def chart(w, id=None):
    return rows(
        "select date_bin(make_interval(secs=>:bucket),ts,:start) ts,"
        + averages
        + " from network_metrics where ts between :start and :end"
        + (" and device_id=:id" if id is not None else "")
        + " group by 1 order by 1",
        id=id,
        **w,
    )


@router.get("/devices/{id}/history")
def device_chart(id: int, w=Depends(window)) -> list[dict]:
    return chart(w, id)


@router.get("/metrics/history")
@router.get("/dashboard/performance")
def history(w=Depends(window)) -> list[dict]:
    return chart(w)


@router.get("/metrics/summary")
def summary(w=Depends(window)) -> dict:
    result = rows(
        "select "
        + averages
        + ",min(latency) minimum,max(latency) maximum,percentile_cont(.95) within group(order by latency) p95"
        + period,
        **w,
    )[0]
    for k in ["location", "type", "name"]:
        result[k] = rows(
            "select "
            + k
            + ", "
            + averages
            + period
            + " group by 1 order by avg(loss) desc limit 100",
            **w,
        )[: 5 if k == "name" else 100]
    return result


@router.get("/dashboard/device-status")
def statuses() -> list[dict]:
    return rows("select status,count(*) total from devices group by status")


@router.get("/dashboard/top-devices")
def top() -> list[dict]:
    return rows(
        "select name,bandwidth,id from current_devices order by bandwidth desc nulls last limit 5"
    )


@router.get("/dashboard/overview")
def overview() -> dict:
    result = rows(
        "select count(*) total,max(ts) ts,"
        + averages
        + ",(select count(*) from alerts where resolved is null) active from current_devices"
    )[0]
    result.update(
        statuses=statuses(),
        top=top(),
        locations=rows(
            "select location,count(*) total from devices group by location order by location"
        ),
        simulation=True,
    )
    return result
