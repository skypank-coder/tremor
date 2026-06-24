#!/usr/bin/env python
"""Prove Tremor really talks to GitLab Orbit — across any transport.

Runs the same three Orbit calls (schema → graph → history) through whichever
transport you pick and prints what came back. Use it in the demo video to show a
live Orbit query, or in CI to smoke-test a transport.

    python scripts/verify_orbit.py                 # uses ORBIT_TRANSPORT (.env)
    python scripts/verify_orbit.py --transport glab   # Orbit Local via glab
    python scripts/verify_orbit.py --transport rest   # REST API (needs ORBIT_TOKEN)
    python scripts/verify_orbit.py --transport cli    # glab orbit remote
    python scripts/verify_orbit.py --transport local  # offline fixtures

Exit code is non-zero if the transport returns nothing usable.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:  # keep the box-drawing/checkmarks readable on Windows cp1252 consoles
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from agents.config import get_settings
from agents.orbit_adapter import make_adapter
from agents.orbit_query import definitions_query


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Tremor ↔ GitLab Orbit")
    parser.add_argument(
        "--transport",
        default=None,
        help="local | glab | rest | cli | mcp (defaults to ORBIT_TRANSPORT)",
    )
    parser.add_argument("--index", action="store_true", help="(glab) index this repo first")
    args = parser.parse_args()

    settings = get_settings()
    transport = (args.transport or settings.orbit_transport).lower()
    kwargs = {"index": True} if (transport == "glab" and args.index) else {}

    print(f"▶ Tremor · Orbit verification — transport = {transport}")
    print("─" * 60)

    try:
        adapter = make_adapter(transport, **kwargs)
    except Exception as e:  # pragma: no cover - construction rarely fails
        print(f"✗ could not build adapter: {e}")
        return 2

    # 1) schema
    print("• get_graph_schema() …")
    try:
        schema = adapter.get_graph_schema()
        print(f"  ✓ node kinds: {', '.join(schema.node_kinds[:8])}")
        print(f"  ✓ edge kinds: {', '.join(schema.edge_kinds[:8])}  (source={schema.source})")
    except Exception as e:
        print(f"  ✗ schema failed: {e}")

    # 2) graph — show the real Orbit request we send
    print("\n• query_graph()  — Orbit traversal DSL sent on remote transports:")
    dsl = definitions_query(settings.orbit_path_prefix or None)
    print(f"    {dsl}")
    try:
        graph = adapter.query_graph("", {"path_prefix": settings.orbit_path_prefix or None})
    except Exception as e:
        print(f"  ✗ query_graph failed: {e}")
        return 1
    print(f"  ✓ {len(graph.nodes)} nodes, {len(graph.edges)} edges  (transport={graph.transport})")
    for n in graph.nodes[:5]:
        print(f"      - {n.id}  [{n.kind.value}]  team={n.team or '—'}")

    # 3) history
    print("\n• query_history() …")
    ids = [n.id for n in graph.nodes[:5]]
    try:
        history = adapter.query_history(ids)
        print(f"  ✓ {len(history.nodes)} history rows  (source={history.source})")
    except Exception as e:
        print(f"  ✗ history failed: {e}")

    ok = len(graph.nodes) > 0
    print("─" * 60)
    print("✓ Orbit reachable — usable graph returned." if ok else "✗ no usable graph returned.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
