// Categorical palette so the idle graph reads as a colourful constellation
// (coloured by owning team) rather than a field of identical grey nodes.
export const TEAM_COLORS: Record<string, string> = {
  Identity: "#22d3ee",
  Platform: "#818cf8",
  Commerce: "#fb7185",
  Growth: "#34d399",
  Security: "#f59e0b",
  Data: "#a78bfa",
  Frontend: "#38bdf8",
  Tremor: "#94a3b8",
};

export const DEFAULT_TEAM_COLOR = "#7c8499";

// Kind-based colours for nodes Orbit doesn't attribute to a team (pipelines).
export const KIND_COLORS: Record<string, string> = {
  pipeline: "#5eead4", // teal — CI pipelines
  service: "#818cf8",
};

export function teamColor(team?: string | null): string {
  if (!team) return DEFAULT_TEAM_COLOR;
  return TEAM_COLORS[team] ?? DEFAULT_TEAM_COLOR;
}

/** Resolve a node colour: team if known, else by kind, else a neutral fallback. */
export function nodeColor(team?: string | null, kind?: string | null): string {
  if (team && TEAM_COLORS[team]) return TEAM_COLORS[team];
  if (kind && KIND_COLORS[kind]) return KIND_COLORS[kind];
  return team ? DEFAULT_TEAM_COLOR : KIND_COLORS.pipeline;
}

export function orderedTeams(): [string, string][] {
  return Object.entries(TEAM_COLORS);
}
