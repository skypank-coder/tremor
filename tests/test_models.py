import json

from agents.config import FIXTURES
from agents.models import (
    BlastNode,
    BlastRadius,
    GraphEdge,
    GraphNode,
    NodeKind,
)


def test_blast_size_property():
    b = BlastRadius(
        ground_zero=["a"],
        nodes=[
            BlastNode(id="a", label="a", kind=NodeKind.file, distance=0),
            BlastNode(id="b", label="b", kind=NodeKind.file, distance=1),
            BlastNode(id="c", label="c", kind=NodeKind.file, distance=2),
        ],
    )
    assert b.size == 2


def test_fixture_graph_shape_valid():
    data = json.loads((FIXTURES / "sample_graph.json").read_text(encoding="utf-8"))
    node_ids = {n["id"] for n in data["nodes"]}
    # every edge endpoint references a real node
    for e in data["edges"]:
        assert e["source"] in node_ids, e
        assert e["target"] in node_ids, e


def test_fixture_graph_parses_into_models():
    data = json.loads((FIXTURES / "sample_graph.json").read_text(encoding="utf-8"))
    nodes = [GraphNode(**n) for n in data["nodes"]]
    edges = [GraphEdge(**e) for e in data["edges"]]
    assert len(nodes) == len(data["nodes"])
    assert len(edges) == len(data["edges"])


def test_fixture_history_nodes_reference_graph():
    graph = json.loads((FIXTURES / "sample_graph.json").read_text(encoding="utf-8"))
    history = json.loads((FIXTURES / "sample_history.json").read_text(encoding="utf-8"))
    node_ids = {n["id"] for n in graph["nodes"]}
    for h in history["nodes"]:
        assert h["node_id"] in node_ids


def test_node_kinds_are_valid_enum():
    data = json.loads((FIXTURES / "sample_graph.json").read_text(encoding="utf-8"))
    valid = {k.value for k in NodeKind}
    for n in data["nodes"]:
        assert n["kind"] in valid


def test_blast_radius_json_roundtrip():
    b = BlastRadius(ground_zero=["x"], nodes=[], edges=[], pipelines=[], teams=[])
    restored = BlastRadius.model_validate_json(b.model_dump_json())
    assert restored.ground_zero == ["x"]
