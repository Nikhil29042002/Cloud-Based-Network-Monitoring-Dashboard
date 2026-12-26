import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Activity,
  Network,
  Gauge,
  ArrowDownUp,
  TriangleAlert,
  Radio,
} from "lucide-react";
import {
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { Row, useData } from "./api";
import { Alerts, Table, Export } from "./tables";
export function fmt(v: number) {
  return v == null ? "—" : Number(v).toFixed(2);
}
export function time(v: string) {
  return v
    ? new Date(v).toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      })
    : "—";
}
const metrics = [
  "latency",
  "bandwidth",
  "loss",
  "cpu",
  "memory",
  "availability",
];
const labels = [
  "Latency",
  "Bandwidth utilization",
  "Packet loss",
  "CPU usage",
  "Memory usage",
  "Availability",
];
const colors = [
  "#397aff",
  "#13b9a3",
  "#fa9261",
  "#8c78ff",
  "#2aa7ed",
  "#1cbb79",
];
export function Range({
  value,
  set,
}: {
  value: string;
  set: (v: string) => void;
}) {
  return (
    <select
      aria-label="Time range"
      value={value}
      onChange={(e) => set(e.target.value)}
    >
      {["15 minutes", "hour", "6 hours", "24 hours", "7 days"].map((t, i) => (
        <option key={t} value={[15, 60, 360, 1440, 10080][i]}>
          Last {t}
        </option>
      ))}
    </select>
  );
}
export function Trend({ data, i }: { data: Row[]; i: number }) {
  const key = metrics[i],
    color = colors[i],
    unit = i ? "%" : " ms";
  return (
    <section>
      <div className="row">
        <h3>
          <i style={{ background: color }} />
          {labels[i]}
        </h3>
        <strong>
          {fmt(data.at(-1)?.[key])}
          {unit}
        </strong>
      </div>
      {!data.length ? (
        <p>No samples in this period</p>
      ) : (
        <ResponsiveContainer width="100%" height={182}>
          <AreaChart
            data={data}
            margin={{ top: 18, right: 15, left: -17, bottom: 0 }}
          >
            <defs>
              <linearGradient id={key} x1="0" x2="0" y1="0" y2="1">
                <stop offset="0%" stopColor={color} stopOpacity=".32" />
                <stop offset="100%" stopColor={color} stopOpacity=".02" />
              </linearGradient>
            </defs>
            <CartesianGrid
              vertical={false}
              stroke="var(--line)"
              strokeDasharray="4 4"
            />
            <XAxis
              tickMargin={10}
              tickLine={false}
              axisLine={false}
              dataKey={(r: Row) => new Date(r.ts).getTime()}
              type="number"
              scale="time"
              domain={["dataMin", "dataMax"]}
              minTickGap={32}
              tickFormatter={(v) =>
                new Date(v).toLocaleTimeString([], {
                  hour: "2-digit",
                  minute: "2-digit",
                })
              }
            />
            <YAxis
              tickLine={false}
              axisLine={false}
              tickCount={5}
              domain={["auto", "auto"]}
              tickFormatter={(v) => String(+v.toFixed(2))}
            />
            <Tooltip
              contentStyle={{
                background: "var(--card)",
                borderColor: "var(--line)",
                borderRadius: 10,
              }}
              labelFormatter={(v) => new Date(v).toLocaleString()}
              formatter={(v) => fmt(Number(v)) + unit}
            />
            <Area
              isAnimationActive={false}
              type="monotone"
              dataKey={key}
              stroke={color}
              strokeWidth={2.2}
              fill={"url(#" + key + ")"}
            />
          </AreaChart>
        </ResponsiveContainer>
      )}
    </section>
  );
}
export function Health({ data }: { data: Row }) {
  const list = ["Online", "Warning", "Critical", "Offline"].map((s, i) => ({
    name: s,
    value: Number(data.statuses.find((x: Row) => x.status === s)?.total || 0),
    color: ["#20c58b", "#f6b449", "#f35d73", "#77879f"][i],
  }));
  return (
    <section>
      <h3>Device status</h3>
      <div className="row donut">
        <div className="relative">
          <PieChart width={158} height={182}>
            <Pie
              isAnimationActive={false}
              data={list}
              dataKey="value"
              stroke="var(--card)"
              startAngle={90}
              endAngle={-270}
              innerRadius={58}
              outerRadius={73}
              paddingAngle={1}
            >
              {list.map((x) => (
                <Cell key={x.name} fill={x.color} />
              ))}
            </Pie>
          </PieChart>
          <div className="center">
            <b>{data.total}</b>Devices
          </div>
        </div>
        <div className="grow">
          {list.map((x) => (
            <div className="row stat" key={x.name}>
              <span>
                <i style={{ background: x.color }} />
                {x.name}
              </span>
              <strong>{x.value}</strong>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
export function Overview() {
  const [range, set] = useState("60");
  const { data: d, isError } = useData("/dashboard/overview");
  if (isError)
    return (
      <section role="alert">Network data unavailable. Reconnecting?</section>
    );
  const { data = [] } = useData<Row[]>("/metrics/history?minutes=" + range);
  const { data: alerts = [] } = useData<Row[]>("/alerts?limit=5");
  if (!d) return <div className="loading" />;
  return (
    <>
      <div className="row wrap">
        <div>
          <h1>Network overview</h1>
          <p>
            Updated {time(d.ts)} · {d.locations.length} locations
          </p>
        </div>
        <Range value={range} set={set} />
      </div>
      <div className="kpis">
        {[Network, Radio, Activity, ArrowDownUp, Gauge, TriangleAlert].map(
          (Icon, i) => (
            <section key={i}>
              <div>
                <Icon size={17} color={colors[[0, 5, 3, 1, 2, 2][i]]} />
                {
                  [
                    "Total devices",
                    "Availability",
                    "Avg. latency",
                    "Avg. bandwidth",
                    "Packet loss",
                    "Active alerts",
                  ][i]
                }
              </div>
              <b>
                {
                  [
                    d.total,
                    fmt(d.availability) + "%",
                    fmt(d.latency) + " ms",
                    fmt(d.bandwidth) + "%",
                    fmt(d.loss) + "%",
                    d.active,
                  ][i]
                }
              </b>
            </section>
          ),
        )}
      </div>
      <div className="split">
        <Trend data={data} i={0} />
        <Health data={d} />
      </div>
      <div className="pair">
        {[1, 2, 3, 4].map((i) => (
          <Trend key={i} data={data} i={i} />
        ))}
        <section>
          <h3>Devices by location</h3>
          {d.locations.map((x: Row) => (
            <div key={x.location} className="row stat">
              {x.location}
              <meter max={d.total} value={x.total} />
              {x.total}
            </div>
          ))}
        </section>
        <section>
          <h3>Highest bandwidth</h3>
          {d.top.map((x: Row) => (
            <div key={x.id} className="row stat">
              <Link to={"/devices/" + x.id}>{x.name}</Link>
              <meter max={100} value={x.bandwidth} />
              {fmt(x.bandwidth)}%
            </div>
          ))}
        </section>
      </div>
      <section>
        <div className="row">
          <h3>Recent alerts</h3>
          <Link to="/alerts">View all →</Link>
        </div>
        <Alerts data={alerts} />
      </section>
    </>
  );
}
export function Analysis({ admin }: { admin: boolean }) {
  const { id } = useParams(),
    [range, set] = useState("60"),
    [start, s] = useState(""),
    [end, e] = useState("");
  const path = "/devices/" + id;
  const query =
    start && end
      ? "start=" +
        encodeURIComponent(new Date(start).toISOString()) +
        "&end=" +
        encodeURIComponent(new Date(end).toISOString())
      : "minutes=" + range;
  const info = useData(id ? path : "/metrics/summary?" + query);
  const history = useData<Row[]>(
    (id ? path : "/metrics") + "/history?" + query,
  );
  const d = info.data;
  return (
    <>
      <div className="row wrap">
        <h1>{id ? d?.name : "Network analytics"}</h1>
        <Range
          value={range}
          set={(x) => {
            set(x);
            s("");
            e("");
          }}
        />
      </div>
      {!id && (
        <div className="tools">
          <label>
            From{" "}
            <input
              type="datetime-local"
              value={start}
              onChange={(x) => s(x.target.value)}
            />
          </label>
          <label>
            To{" "}
            <input
              type="datetime-local"
              value={end}
              onChange={(x) => e(x.target.value)}
            />
          </label>
          {admin && <Export path={"metrics?" + query} />}
        </div>
      )}
      {info.isError || history.isError ? (
        <section role="alert">
          Unable to load. Check the dates and select up to seven days.
        </section>
      ) : !d ? (
        <div className="loading" />
      ) : (
        <>
          <section>
            {id ? (
              <>
                <p>
                  {d.type} · {d.manufacturer} · {d.location} · {d.ip} · {d.mac}
                </p>
                <h3>
                  {d.status} · Uptime {Math.floor(d.uptime / 60)} minutes
                </h3>
                <Table data={[d]} keys={metrics.slice(0, 5)} />
              </>
            ) : (
              <>
                <h3>Latency in milliseconds</h3>
                <Table
                  data={[d]}
                  keys={["latency", "minimum", "maximum", "p95"]}
                />
              </>
            )}
          </section>
          <div className="pair">
            {metrics.map((k, i) => (
              <Trend key={k} data={history.data || []} i={i} />
            ))}
          </div>
          {id ? (
            <DeviceAlerts path={path} />
          ) : (
            ["location", "type", "name"].map((k, i) => (
              <section key={k}>
                <h3>
                  {["Locations", "Device types", "Highest packet loss"][i]}
                </h3>
                <Table data={d[k]} keys={[k, ...metrics]} />
              </section>
            ))
          )}
        </>
      )}
    </>
  );
}
function DeviceAlerts({ path }: { path: string }) {
  const { data = [] } = useData<Row[]>(path + "/alerts");
  return (
    <section>
      <h3>Device alerts</h3>
      <Alerts data={data} />
    </section>
  );
}
