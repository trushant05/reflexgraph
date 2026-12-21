"""Versioned typed ReflexGraph IR, DAG validation, and structural graph diff.

ReflexGraph extends flat skill-graph policies with typed fault-triggered reflex
sub-graphs. Every policy revision is represented as a strictly acyclic
:class:`PolicyGraph` whose nodes map to verifiable robotic primitives and whose
edges encode nominal transitions or fault-conditioned surgical reflexes.
"""

from __future__ import annotations

import copy
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

ConnectorKind = Literal["any", "SFP", "SC"]
NodeRole = Literal["nominal", "reflex", "guard", "terminal"]

DEFAULT_WORKSPACE_BOUNDS_MM: dict[str, tuple[float, float]] = {
    "x": (-140.0, 140.0),
    "y": (-120.0, 120.0),
    "z": (22.0, 260.0),
}

SAFETY_LIMITS: dict[str, float] = {
    "max_speed_mm_s": 120.0,
    "max_force_n": 18.0,
    "max_grip_force_n": 18.0,
    "min_z_floor_mm": 22.0,
    "max_z_ceiling_mm": 260.0,
    "max_yaw_sweep_deg": 15.0,
}

SKILL_CATALOG: dict[str, dict[str, Any]] = {
    "MoveToPregrasp": {
        "role": "nominal",
        "connector": "any",
        "description": "Position end-effector above staged transceiver or optical plug.",
        "fault_trigger": None,
    },
    "CloseGripper": {
        "role": "nominal",
        "connector": "any",
        "description": "Close parallel-jaw fingers to target normal force with slip monitor.",
        "fault_trigger": None,
    },
    "LiftClear": {
        "role": "nominal",
        "connector": "any",
        "description": "Lift grasped module vertically above staging tray.",
        "fault_trigger": None,
    },
    "MoveAboveBay": {
        "role": "nominal",
        "connector": "any",
        "description": "Transit to target bay pre-insertion pose above faceplate.",
        "fault_trigger": None,
    },
    "LinearInsert": {
        "role": "nominal",
        "connector": "any",
        "description": "Rigid axial insertion along bay normal until seat depth or force stop.",
        "fault_trigger": None,
    },
    "ReleaseAndVerify": {
        "role": "terminal",
        "connector": "any",
        "description": "Release latch-seated module, retreat safely, and verify depth via ZED.",
        "fault_trigger": None,
    },
    "ForceRampRegrasp": {
        "role": "reflex",
        "connector": "any",
        "description": "Re-index fingers, ramp normal force with tactile micro-tug check for low-friction modules.",
        "fault_trigger": "low_friction_slip",
    },
    "CompliantLeadInWiggle": {
        "role": "reflex",
        "connector": "SFP",
        "description": "Admittance-compliant spiral/lissajous micro-wiggle to clear tight SFP cage bevel wedges.",
        "fault_trigger": "sfp_cage_lip_wedge",
    },
    "KeyAlignRotateAndSeat": {
        "role": "reflex",
        "connector": "SC",
        "description": "Light axial preload + bounded wrist roll sweep to engage SC keyway slot and snap-seat.",
        "fault_trigger": "sc_key_mismatch",
    },
    "VerticalClearanceDropIn": {
        "role": "reflex",
        "connector": "any",
        "description": "Elevate above 22 mm neighbor boots and execute XY-locked vertical lane drop-in.",
        "fault_trigger": "neighbor_corridor_collision",
    },
}


@dataclass
class SkillNode:
    """Typed skill node inside a :class:`PolicyGraph`."""

    node_id: str
    skill: str
    connector: ConnectorKind = "any"
    role: NodeRole = "nominal"
    params: dict[str, Any] = field(default_factory=dict)
    target_bay: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize node to a JSON-compatible dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> SkillNode:
        """Deserialize a :class:`SkillNode` from a dictionary."""
        return cls(
            node_id=str(payload["node_id"]),
            skill=str(payload["skill"]),
            connector=payload.get("connector", "any"),
            role=payload.get("role", "nominal"),
            params=dict(payload.get("params", {})),
            target_bay=payload.get("target_bay"),
            metadata=dict(payload.get("metadata", {})),
        )


