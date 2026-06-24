import type { FullGraph, Scenario, SSEEvent } from "./types";

// All backend calls go through the Next.js rewrite at /api -> FastAPI.
const BASE = "/api";

// Bundled fixture so the dashboard renders even with no backend running.
import fallbackGraph from "./fallback-graph.json";

export async function fetchGraph(): Promise<FullGraph> {
  try {
    const r = await fetch(`${BASE}/graph`, { cache: "no-store" });
    if (!r.ok) throw new Error(String(r.status));
    return (await r.json()) as FullGraph;
  } catch {
    return fallbackGraph as FullGraph;
  }
}

// Bundled fallback scenarios so the selector works with no backend.
const FALLBACK_SCENARIOS: Scenario[] = [
  {
    id: "overbroad",
    title: "Over-broad MR",
    tag: "Splittable −60%",
    subtitle: "!482 — token rotation + gateway timeout + user pagination",
    narrative:
      "Three unrelated changes bundled together. Tremor isolates the security-critical token rotation so it ships on its own — dropping the worst-case blast radius by 60%.",
    changed_files: ["auth/tokens.py", "api/gateway.py", "api/users.py"],
    changed_symbols: [],
  },
  {
    id: "coupled",
    title: "Tightly-coupled refactor",
    tag: "Can't split (honest)",
    subtitle: "!503 — refactor session handling + auth middleware",
    narrative:
      "session.py and middleware.py reach almost the same downstream graph, so splitting wouldn't shrink the blast. Tremor says so rather than inventing a meaningless split.",
    changed_files: ["auth/session.py", "auth/middleware.py"],
    changed_symbols: [],
  },
  {
    id: "routine",
    title: "Routine service tweak",
    tag: "Moderate · contained",
    subtitle: "!511 — billing rounding fix + notification copy",
    narrative:
      "A small billing fix with notification and dashboard edits. Contained blast, moderate risk — Tremor green-lights it with a concise comment.",
    changed_files: ["api/billing.py", "services/notifications.py", "web/dashboard.tsx"],
    changed_symbols: [],
  },
  {
    id: "sparse",
    title: "Sparse / unfamiliar change",
    tag: "Routes to a human",
    subtitle: "!517 — new experimental module",
    narrative:
      "A change to a file Orbit barely knows. Confidence is low, so the Reviewer guard refuses to post an authoritative map and files an issue for human review instead.",
    changed_files: ["experimental/new_feature.py"],
    changed_symbols: [],
  },
];

export async function fetchScenarios(): Promise<Scenario[]> {
  try {
    const r = await fetch(`${BASE}/scenarios`, { cache: "no-store" });
    if (!r.ok) throw new Error(String(r.status));
    const data = await r.json();
    return (data.scenarios as Scenario[]) ?? FALLBACK_SCENARIOS;
  } catch {
    return FALLBACK_SCENARIOS;
  }
}

/**
 * POST /analyze and parse the Server-Sent Events stream, invoking `onEvent` per
 * event. Returns a function that aborts the stream.
 */
export function analyzeStream(
  onEvent: (ev: SSEEvent) => void,
  onError?: (e: unknown) => void,
  body: Record<string, unknown> = {},
): () => void {
  const controller = new AbortController();

  (async () => {
    try {
      const res = await fetch(`${BASE}/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
        signal: controller.signal,
      });
      if (!res.body) throw new Error("no stream body");

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        // SSE frames are separated by a blank line. Servers may use either
        // "\n\n" or "\r\n\r\n" (sse-starlette uses CRLF), so split on both.
        const frames = buffer.split(/\r?\n\r?\n/);
        buffer = frames.pop() ?? "";
        for (const frame of frames) {
          let event = "message";
          const dataLines: string[] = [];
          for (const line of frame.split(/\r?\n/)) {
            if (line.startsWith("event:")) event = line.slice(6).trim();
            else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
          }
          if (!dataLines.length) continue;
          try {
            const data = JSON.parse(dataLines.join("\n"));
            onEvent({ event, data } as SSEEvent);
          } catch {
            /* ignore malformed frame */
          }
        }
      }
    } catch (e) {
      if ((e as Error)?.name !== "AbortError") onError?.(e);
    }
  })();

  return () => controller.abort();
}
