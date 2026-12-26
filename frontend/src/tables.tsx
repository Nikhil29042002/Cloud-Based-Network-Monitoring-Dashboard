import { useState, ReactNode } from "react";
import { Link } from "react-router-dom";
import { Download, Plus } from "lucide-react";
import { api, refresh, Row, useData } from "./api";
export function notify(message: string) {
  window.dispatchEvent(new CustomEvent("toast", { detail: message }));
}
export async function change(path: string, method = "patch", data?: Row) {
  try {
    await api.request({ url: path, method, data });
    refresh();
    notify("Changes saved");
    return true;
  } catch (e: any) {
    notify(e.response?.data?.detail || "Could not save changes");
    return false;
  }
}
export function Export({ path }: { path: string }) {
  return (
    <button
      onClick={async () => {
        try {
          const r = await api.get("/reports/" + path, { responseType: "blob" });
          const a = document.createElement("a");
          a.href = URL.createObjectURL(r.data);
          a.download = path.split("?")[0] + ".csv";
          a.click();
          setTimeout(() => URL.revokeObjectURL(a.href), 5000);
        } catch {
          notify("Export failed");
        }
      }}
    >
      <Download size={16} />
      Export CSV
    </button>
  );
}
function cell(x: any, key: string) {
  if (x == null) return "—";
  if (["created", "last_seen", "resolved", "acknowledged"].includes(key))
    return new Date(x).toLocaleString();
  if (["severity", "status"].includes(key))
    return <span className={"pill " + x}>{x}</span>;
  if (typeof x === "boolean") return x ? "Yes" : "No";
  return typeof x === "number" ? +x.toFixed(2) : x;
}
export function Table({
  data,
  keys,
  actions,
  sort,
}: {
  data: Row[];
  keys: string[];
  actions?: (r: Row) => ReactNode;
  sort?: (k: string) => void;
}) {
  if (!data.length) return <p className="py-6">No matching records</p>;
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {keys.map((k) => (
              <th key={k}>
                {sort ? (
                  <button onClick={() => sort(k)}>
                    {k.replace("_", " ")} ↕
                  </button>
                ) : (
                  k.replace("_", " ")
                )}
              </th>
            ))}
            {actions && <th>Actions</th>}
          </tr>
        </thead>
        <tbody>
          {data.map((r, i) => (
            <tr key={r.id ?? i}>
              {keys.map((k) => (
                <td key={k}>
                  {k === "name" && r.ip ? (
                    <Link to={"/devices/" + r.id}>{r.name}</Link>
                  ) : (
                    cell(r[k], k)
                  )}
                </td>
              ))}
              {actions && (
                <td>
                  <div className="flex gap-2">{actions(r)}</div>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Alerts({
  data,
  admin = false,
}: {
  data: Row[];
  admin?: boolean;
}) {
  const [id, set] = useState<number>();
  const item = data.find((x) => x.id === id);
  return (
    <>
      <Table
        data={data}
        keys={[
          "severity",
          "name",
          "metric",
          "threshold",
          "value",
          "created",
          "acknowledged",
          "resolved",
        ]}
        actions={(r) => (
          <>
            <button onClick={() => set(r.id)}>Details</button>
            {admin && !r.resolved && (
              <>
                {!r.acknowledged && (
                  <button
                    onClick={() => change("/alerts/" + r.id + "/acknowledge")}
                  >
                    Acknowledge
                  </button>
                )}
                <button
                  onClick={() =>
                    confirm("Resolve this alert?") &&
                    change("/alerts/" + r.id + "/resolve")
                  }
                >
                  Resolve
                </button>
              </>
            )}
          </>
        )}
      />
      {item && (
        <div className="modal">
          <section role="dialog">
            <h2>Incident #{id}</h2>
            {Object.keys(item).map((k) => (
              <div className="row stat" key={k}>
                {k} <strong>{cell(item[k], k)}</strong>
              </div>
            ))}
            <button onClick={() => set(undefined)}>Close</button>
          </section>
        </div>
      )}
    </>
  );
}
export function Editor({
  rule,
  row,
  close,
}: {
  rule: boolean;
  row: Row;
  close: () => void;
}) {
  const fields = rule
    ? ["name", "metric", "warning", "critical"]
    : ["name", "ip", "mac", "type", "manufacturer", "location"];
  return (
    <div className="modal">
      <form
        role="dialog"
        onSubmit={async (e) => {
          e.preventDefault();
          const body = Object.fromEntries(new FormData(e.currentTarget));
          if (
            await change(
              (rule ? "/alert-rules" : "/devices") +
                (row.id ? "/" + row.id : ""),
              row.id ? "put" : "post",
              rule ? { ...body, enabled: !!body.enabled } : body,
            )
          )
            close();
        }}
      >
        <h2>
          {row.id ? "Edit" : "Add"} {rule ? "rule" : "device"}
        </h2>
        {fields.map((k) => (
          <label key={k}>
            {k}
            {k === "metric" ? (
              <select name={k} defaultValue={row[k]}>
                {[
                  "latency",
                  "bandwidth",
                  "loss",
                  "cpu",
                  "memory",
                  "offline",
                ].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            ) : (
              <input
                name={k}
                defaultValue={row[k]}
                required
                type={["warning", "critical"].includes(k) ? "number" : "text"}
                step="any"
                placeholder={
                  k === "mac"
                    ? "02:00:00:00:01:01"
                    : k === "ip"
                      ? "10.0.1.1"
                      : ""
                }
              />
            )}
          </label>
        ))}
        {rule && (
          <>
            <label>
              <input
                type="checkbox"
                name="enabled"
                defaultChecked={row.enabled ?? true}
              />{" "}
              Enabled
            </label>
            <p>
              For offline detection use 0 warning and 0.5 critical. Saving
              resets active incidents for this rule.
            </p>
          </>
        )}
        <div className="row">
          <button type="button" onClick={close}>
            Cancel
          </button>
          <button className="primary">Save</button>
        </div>
      </form>
    </div>
  );
}
export function Records({ kind, admin }: { kind: string; admin: boolean }) {
  const rule = kind === "alert-rules",
    alerts = kind === "alerts";
  const [edit, setEdit] = useState<Row>(),
    [q, search] = useState(""),
    [state, filter] = useState(""),
    [page, go] = useState(1),
    [sort, order] = useState("id"),
    [desc, reverse] = useState(false);
  const path = "/" + kind;
  const { data, isError } = useData<any>(
    path +
      (rule
        ? ""
        : "?" +
          new URLSearchParams({
            q,
            page: String(page),
            limit: "20",
            ...(alerts
              ? { state: state || "All" }
              : { sort, desc: String(desc), status: state }),
          })),
  );
  const summary = useData("/alerts/statistics");
  const list: Row[] = data?.items ?? data ?? [];
  return (
    <>
      <div className="row wrap">
        <h1>
          {rule ? "Alert rules" : alerts ? "Alerts & incidents" : "Devices"}
        </h1>
        {admin &&
          (rule ? (
            <button className="primary" onClick={() => setEdit({})}>
              Add rule
            </button>
          ) : (
            <Export path={alerts ? "alerts?minutes=10080" : "devices"} />
          ))}
      </div>
      {alerts && (
        <div className="tools">
          {Object.entries(summary.data || {}).map(([k, v]) => (
            <button
              key={k}
              onClick={() => {
                filter(k[0].toUpperCase() + k.slice(1));
                go(1);
              }}
            >
              {k} · {v}
            </button>
          ))}
        </div>
      )}
      <section>
        {!rule && (
          <div className="tools">
            <input
              placeholder="Search devices or metrics"
              value={q}
              onChange={(e) => {
                search(e.target.value);
                go(1);
              }}
            />
            <select
              aria-label="Filter status"
              value={state}
              onChange={(e) => {
                filter(e.target.value);
                go(1);
              }}
            >
              <option value="">All statuses</option>
              {(alerts
                ? ["Active", "Acknowledged", "Resolved", "Warning", "Critical"]
                : ["Online", "Warning", "Critical", "Offline"]
              ).map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
            {admin && !alerts && (
              <button className="primary" onClick={() => setEdit({})}>
                <Plus size={16} />
                Add device
              </button>
            )}
          </div>
        )}
        {isError ? (
          <p>Could not load records</p>
        ) : !data ? (
          <div className="loading" />
        ) : alerts ? (
          <Alerts data={list} admin={admin} />
        ) : (
          <Table
            data={list}
            keys={
              rule
                ? ["name", "metric", "warning", "critical", "enabled"]
                : [
                    "name",
                    "ip",
                    "type",
                    "location",
                    "status",
                    "latency",
                    "bandwidth",
                    "loss",
                    "cpu",
                    "memory",
                    "last_seen",
                  ]
            }
            sort={
              rule
                ? undefined
                : (k) => {
                    order(k);
                    reverse(k === sort && !desc);
                    go(1);
                  }
            }
            actions={
              admin
                ? (r) => (
                    <>
                      <button onClick={() => setEdit(r)}>Edit</button>
                      <button
                        onClick={() =>
                          confirm(
                            "Delete " +
                              r.name +
                              " and associated monitoring data?",
                          ) && change(path + "/" + r.id, "delete")
                        }
                      >
                        Delete
                      </button>
                    </>
                  )
                : undefined
            }
          />
        )}
        {!rule && (
          <div className="row mt-4">
            <button disabled={page === 1} onClick={() => go(page - 1)}>
              Previous
            </button>
            Page {page}{" "}
            {data?.total != null ? " · " + data.total + " devices" : ""}
            <button
              disabled={
                alerts ? list.length < 20 : page * 20 >= (data?.total || 0)
              }
              onClick={() => go(page + 1)}
            >
              Next
            </button>
          </div>
        )}
      </section>
      {edit && (
        <Editor row={edit} rule={rule} close={() => setEdit(undefined)} />
      )}
    </>
  );
}