@dataclass
class ReflexEdge:
    """Directed control or fault-recovery edge between two :class:`SkillNode` items."""

    edge_id: str
    source: str
    target: str
    condition: str = "on_success"
    priority: int = 0
    is_reflex: bool = False
    label: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize edge to a JSON-compatible dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> ReflexEdge:
        """Deserialize a :class:`ReflexEdge` from a dictionary."""
        return cls(
            edge_id=str(payload["edge_id"]),
            source=str(payload["source"]),
            target=str(payload["target"]),
            condition=str(payload.get("condition", "on_success")),
            priority=int(payload.get("priority", 0)),
            is_reflex=bool(payload.get("is_reflex", False)),
            label=str(payload.get("label", "")),
        )


@dataclass
class PolicyGraph:
    """Versioned, strictly acyclic policy DAG with surgical reflex branches."""

    graph_id: str
    version: str
    entry_node: str
    nodes: dict[str, SkillNode]
    edges: list[ReflexEdge]
    parent_version: str | None = None
    description: str = ""
    workspace_bounds_mm: dict[str, tuple[float, float]] = field(
        default_factory=lambda: copy.deepcopy(DEFAULT_WORKSPACE_BOUNDS_MM)
    )
    metadata: dict[str, Any] = field(default_factory=dict)

    def clone(self, *, new_version: str | None = None) -> PolicyGraph:
        """Return a deep copy of the graph, optionally advancing its version."""
        cloned = copy.deepcopy(self)
        if new_version is not None:
            cloned.parent_version = self.version
            cloned.version = new_version
        return cloned

    def outgoing_edges(self, node_id: str) -> list[ReflexEdge]:
        """Return outgoing edges from ``node_id`` ordered by priority."""
        matches = [edge for edge in self.edges if edge.source == node_id]
        return sorted(matches, key=lambda item: (item.priority, item.edge_id))

    def reflex_nodes(self) -> list[SkillNode]:
        """Return all nodes marked with ``role == 'reflex'``."""
        return [node for node in self.nodes.values() if node.role == "reflex"]

    def has_reflex_skill(self, skill_name: str) -> bool:
        """Return True if any reflex node in the graph uses ``skill_name``."""
        return any(node.skill == skill_name for node in self.nodes.values())

    def to_dict(self) -> dict[str, Any]:
        """Serialize graph to a deterministic JSON-compatible dict."""
        return {
            "graph_id": self.graph_id,
            "version": self.version,
            "parent_version": self.parent_version,
            "entry_node": self.entry_node,
            "description": self.description,
            "workspace_bounds_mm": {
                axis: [bounds[0], bounds[1]]
                for axis, bounds in self.workspace_bounds_mm.items()
            },
            "nodes": {nid: node.to_dict() for nid, node in self.nodes.items()},
            "edges": [edge.to_dict() for edge in self.edges],
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> PolicyGraph:
        """Deserialize a :class:`PolicyGraph` from a dictionary."""
        raw_bounds = payload.get("workspace_bounds_mm", DEFAULT_WORKSPACE_BOUNDS_MM)
        bounds = {
            axis: (float(pair[0]), float(pair[1]))
            for axis, pair in raw_bounds.items()
        }
        nodes = {
            nid: SkillNode.from_dict(node_data)
            for nid, node_data in payload["nodes"].items()
        }
        edges = [ReflexEdge.from_dict(edge_data) for edge_data in payload["edges"]]
        return cls(
            graph_id=str(payload["graph_id"]),
            version=str(payload["version"]),
            parent_version=payload.get("parent_version"),
            entry_node=str(payload["entry_node"]),
            description=str(payload.get("description", "")),
            workspace_bounds_mm=bounds,
            nodes=nodes,
            edges=edges,
            metadata=dict(payload.get("metadata", {})),
        )

    def to_json(self, indent: int = 2) -> str:
        """Render the policy graph as formatted JSON."""
        return json.dumps(self.to_dict(), indent=indent)

    @classmethod
    def from_json(cls, raw_json: str) -> PolicyGraph:
        """Parse a policy graph from a JSON string."""
        return cls.from_dict(json.loads(raw_json))

    def save(self, path: str | Path) -> Path:
        """Persist the policy graph to disk as JSON."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.to_json(indent=2) + "\n", encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: str | Path) -> PolicyGraph:
        """Load a policy graph JSON file from disk."""
        return cls.from_json(Path(path).read_text(encoding="utf-8"))

    def to_bart_graph_spec(self) -> dict[str, Any]:
        """Export to an upstream BART ``graph-as-policy`` compatible dictionary."""
        return {
            "schema": "bart.graph_as_policy/v1-reflex-ext",
            "policy_id": f"{self.graph_id}:{self.version}",
            "root": self.entry_node,
            "skills": [
                {
                    "id": node.node_id,
                    "primitive": node.skill,
                    "connector": node.connector,
                    "role": node.role,
                    "parameters": node.params,
                }
                for node in self.nodes.values()
            ],
            "transitions": [
                {
                    "id": edge.edge_id,
                    "from": edge.source,
                    "to": edge.target,
                    "guard": edge.condition,
                    "reflex": edge.is_reflex,
                }
                for edge in self.edges
            ],
        }


@dataclass(frozen=True)
class GraphValidationReport:
    """Validation report produced by :func:`validate_graph`."""

    valid: bool
    graph_version: str
    node_count: int
    edge_count: int
    reflex_count: int
    topological_order: list[str]
    errors: list[str]
    warnings: list[str]

    def to_dict(self) -> dict[str, Any]:
        """Serialize validation report into a dictionary."""
        return asdict(self)


@dataclass(frozen=True)
class GraphDiff:
    """Structural diff comparing a baseline and spliced :class:`PolicyGraph`."""

    before_version: str
    after_version: str
    added_nodes: list[dict[str, Any]]
    removed_nodes: list[str]
    modified_nodes: list[dict[str, Any]]
    added_edges: list[dict[str, Any]]
    removed_edges: list[str]
    spliced_fault_triggers: list[str]
    nominal_path_preserved: bool
    summary: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize graph diff into a JSON-compatible dictionary."""
        return asdict(self)


def validate_graph(graph: PolicyGraph) -> GraphValidationReport:
    """Validate DAG acyclicity, node reachability, skill types, and safety bounds."""
    errors: list[str] = []
    warnings: list[str] = []

    if not graph.nodes:
        errors.append("Graph contains zero nodes.")

    if graph.entry_node not in graph.nodes:
        errors.append(f"Entry node '{graph.entry_node}' is missing from graph.nodes.")

    seen_edge_ids: set[str] = set()
    adjacency: dict[str, list[str]] = {nid: [] for nid in graph.nodes}
    indegree: dict[str, int] = {nid: 0 for nid in graph.nodes}

    for edge in graph.edges:
        if edge.edge_id in seen_edge_ids:
            errors.append(f"Duplicate edge_id '{edge.edge_id}'.")
        seen_edge_ids.add(edge.edge_id)

        if edge.source not in graph.nodes:
            errors.append(f"Edge '{edge.edge_id}' references unknown source '{edge.source}'.")
            continue
        if edge.target not in graph.nodes:
            errors.append(f"Edge '{edge.edge_id}' references unknown target '{edge.target}'.")
            continue
        adjacency[edge.source].append(edge.target)
        indegree[edge.target] += 1

    # Topological sort (Kahn's algorithm) for strict cycle detection
    queue = sorted([nid for nid, deg in indegree.items() if deg == 0])
    topo: list[str] = []
    while queue:
        current = queue.pop(0)
        topo.append(current)
        for nxt in sorted(adjacency[current]):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)
                queue.sort()

    if len(topo) != len(graph.nodes):
        cyclic_nodes = sorted(set(graph.nodes) - set(topo))
        errors.append(f"Cycle detected involving nodes: {', '.join(cyclic_nodes)}.")

    # Reachability from entry_node
    if graph.entry_node in graph.nodes:
        visited: set[str] = set()
        stack = [graph.entry_node]
        while stack:
            curr = stack.pop()
            if curr in visited:
                continue
            visited.add(curr)
            stack.extend(adjacency.get(curr, []))
        orphans = sorted(set(graph.nodes) - visited)
        if orphans:
            errors.append(f"Unreachable nodes from entry '{graph.entry_node}': {', '.join(orphans)}.")

    # Skill catalog & workspace / force safety envelopes
    x_min, x_max = graph.workspace_bounds_mm.get("x", DEFAULT_WORKSPACE_BOUNDS_MM["x"])
    y_min, y_max = graph.workspace_bounds_mm.get("y", DEFAULT_WORKSPACE_BOUNDS_MM["y"])
    z_min, z_max = graph.workspace_bounds_mm.get("z", DEFAULT_WORKSPACE_BOUNDS_MM["z"])

    for nid, node in graph.nodes.items():
        if node.skill not in SKILL_CATALOG:
            errors.append(f"Node '{nid}' uses unregistered skill '{node.skill}'.")
        params = node.params

        for key in ("descent_speed_mm_s", "speed_mm_s", "approach_speed_mm_s"):
            if key in params and float(params[key]) > SAFETY_LIMITS["max_speed_mm_s"]:
                errors.append(
                    f"Node '{nid}' param {key}={params[key]} exceeds max speed {SAFETY_LIMITS['max_speed_mm_s']} mm/s."
                )

        for key in ("max_force_n", "preload_force_n"):
            if key in params and float(params[key]) > SAFETY_LIMITS["max_force_n"]:
                errors.append(
                    f"Node '{nid}' param {key}={params[key]} exceeds force limit {SAFETY_LIMITS['max_force_n']} N."
                )

        if "grip_force_n" in params:
            gf = float(params["grip_force_n"])
            if gf <= 0.0 or gf > SAFETY_LIMITS["max_grip_force_n"]:
                errors.append(
                    f"Node '{nid}' grip_force_n={gf} outside (0, {SAFETY_LIMITS['max_grip_force_n']}] N."
                )

        if "target_x_mm" in params and not (x_min <= float(params["target_x_mm"]) <= x_max):
            errors.append(f"Node '{nid}' target_x_mm={params['target_x_mm']} out of bounds [{x_min}, {x_max}].")
        if "target_y_mm" in params and not (y_min <= float(params["target_y_mm"]) <= y_max):
            errors.append(f"Node '{nid}' target_y_mm={params['target_y_mm']} out of bounds [{y_min}, {y_max}].")
        if "target_z_mm" in params:
            tz = float(params["target_z_mm"])
            if tz < max(z_min, SAFETY_LIMITS["min_z_floor_mm"]) or tz > min(z_max, SAFETY_LIMITS["max_z_ceiling_mm"]):
                errors.append(
                    f"Node '{nid}' target_z_mm={tz} violates Z safety envelope [{max(z_min, SAFETY_LIMITS['min_z_floor_mm'])}, {min(z_max, SAFETY_LIMITS['max_z_ceiling_mm'])}]."
                )

        if "yaw_sweep_deg" in params and abs(float(params["yaw_sweep_deg"])) > SAFETY_LIMITS["max_yaw_sweep_deg"]:
            errors.append(
                f"Node '{nid}' yaw_sweep_deg={params['yaw_sweep_deg']} exceeds ±{SAFETY_LIMITS['max_yaw_sweep_deg']} deg."
            )

        if node.role == "reflex" and not any(e.target == nid and e.is_reflex for e in graph.edges):
            warnings.append(f"Reflex node '{nid}' has no incoming reflex-marked edge.")

    return GraphValidationReport(
        valid=len(errors) == 0,
        graph_version=graph.version,
        node_count=len(graph.nodes),
        edge_count=len(graph.edges),
        reflex_count=len(graph.reflex_nodes()),
        topological_order=topo,
        errors=errors,
        warnings=warnings,
    )


