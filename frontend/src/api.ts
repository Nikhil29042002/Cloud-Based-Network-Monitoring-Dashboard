import axios from "axios";
import { useQuery, QueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
export const cache = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
});
export const api = axios.create({ baseURL: "/api/v1" });
let pending: Promise<unknown> | undefined;
api.interceptors.response.use(
  (r) => r,
  async (e) => {
    const c = e.config;
    if (
      e.response?.status === 401 &&
      !c.retry &&
      !["/auth/login", "/auth/refresh"].includes(c.url)
    ) {
      c.retry = true;
      try {
        await (pending ??= api
          .post("/auth/refresh")
          .finally(() => (pending = undefined)));
        return api(c);
      } catch {
        cache.setQueryData(["/auth/me"], null);
      }
    }
    return Promise.reject(e);
  },
);
export type Row = Record<string, any>;
export function useData<T = Row>(path: string) {
  return useQuery<T>({
    queryKey: [path],
    queryFn: async () => (await api.get(path)).data,
    refetchInterval: path === "/auth/me" ? false : 30000,
  });
}
export function refresh() {
  cache.invalidateQueries({ predicate: (q) => q.queryKey[0] != "/auth/me" });
}
export function useLive() {
  const [online, set] = useState(false);
  useEffect(() => {
    let stopped = false;
    const open = new Set<string>();
    const cleanup = ["metrics", "alerts"].map((channel) => {
      let watchdog: number;
      let socket: WebSocket,
        timer: number,
        delay = 1000;
      function connect() {
        socket = new WebSocket(
          (location.protocol === "https:" ? "wss://" : "ws://") +
            location.host +
            "/ws/" +
            channel,
        );
        socket.onmessage = (e) => {
          if (stopped) return;
          clearTimeout(watchdog);
          watchdog = window.setTimeout(() => socket.close(), 12000);
          delay = 1000;
          open.add(channel);
          set(open.size === 2);
          if (!JSON.parse(e.data).heartbeat)
            cache.invalidateQueries(
              {
                predicate: (q) => {
                  const key = String(q.queryKey[0]);
                  if (
                    key.includes("summary") ||
                    (key.includes("history") && !key.endsWith("minutes=60"))
                  )
                    return false;
                  return channel === "metrics"
                    ? key.startsWith("/dashboard") ||
                        key.startsWith("/devices") ||
                        key.startsWith("/metrics")
                    : key.startsWith("/alerts") ||
                        key.startsWith("/notifications");
                },
              },
              { cancelRefetch: false },
            );
        };
        socket.onclose = () => {
          if (stopped) return;
          clearTimeout(watchdog);
          open.delete(channel);
          set(false);
          timer = window.setTimeout(connect, delay);
          delay = Math.min(30000, delay * 2);
        };
      }
      connect();
      return () => {
        clearTimeout(watchdog);
        clearTimeout(timer);
        socket.close();
      };
    });
    return () => {
      stopped = true;
      cleanup.forEach((f) => f());
    };
  }, []);
  return online;
}
