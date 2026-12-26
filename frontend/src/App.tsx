import { useEffect, useState } from "react";
import { NavLink, Routes, Route, Navigate } from "react-router-dom";
import {
  Activity,
  LayoutDashboard,
  Server,
  Bell,
  ChartNoAxesCombined,
  SlidersHorizontal,
  Settings,
  PanelLeft,
  Moon,
  Sun,
  LogOut,
  Eye,
  EyeOff,
} from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { api, cache, Row, useData, useLive } from "./api";
import { Overview, Analysis } from "./charts";
import { change, Records } from "./tables";
const brand = (
  <div className="brand">
    <Activity />
    NetPulse
  </div>
);
export function Login() {
  const { register, handleSubmit, formState } = useForm();
  const [show, toggle] = useState(false),
    [error, set] = useState("");
  return (
    <main className="login">
      <form
        onSubmit={handleSubmit(async (values) => {
          if (
            !z
              .object({
                email: z.string().email(),
                password: z.string().min(1),
              })
              .safeParse(values).success
          )
            return set("Enter an email address and password");
          try {
            cache.setQueryData(
              ["/auth/me"],
              (await api.post("/auth/login", values)).data,
            );
          } catch (e: any) {
            set(
              e.response?.status === 429
                ? "Too many attempts. Try again later."
                : "Sign-in failed. Check your credentials.",
            );
          }
        })}
        noValidate
      >
        {brand}
        <h1>Welcome back</h1>
        <p>Sign in to monitor your network.</p>
        <label>
          Email
          <input type="email" autoComplete="username" {...register("email")} />
        </label>
        <label>
          Password
          <input
            type={show ? "text" : "password"}
            autoComplete="current-password"
            {...register("password")}
          />
        </label>
        <button
          type="button"
          className="eye"
          aria-label="Toggle password"
          onClick={() => toggle(!show)}
        >
          {show ? <EyeOff /> : <Eye />}
        </button>
        {error && <p role="alert">{error}</p>}
        <button className="primary w-full" disabled={formState.isSubmitting}>
          Sign in
        </button>
        <small>Simulation mode · Private network</small>
      </form>
    </main>
  );
}
function Console({ user }: { user: Row }) {
  const live = useLive(),
    admin = user.role === "Administrator";
  const [mini, collapse] = useState(innerWidth < 820),
    [dark, theme] = useState(localStorage.theme !== "light"),
    [show, set] = useState(false),
    [msg, toast] = useState(""),
    [enabled, enable] = useState(localStorage.notify !== "off");
  const { data: notes = [] } = useData<Row[]>("/notifications");
  useEffect(() => {
    const listener = (e: Event) => toast((e as CustomEvent).detail);
    window.addEventListener("toast", listener);
    return () => window.removeEventListener("toast", listener);
  }, []);
  useEffect(() => {
    const t = setTimeout(() => toast(""), 3500);
    return () => clearTimeout(t);
  }, [msg]);
  const toggle = () => {
    localStorage.theme = dark ? "light" : "dark";
    theme(!dark);
  };
  return (
    <div className={(mini ? "mini " : "") + (dark ? "dark" : "light")}>
      <aside>
        {brand}
        <small>WORKSPACE</small>
        {[
          LayoutDashboard,
          Server,
          Bell,
          ChartNoAxesCombined,
          SlidersHorizontal,
          Settings,
        ].map((Icon, i) => (
          <NavLink
            key={i}
            title={
              [
                "Overview",
                "Devices",
                "Alerts",
                "Analytics",
                "Alert rules",
                "Settings",
              ][i]
            }
            onClick={() => {
              if (innerWidth < 820) collapse(true);
            }}
            to={
              [
                "/",
                "/devices",
                "/alerts",
                "/analytics",
                "/alert-rules",
                "/settings",
              ][i]
            }
          >
            <Icon />
            <span>
              {
                [
                  "Overview",
                  "Devices",
                  "Alerts",
                  "Analytics",
                  "Alert rules",
                  "Settings",
                ][i]
              }
            </span>
          </NavLink>
        ))}
        <div className="mt-auto">
          <small>{user.role}</small>
          <button
            aria-label="Log out"
            onClick={async () => {
              await api.post("/auth/logout");
              cache.clear();
              location.assign("/");
            }}
          >
            <LogOut />
            <span>Log out</span>
          </button>
        </div>
      </aside>
      <main>
        <header>
          <button
            aria-label="Toggle navigation"
            onClick={() => collapse(!mini)}
          >
            <PanelLeft />
          </button>
          <span className="sim">Simulation mode</span>
          <span className={"ml-auto " + (live ? "Online" : "Warning")}>
            ● {live ? "Live" : "Polling"}
          </span>
          <button aria-label="Theme" onClick={toggle}>
            {dark ? <Sun /> : <Moon />}
          </button>
          <button aria-label="Notifications" onClick={() => set(!show)}>
            <Bell />
            {enabled && notes.some((n) => !n.seen) && <i />}
          </button>
          <strong className="avatar">
            {user.email.slice(0, 2).toUpperCase()}
          </strong>
        </header>
        {show && (
          <section className="notes">
            <h3>Notifications</h3>
            {!notes.length && <p>All caught up</p>}
            {notes.map((n) => (
              <button
                key={n.id}
                disabled={n.seen}
                onClick={() => change("/notifications/" + n.id + "/read")}
              >
                {n.message}
              </button>
            ))}
          </section>
        )}
        <article>
          <Routes>
            <Route path="/" element={<Overview />} />
            {["devices", "alerts", "alert-rules"].map((k) => (
              <Route
                key={k}
                path={"/" + k}
                element={<Records key={k} kind={k} admin={admin} />}
              />
            ))}
            {["analytics", "devices/:id"].map((k) => (
              <Route
                key={k}
                path={k}
                element={<Analysis key={k} admin={admin} />}
              />
            ))}
            <Route
              path="/settings"
              element={
                <>
                  <h1>Settings</h1>
                  <section>
                    <h3>{user.email}</h3>
                    <p>{user.role}</p>
                    <div className="tools">
                      <button onClick={toggle}>
                        {dark ? "Light" : "Dark"} theme
                      </button>
                      <label>
                        <input
                          type="checkbox"
                          checked={enabled}
                          onChange={() => {
                            localStorage.notify = enabled ? "off" : "on";
                            enable(!enabled);
                          }}
                        />{" "}
                        Show unread notification indicator
                      </label>
                    </div>
                  </section>
                </>
              }
            />
            <Route path="*" element={<Navigate to="/" />} />
          </Routes>
        </article>
      </main>
      {msg && (
        <div className="toast" role="status">
          {msg}
        </div>
      )}
    </div>
  );
}
export default function App() {
  const { data, isPending } = useData("/auth/me");
  return isPending ? (
    <div className="loading" />
  ) : data ? (
    <Console user={data} />
  ) : (
    <Login />
  );
}
