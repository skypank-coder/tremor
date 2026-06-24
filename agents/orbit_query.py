"""Real GitLab Orbit query builders.

Orbit does NOT use Cypher. Two concrete query surfaces:

* Remote (REST `POST /api/v4/orbit/query` and `glab orbit remote query`) takes a
  structured JSON **traversal DSL**:

      {"query": {"query_type": "traversal",
                 "node": {"id": "p", "entity": "Project",
                          "columns": [...],
                          "filters": {"full_path": {"op": "starts_with", "value": "g/"}}},
                 "limit": 50},
       "format": "raw"}

* Local (`glab orbit local sql`) runs **SQL** against the DuckDB knowledge graph,
  whose code tables are `gl_definition` (functions/classes/files) and `gl_edge`
  (relationships such as calls/imports).

These builders centralise that wire format so the adapters stay thin and the exact
Orbit payloads are testable.
"""

from __future__ import annotations

from typing import Any

# Columns we ask Orbit for on each definition node.
DEFINITION_COLUMNS = ["id", "name", "fqname", "path", "kind"]


def traversal_query(
    entity: str = "Definition",
    columns: list[str] | None = None,
    filters: dict[str, dict[str, Any]] | None = None,
    limit: int = 200,
    fmt: str = "raw",
) -> dict[str, Any]:
    """Build the remote traversal-DSL request body (REST + `glab orbit remote query`)."""
    node: dict[str, Any] = {
        "id": entity[0].lower(),
        "entity": entity,
        "columns": columns or DEFINITION_COLUMNS,
    }
    if filters:
        node["filters"] = filters
    return {"query": {"query_type": "traversal", "node": node, "limit": limit}, "format": fmt}


def definitions_query(path_prefix: str | None = None, limit: int = 500) -> dict[str, Any]:
    """Fetch code definitions, optionally scoped to a path prefix."""
    filters = (
        {"path": {"op": "starts_with", "value": path_prefix}} if path_prefix else None
    )
    return traversal_query("Definition", DEFINITION_COLUMNS, filters, limit)


def edges_query(limit: int = 2000) -> dict[str, Any]:
    """Fetch relationship edges between definitions."""
    return traversal_query(
        "Edge", ["source_id", "target_id", "type"], filters=None, limit=limit
    )


def schema_query() -> dict[str, Any]:
    """Ask Orbit for its graph ontology."""
    return {"query": {"query_type": "schema"}, "format": "raw"}


# ---------------------------------------------------------------- local SQL ---

# The local Orbit graph stores code definitions and their relationships. The DuckDB
# columns (Orbit local v0.79) are aliased here to the names the adapter's row mapper
# expects: gl_definition(id, name, fqn, file_path, definition_type) and
# gl_edge(source_id, target_id, relationship_kind, source_kind, target_kind).
LOCAL_NODES_SQL = (
    "SELECT CAST(id AS VARCHAR) AS id, name, fqn AS fqname, "
    "file_path AS path, definition_type AS kind "
    "FROM gl_definition LIMIT {limit}"
)
LOCAL_EDGES_SQL = (
    "SELECT CAST(source_id AS VARCHAR) AS source_id, "
    "CAST(target_id AS VARCHAR) AS target_id, relationship_kind AS type "
    "FROM gl_edge "
    "WHERE source_kind = 'Definition' AND target_kind = 'Definition' "
    "LIMIT {limit}"
)


def local_nodes_sql(limit: int = 2000) -> str:
    return LOCAL_NODES_SQL.format(limit=limit)


def local_edges_sql(limit: int = 5000) -> str:
    return LOCAL_EDGES_SQL.format(limit=limit)