def diff_graphs(before: PolicyGraph, after: PolicyGraph) -> GraphDiff:
    """Compute a structural diff highlighting spliced reflex nodes and edges."""
    before_ids = set(before.nodes)
    after_ids = set(after.nodes)

    added_nodes = [
        {
            "node_id": nid,
            "skill": after.nodes[nid].skill,
            "role": after.nodes[nid].role,
            "connector": after.nodes[nid].connector,
            "params": after.nodes[nid].params,
        }
        for nid in sorted(after_ids - before_ids)
    ]
    removed_nodes = sorted(before_ids - after_ids)

    modified_nodes: list[dict[str, Any]] = []
    for nid in sorted(before_ids & after_ids):
        b_node = before.nodes[nid]
        a_node = after.nodes[nid]
        if b_node.to_dict() != a_node.to_dict():
            modified_nodes.append(
                {
                    "node_id": nid,
                    "before_params": b_node.params,
                    "after_params": a_node.params,
                }
            )

    before_edges = {e.edge_id: e for e in before.edges}
    after_edges = {e.edge_id: e for e in after.edges}

    added_edges = [
        after_edges[eid].to_dict() for eid in sorted(set(after_edges) - set(before_edges))
    ]
    removed_edges = sorted(set(before_edges) - set(after_edges))

    spliced_triggers = sorted(
        {
            edge["condition"]
            for edge in added_edges
            if edge.get("is_reflex") and str(edge.get("condition", "")).startswith("on_fault:")
        }
    )

    # Nominal path is preserved when zero nominal nodes/edges were removed or modified
    nominal_before_nodes = {nid for nid, n in before.nodes.items() if n.role != "reflex"}
    nominal_before_edges = {e.edge_id for e in before.edges if not e.is_reflex}
    nominal_preserved = (
        not any(nid in nominal_before_nodes for nid in removed_nodes)
        and not any(item["node_id"] in nominal_before_nodes for item in modified_nodes)
        and not any(eid in nominal_before_edges for eid in removed_edges)
    )

    summary = (
        f"Diff {before.version} -> {after.version}: "
        f"+{len(added_nodes)} node(s), +{len(added_edges)} edge(s), "
        f"-{len(removed_nodes)} node(s), nominal_preserved={nominal_preserved}."
    )

    return GraphDiff(
        before_version=before.version,
        after_version=after.version,
        added_nodes=added_nodes,
        removed_nodes=removed_nodes,
        modified_nodes=modified_nodes,
        added_edges=added_edges,
        removed_edges=removed_edges,
        spliced_fault_triggers=spliced_triggers,
        nominal_path_preserved=nominal_preserved,
        summary=summary,
    )


