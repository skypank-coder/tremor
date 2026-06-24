# Connecting Tremor to GitLab Orbit

Tremor ships working **offline** (`ORBIT_TRANSPORT=local`, bundled fixtures). To run
it against **real GitLab Orbit**, pick one of four live transports. All four go
through one adapter ([`agents/orbit_adapter.py`](../agents/orbit_adapter.py)) and
speak Orbit's real wire format ([`agents/orbit_query.py`](../agents/orbit_query.py)).

Verify any transport in one command:

```bash
make orbit-check T=glab     # or: rest | cli | mcp | local
# equivalently:
python scripts/verify_orbit.py --transport glab
```

It runs `get_graph_schema → query_graph → query_history` and prints what Orbit
returned (and the exact DSL it sent). Exit code is non-zero if nothing usable comes
back.

---

## Transport matrix — what each one needs

| Transport | What it is | What you need | Notes |
|---|---|---|---|
| `local` | Offline fixtures | nothing | Default. The `make demo` path. |
| `glab`  | **Orbit Local** via `glab orbit local` | `glab` ≥ 1.94 | **No GitLab account.** Indexes this repo into DuckDB. |
| `rest`  | **Orbit REST API** | `ORBIT_TOKEN`, `ORBIT_BASE_URL` | `Authorization: Bearer`. Orbit enabled on the group. |
| `cli`   | **Orbit Remote** via `glab orbit remote` | `glab` authenticated to GitLab | Reads JSON query on stdin, `--format raw`. |
| `mcp`   | **Orbit MCP tools** | MCP client wired to Orbit | `query_graph` / `get_graph_schema`. Zero-rated in Duo. |

Every live transport **falls back to the fixture** if Orbit is unreachable, so the
demo never breaks mid-presentation.

---

## `glab` (Orbit Local) — easiest live proof, no account

```bash
glab orbit local --install          # one-time: installs the managed binary
glab orbit local index .            # index this repo into ~/.orbit/graph.duckdb
ORBIT_TRANSPORT=glab make orbit-check
```

Tremor then queries `gl_definition` / `gl_edge` via `glab orbit local sql --raw`.

## `rest` (Orbit REST API)

```bash
cp .env.example .env
# set in .env:
#   ORBIT_TRANSPORT=rest
#   ORBIT_BASE_URL=https://gitlab.com
#   ORBIT_TOKEN=<PAT or Duo agent token with api scope, Orbit enabled on the group>
#   ORBIT_PATH_PREFIX=your-group/your-project/   # optional, scopes the traversal
make orbit-check T=rest
```

The adapter sends:

```http
POST /api/v4/orbit/query
Authorization: Bearer <ORBIT_TOKEN>
Content-Type: application/json

{"query": {"query_type": "traversal", "node": {"entity": "Definition", ...}}, "format": "raw"}
```

## `cli` (Orbit Remote via glab)

```bash
glab auth login        # authenticate glab to your GitLab instance
make orbit-check T=cli
```

Runs `glab orbit remote query - --format raw` (query JSON on stdin) and
`glab orbit remote schema`.

## `mcp` (Orbit MCP tools)

Wire an MCP client that exposes Orbit's `query_graph` / `get_graph_schema` and pass
its `call_tool` callable into `McpAdapter`. On the Duo Agent Platform these calls are
zero-rated.

---

## For the demo / submission

To satisfy "meaningfully uses GitLab Orbit" with a live shot, record
`make orbit-check T=glab` (or `rest`) returning a real graph, then run the dashboard.
If you can't provision Orbit in time, the offline path still demonstrates the full
workflow — state that transparently in the Devpost.
