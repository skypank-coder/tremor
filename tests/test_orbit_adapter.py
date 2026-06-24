

from agents.config import ROOT
from agents.models import GraphResult, HistoryResult
from agents.orbit_adapter import (
    CliAdapter,
    GlabLocalAdapter,
    LocalAdapter,
    McpAdapter,
    RestAdapter,
    index_repo_python,
    make_adapter,
)


def test_local_schema_has_expected_kinds(adapter):
    schema = adapter.get_graph_schema()
    assert "file" in schema.node_kinds
    assert "calls" in schema.edge_kinds


def test_local_query_graph_returns_nodes_and_edges(adapter):
    g = adapter.query_graph("MATCH (n) RETURN n", {})
    assert isinstance(g, GraphResult)
    assert len(g.nodes) >= 20
    assert len(g.edges) >= 20
    assert g.transport == "local"


def test_local_history_filters_to_requested(adapter):
    h = adapter.query_history(["auth/session.py"])
    assert isinstance(h, HistoryResult)
    assert any(n.node_id == "auth/session.py" for n in h.nodes)


def test_local_history_unknown_falls_back_to_all(adapter):
    h = adapter.query_history(["does/not/exist.py"])
    assert len(h.nodes) >= 1  # falls back to full history rather than empty


def test_make_adapter_default_is_local():
    a = make_adapter()
    assert a.transport == "local"


def test_make_adapter_selects_transport():
    assert make_adapter("rest").transport == "rest"
    assert make_adapter("cli").transport == "cli"
    assert make_adapter("mcp").transport == "mcp"
    assert make_adapter("local").transport == "local"


def test_index_repo_python_finds_agents():
    nodes, edges = index_repo_python(ROOT)
    ids = {n.id for n in nodes}
    assert any(i.startswith("agents/") for i in ids)
    # import edges should connect agent modules to each other
    assert any(e.kind.value == "imports" for e in edges)


def test_local_with_repo_index_adds_nodes():
    fixture_only = LocalAdapter(index_repo=False).query_graph("", {})
    with_repo = LocalAdapter(index_repo=True).query_graph("", {})
    assert len(with_repo.nodes) > len(fixture_only.nodes)


def test_rest_adapter_uses_real_dsl(monkeypatch):
    """REST adapter posts the traversal DSL and maps definition/edge rows."""
    defs = [{"id": "a", "name": "a.py", "path": "a.py", "kind": "file"}]
    edges = [{"source_id": "a", "target_id": "b", "type": "calls"}]
    seen = []

    def fake_post(self, body):
        seen.append(body)
        q = body.get("query", {})
        if q.get("query_type") == "schema":
            return {"result": [{"entity": "Definition"}]}
        if q.get("node", {}).get("entity") == "Edge":
            return {"result": edges}
        return {"result": defs}

    monkeypatch.setattr(RestAdapter, "_post", fake_post)
    a = RestAdapter()
    assert "Definition" in a.get_graph_schema().node_kinds
    g = a.query_graph("", {})
    assert g.transport == "rest"
    assert any(n.id == "a" for n in g.nodes)
    assert any(e.source == "a" and e.kind.value == "calls" for e in g.edges)
    # the request body uses Orbit's real traversal DSL, not Cypher
    assert any(b.get("query", {}).get("query_type") == "traversal" for b in seen)


def test_cli_adapter_query_mocked(monkeypatch):
    defs = [{"id": "x", "name": "x", "path": "x.py", "kind": "function"}]
    edges = [{"source_id": "x", "target_id": "y", "type": "imports"}]

    def fake_query(self, body):
        ent = body["query"]["node"]["entity"]
        return {"result": edges if ent == "Edge" else defs}

    monkeypatch.setattr(CliAdapter, "_query", fake_query)
    a = CliAdapter()
    g = a.query_graph("q", {})
    assert g.transport == "cli"
    assert any(n.id == "x" for n in g.nodes)
    assert any(e.kind.value == "imports" for e in g.edges)


def test_glab_local_adapter_sql_mocked(monkeypatch):
    defs = [{"id": "f", "name": "f", "path": "f.py", "kind": "file"}]
    edges = [{"source_id": "f", "target_id": "g", "type": "calls"}]

    def fake_sql(self, sql):
        return edges if "gl_edge" in sql else defs

    monkeypatch.setattr(GlabLocalAdapter, "_sql", fake_sql)
    a = GlabLocalAdapter()
    g = a.query_graph("", {})
    assert g.transport == "glab"
    assert any(n.id == "f" for n in g.nodes)


def test_glab_local_falls_back_on_error(monkeypatch):
    def boom(self, sql):
        raise RuntimeError("glab not installed")

    monkeypatch.setattr(GlabLocalAdapter, "_sql", boom)
    g = GlabLocalAdapter().query_graph("", {})
    assert len(g.nodes) >= 20  # graceful fixture fallback so the demo never breaks


def test_mcp_adapter_with_injected_call_tool():
    def call_tool(tool, args):
        if tool == "get_graph_schema":
            return {"result": [{"entity": "Definition"}]}
        ent = args.get("query", {}).get("node", {}).get("entity")
        if ent == "Edge":
            return {"result": [{"source_id": "m", "target_id": "n", "type": "calls"}]}
        return {"result": [{"id": "m", "name": "m", "path": "m.py", "kind": "file"}]}

    a = McpAdapter(call_tool=call_tool)
    assert "Definition" in a.get_graph_schema().node_kinds
    g = a.query_graph("q", {})
    assert g.transport == "mcp"
    assert any(n.id == "m" for n in g.nodes)


def test_mcp_adapter_degrades_to_fixture_without_client():
    a = McpAdapter(call_tool=None)
    # no client wired → falls back to fixture so the demo never breaks
    assert len(a.query_graph("q", {}).nodes) >= 20
    assert len(a.get_graph_schema().node_kinds) >= 1
    assert len(a.query_history(["auth/session.py"]).nodes) >= 1


def test_all_transports_share_interface():
    for t in ("local", "glab", "rest", "cli", "mcp"):
        a = make_adapter(t)
        assert a.transport == t
        assert hasattr(a, "get_graph_schema")
        assert hasattr(a, "query_graph")
        assert hasattr(a, "query_history")