def build_baseline_v0_graph() -> PolicyGraph:
    """Build the clean nominal ``v0`` 6-node linear policy DAG (no reflexes)."""
    nodes = {
        "n0_pregrasp": SkillNode(
            node_id="n0_pregrasp",
            skill="MoveToPregrasp",
            connector="any",
            role="nominal",
            params={"speed_mm_s": 65.0, "hover_z_mm": 45.0},
        ),
        "n1_grasp": SkillNode(
            node_id="n1_grasp",
            skill="CloseGripper",
            connector="any",
            role="nominal",
            params={"grip_force_n": 6.0, "slip_threshold_mm": 1.2},
        ),
        "n2_lift": SkillNode(
            node_id="n2_lift",
            skill="LiftClear",
            connector="any",
            role="nominal",
            params={"z_clearance_mm": 18.0, "speed_mm_s": 45.0},
        ),
        "n3_approach": SkillNode(
            node_id="n3_approach",
            skill="MoveAboveBay",
            connector="any",
            role="nominal",
            params={"approach_z_mm": 16.0, "speed_mm_s": 55.0, "lateral_margin_mm": 6.0},
        ),
        "n4_insert": SkillNode(
            node_id="n4_insert",
            skill="LinearInsert",
            connector="any",
            role="nominal",
            params={
                "descent_speed_mm_s": 28.0,
                "max_force_n": 12.0,
                "compliance_mode": "rigid",
            },
        ),
        "n5_release_verify": SkillNode(
            node_id="n5_release_verify",
            skill="ReleaseAndVerify",
            connector="terminal",
            role="terminal",
            params={"seat_depth_tol_mm": 0.45, "retreat_z_mm": 42.0},
        ),
    }
    # Ensure connector uses valid literal
    nodes["n5_release_verify"].connector = "any"

    edges = [
        ReflexEdge("e0_pregrasp_grasp", "n0_pregrasp", "n1_grasp", "on_success", 0, False, "aligned"),
        ReflexEdge("e1_grasp_lift", "n1_grasp", "n2_lift", "on_success", 0, False, "grasped"),
        ReflexEdge("e2_lift_approach", "n2_lift", "n3_approach", "on_success", 0, False, "cleared"),
        ReflexEdge("e3_approach_insert", "n3_approach", "n4_insert", "on_success", 0, False, "over bay"),
        ReflexEdge("e4_insert_verify", "n4_insert", "n5_release_verify", "on_success", 0, False, "seated"),
    ]

    return PolicyGraph(
        graph_id="datacenter_optics_3sfp_3sc",
        version="v0",
        parent_version=None,
        entry_node="n0_pregrasp",
        description="Nominal rigid linear insertion DAG for 3xSFP + 3xSC datacenter optics taskboard.",
        nodes=nodes,
        edges=edges,
        metadata={"author": "ReflexGraph", "target_hardware": "Seeed reBot Arm + Orin AGX ZED X Nano"},
    )
