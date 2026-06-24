// Friendly, honest labels for the active Orbit transport shown in the UI.
const LABELS: Record<string, string> = {
  local: "offline · fixtures",
  fixture: "offline · fallback",
  glab: "Orbit Local · glab",
  rest: "Orbit REST API",
  cli: "Orbit Remote · glab",
  mcp: "Orbit MCP",
};

export function transportLabel(t: string): string {
  return LABELS[t] ?? t;
}

// A transport is "live" when it actually reached GitLab Orbit (not the offline path).
export function isLiveTransport(t: string): boolean {
  return t === "glab" || t === "rest" || t === "cli" || t === "mcp";
}
