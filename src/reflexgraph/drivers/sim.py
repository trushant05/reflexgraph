"""Zero-hardware simulation and ZED X Nano replay driver (default backend)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from reflexgraph.graph_ir import PolicyGraph
from reflexgraph.taskboard import build_default_taskboard, default_scene_asset_path


def probe() -> dict[str, Any]:
    """Return zero-hardware simulation driver readiness and bundled scene status."""
    scene_path = default_scene_asset_path()
    taskboard = build_default_taskboard(scene_path)
    return {
        "status": "ok",
        "summary": "Zero-hardware simulation & ZED X Nano replay driver ready.",
        "metrics": {
            "backend": "sim",
            "scene_asset": scene_path.name,
            "scene_exists": scene_path.exists(),
            "bays_loaded": len(taskboard.bays),
            "cloud_credits_used": 0,
        },
    }


def load_scene() -> dict[str, Any]:
    """Load the bundled ZED X Nano 3xSFP+3xSC taskboard scene asset."""
    scene_path = default_scene_asset_path()
    scene_data = json.loads(scene_path.read_text(encoding="utf-8"))
    return {
        "status": "ok",
        "scene_path": str(scene_path),
        "scene": scene_data,
    }


def deploy_replay(
    *,
    graph: PolicyGraph,
    bay_id: str = "bay2_sfp",
    out_dir: str | Path = "outputs",
) -> dict[str, Any]:
    """Record a deterministic simulation deployment bundle without physical motion."""
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    bundle_path = target_dir / f"sim_deploy_{graph.version}_{bay_id}.json"
    payload = {
        "mode": "sim",
        "graph_version": graph.version,
        "target_bay": bay_id,
        "node_count": len(graph.nodes),
        "reflex_nodes": [n.node_id for n in graph.reflex_nodes()],
        "bart_graph_spec": graph.to_bart_graph_spec(),
    }
    bundle_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return {
        "status": "ok",
        "summary": f"Deployed PolicyGraph {graph.version} to sim replay target ({bay_id}).",
        "metrics": {
            "backend": "sim",
            "graph_version": graph.version,
            "target_bay": bay_id,
            "reflex_count": len(graph.reflex_nodes()),
            "bundle_path": str(bundle_path),
            "cloud_credits_used": 0,
        },
    }


def execute() -> dict[str, Any]:
    """Execute a deterministic zero-hardware readiness check."""
    return probe()
