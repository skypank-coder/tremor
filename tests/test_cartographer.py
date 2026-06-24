from agents.models import EdgeKind, MRDiff


def test_ground_zero_recorded(cartographer, demo_diff):
    blast = cartographer.map_blast(demo_diff)
    assert set(blast.ground_zero) == set(demo_diff.changed_files)


def test_ground_zero_distance_is_zero(cartographer, demo_diff):
    blast = cartographer.map_blast(demo_diff)
    gz = set(blast.ground_zero)
    for n in blast.nodes:
        if n.id in gz:
            assert n.distance == 0


def test_blast_reaches_downstream(cartographer, single_diff):
    blast = cartographer.map_blast(single_diff)
    ids = {n.id for n in blast.nodes}
    # callers of auth/session.py must be in the blast
    assert "auth/tokens.py" in ids
    assert "api/users.py" in ids


def test_depth_limit_respected(cartographer, single_diff):
    shallow = cartographer.map_blast(single_diff, max_depth=1)
    deep = cartographer.map_blast(single_diff, max_depth=4)
    assert shallow.max_depth <= 1
    assert deep.size >= shallow.size


def test_pipelines_detected(cartographer, single_diff):
    blast = cartographer.map_blast(single_diff)
    assert any(p.startswith("pipe:") for p in blast.pipelines)


def test_teams_aggregated(cartographer, demo_diff):
    blast = cartographer.map_blast(demo_diff)
    assert len(blast.teams) >= 2
    assert blast.teams == sorted(blast.teams)


def test_distances_monotonic_via_edges(cartographer, single_diff):
    blast = cartographer.map_blast(single_diff)
    dist = {n.id: n.distance for n in blast.nodes}
    # every dependency edge connects nodes whose distances differ by <= 1
    for e in blast.edges:
        if e.kind == EdgeKind.depends_on and e.source in dist and e.target in dist:
            assert abs(dist[e.source] - dist[e.target]) <= 1


def test_empty_diff_yields_empty_blast(cartographer):
    blast = cartographer.map_blast(MRDiff(mr_ref="empty", changed_files=[]))
    assert blast.size == 0
    assert blast.ground_zero == []


def test_unknown_file_is_ignored(cartographer):
    blast = cartographer.map_blast(MRDiff(changed_files=["nope/missing.py"]))
    assert blast.ground_zero == []


def test_nodes_sorted_by_distance(cartographer, demo_diff):
    blast = cartographer.map_blast(demo_diff)
    dists = [n.distance for n in blast.nodes]
    assert dists == sorted(dists)


def test_size_excludes_ground_zero(cartographer, demo_diff):
    blast = cartographer.map_blast(demo_diff)
    gz = set(blast.ground_zero)
    assert blast.size == sum(1 for n in blast.nodes if n.id not in gz)
