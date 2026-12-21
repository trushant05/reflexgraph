"""Surgical reflex sub-graph splicer for versioned :class:`PolicyGraph` DAGs.

Unlike monolithic LLM policy rewrites that regenerate an entire script and risk
regressing nominal behavior, :func:`splice_reflex` grafts a minimal, typed
recovery sub-graph onto ONLY the failing node while leaving the nominal spine
100% intact.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from reflexgraph.graph_ir import (
    GraphDiff,
    GraphValidationReport,
    PolicyGraph,
    ReflexEdge,
    SkillNode,
    diff_graphs,
    validate_graph,
)
from reflexgraph.residuals import CalibrationResult
from reflexgraph.sim_engine import (
    FAULT_LOW_FRICTION_SLIP,
    FAULT_NEIGHBOR_COLLISION,
    FAULT_SC_KEY_MISMATCH,
    FAULT_SFP_WEDGE,
)


@dataclass(frozen=True)
class ReflexRecipe:
    """Minimal typed recovery branch specification for a diagnosed physical fault."""

    fault_type: str
    node_id: str
    skill: str
    connector: str
    source_node: str
    rejoin_node: str
    params: dict[str, Any]
    trigger_label: str
    rejoin_label: str
    rationale: str


REFLEX_RECIPES: dict[str, ReflexRecipe] = {
    FAULT_LOW_FRICTION_SLIP: ReflexRecipe(
        fault_type=FAULT_LOW_FRICTION_SLIP,
        node_id="rx_force_ramp_regrasp",
        skill="ForceRampRegrasp",
        connector="any",
        source_node="n1_grasp",
        rejoin_node="n2_lift",
        params={
            "grip_force_n": 15.8,
            "tactile_micro_tug_n": 2.4,
            "slip_threshold_mm": 0.45,
            "speed_mm_s": 18.0,
        },
        trigger_label="slip > 1.2 mm",
        rejoin_label="grip locked",
        rationale="Re-index smooth anodized pull-tab and ramp normal jaw force to prevent axial insertion slip.",
    ),
    FAULT_SFP_WEDGE: ReflexRecipe(
        fault_type=FAULT_SFP_WEDGE,
        node_id="rx_sfp_leadin_wiggle",
        skill="CompliantLeadInWiggle",
        connector="SFP",
        source_node="n4_insert",
        rejoin_node="n5_release_verify",
        params={
            "wiggle_amp_mm": 1.65,
            "yaw_compliance_deg": 5.2,
            "admittance_k_n_mm": 0.45,
            "max_force_n": 9.0,
            "descent_speed_mm_s": 14.0,
        },
        trigger_label="SFP bevel wedge",
        rejoin_label="SFP latched",
        rationale="Engage compliant lissajous lead-in wiggle to center tight 0.15 mm SFP cage bevel wedges.",
    ),
    FAULT_SC_KEY_MISMATCH: ReflexRecipe(
        fault_type=FAULT_SC_KEY_MISMATCH,
        node_id="rx_sc_key_align",
        skill="KeyAlignRotateAndSeat",
        connector="SC",
        source_node="n4_insert",
        rejoin_node="n5_release_verify",
        params={
            "preload_force_n": 2.2,
            "yaw_sweep_deg": 9.2,
            "xy_search_mm": 1.40,
            "max_force_n": 8.5,
            "descent_speed_mm_s": 12.0,
        },
        trigger_label="SC key stall",
        rejoin_label="SC clicked",
        rationale="Sweep wrist roll under 2.2 N preload until keyway drop-in, then seat keyed SC plug to click.",
    ),
    FAULT_NEIGHBOR_COLLISION: ReflexRecipe(
        fault_type=FAULT_NEIGHBOR_COLLISION,
        node_id="rx_vertical_dropin",
        skill="VerticalClearanceDropIn",
        connector="any",
        source_node="n3_approach",
        rejoin_node="n4_insert",
        params={
            "z_clearance_mm": 38.0,
            "max_xy_err_mm": 1.70,
            "xy_lock_tol_mm": 0.25,
            "descent_speed_mm_s": 18.0,
        },
        trigger_label="4 mm boot contact",
        rejoin_label="corridor clear",
        rationale="Elevate 38 mm above protruding 22 mm neighbor fiber boots and drop vertically down the 4 mm lane.",
    ),
}


@dataclass(frozen=True)
class SpliceResult:
    """Outcome of surgically splicing one or more reflex branches into a policy DAG."""

    before_version: str
    after_version: str
    graph: PolicyGraph
    diff: GraphDiff
    validation: GraphValidationReport
    spliced_faults: list[str]
    added_node_ids: list[str]

    def to_compact_dict(self) -> dict[str, Any]:
        """Return compact JSON summary tuned for local 27B agent contexts."""
        return {
            "before_version": self.before_version,
            "after_version": self.after_version,
            "spliced_faults": list(self.spliced_faults),
            "added_nodes": list(self.added_node_ids),
            "nominal_path_preserved": self.diff.nominal_path_preserved,
            "dag_valid": self.validation.valid,
            "node_count": self.validation.node_count,
            "edge_count": self.validation.edge_count,
            "reflex_count": self.validation.reflex_count,
            "diff_summary": self.diff.summary,
        }


def _next_version_label(version: str) -> str:
    """Increment ``vN`` -> ``v(N+1)`` cleanly."""
    match = re.fullmatch(r"v(\d+)", version.strip())
    if match:
        return f"v{int(match.group(1)) + 1}"
    return f"{version}_spliced"


def splice_reflex(
    graph: PolicyGraph,
    faults: str | list[str] | CalibrationResult,
    *,
    next_version: str | None = None,
) -> SpliceResult:
    """Surgically graft minimal reflex sub-graph(s) onto ONLY the failing node(s).

    Nominal nodes and nominal edges remain strictly untouched. The resulting
    graph is validated for DAG acyclicity, reachability, and workspace/force
    safety envelopes before returning.
    """
    if isinstance(faults, CalibrationResult):
        fault_list = list(faults.recommended_faults)
    elif isinstance(faults, str):
        fault_list = [faults]
    else:
        fault_list = list(faults)

    if not fault_list:
        raise ValueError("No fault types provided for reflex splicing.")

    target_version = next_version or _next_version_label(graph.version)
    updated = graph.clone(new_version=target_version)

    spliced_faults: list[str] = []
    added_node_ids: list[str] = []

    for fault in fault_list:
        if fault not in REFLEX_RECIPES:
            valid = ", ".join(sorted(REFLEX_RECIPES))
            raise ValueError(f"Unsupported fault '{fault}'. Supported faults: {valid}")
        recipe = REFLEX_RECIPES[fault]

        if recipe.node_id in updated.nodes:
            # Already spliced; remain idempotent without duplicating edges
            continue

        if recipe.source_node not in updated.nodes:
            raise ValueError(f"Source node '{recipe.source_node}' not found in graph.")
        if recipe.rejoin_node not in updated.nodes:
            raise ValueError(f"Rejoin node '{recipe.rejoin_node}' not found in graph.")

        reflex_node = SkillNode(
            node_id=recipe.node_id,
            skill=recipe.skill,
            connector=recipe.connector,  # type: ignore[arg-type]
            role="reflex",
            params=dict(recipe.params),
            metadata={
                "spliced_in_version": target_version,
                "fault_trigger": recipe.fault_type,
                "rationale": recipe.rationale,
            },
        )
        updated.nodes[recipe.node_id] = reflex_node

        trigger_edge = ReflexEdge(
            edge_id=f"erx_{recipe.source_node}_to_{recipe.node_id}",
            source=recipe.source_node,
            target=recipe.node_id,
            condition=f"on_fault:{recipe.fault_type}",
            priority=10 + len(spliced_faults),
            is_reflex=True,
            label=recipe.trigger_label,
        )
        rejoin_edge = ReflexEdge(
            edge_id=f"erx_{recipe.node_id}_to_{recipe.rejoin_node}",
            source=recipe.node_id,
            target=recipe.rejoin_node,
            condition="on_recovery_ok",
            priority=0,
            is_reflex=True,
            label=recipe.rejoin_label,
        )
        updated.edges.extend([trigger_edge, rejoin_edge])
        spliced_faults.append(fault)
        added_node_ids.append(recipe.node_id)

    validation = validate_graph(updated)
    if not validation.valid:
        raise ValueError(f"Spliced graph failed DAG validation: {'; '.join(validation.errors)}")

    diff = diff_graphs(graph, updated)
    updated.metadata["last_splice"] = {
        "from": graph.version,
        "to": updated.version,
        "faults": spliced_faults,
        "added_nodes": added_node_ids,
    }

    return SpliceResult(
        before_version=graph.version,
        after_version=updated.version,
        graph=updated,
        diff=diff,
        validation=validation,
        spliced_faults=spliced_faults,
        added_node_ids=added_node_ids,
    )
