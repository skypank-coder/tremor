from agents.orbit_query import (
    definitions_query,
    edges_query,
    local_edges_sql,
    local_nodes_sql,
    schema_query,
    traversal_query,
)


def test_traversal_query_shape():
    q = traversal_query("Definition")
    assert q["query"]["query_type"] == "traversal"
    assert q["query"]["node"]["entity"] == "Definition"
    assert q["format"] == "raw"
    assert "columns" in q["query"]["node"]


def test_definitions_query_path_filter():
    q = definitions_query("auth/")
    flt = q["query"]["node"]["filters"]["path"]
    assert flt == {"op": "starts_with", "value": "auth/"}


def test_definitions_query_no_filter_when_no_prefix():
    q = definitions_query()
    assert "filters" not in q["query"]["node"]


def test_edges_query_entity():
    q = edges_query()
    assert q["query"]["node"]["entity"] == "Edge"
    assert "source_id" in q["query"]["node"]["columns"]


def test_schema_query_type():
    assert schema_query()["query"]["query_type"] == "schema"


def test_local_sql_targets_real_tables():
    assert "gl_definition" in local_nodes_sql()
    assert "gl_edge" in local_edges_sql()


def test_local_sql_limit_param():
    assert "LIMIT 5" in local_nodes_sql(5)
