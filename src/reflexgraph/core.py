"""Core workflow orchestrator for ReflexGraph.

Coordinates the ZED X Nano taskboard scene initialization, versioned
:class:`PolicyGraph` validation, Real-to-Sim residual calibration, surgical
reflex splicing, adversarial zero-regression gauntlet, and guarded reBot Arm
deployment.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

from reflexgraph.drivers import hardware, sim
from reflexgraph.graph_ir import (
    SKILL_CATALOG,
    PolicyGraph,
    build_baseline_v0_graph,
    validate_graph,
)
from reflexgraph.regression import evaluate_policy, run_full_gauntlet, run_regression_gate
from reflexgraph.residuals import CalibrationResult, ObservedFailureTrace, calibrate_residual
from reflexgraph.sim_engine import EngineName, PhysicsEngine, probe_gpu_vram
from reflexgraph.splicer import REFLEX_RECIPES, splice_reflex
from reflexgraph.taskboard import build_default_taskboard

Mode = Literal["sim", "hardware"]


@dataclass(frozen=True)
class RunResult:
    """Compact structured outcome returned by all ReflexGraph workflows."""

    project: str
    command: str
    mode: Mode
    status: str
    summary: str
    metrics: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """Serialize the result into a JSON-compatible dictionary."""
        return asdict(self)


def get_status(mode: Mode = "sim", engine: EngineName = "mujoco") -> RunResult:
    """Inspect backend driver, physics engine, and co-resident 96 GB VRAM readiness."""
    driver = sim if mode == "sim" else hardware
    probe = driver.probe()
    eng = PhysicsEngine(engine=engine)
    vram = probe_gpu_vram()
    metrics = dict(probe["metrics"])
    metrics.update(
        {
            "engine": eng.engine,
            "adapter_mode": eng.info()["adapter_mode"],
            "vram_source": vram["telemetry_source"],
            "vram_used_gb": vram["vram_used_gb"],
            "vram_total_gb": vram["vram_total_gb"],
            "co_resident_ok": vram["co_resident_ok"],
            "cloud_credits_used": 0,
        }
    )
    return RunResult(
        project="reflexgraph",
        command="status",
        mode=mode,
        status=probe["status"],
        summary=probe["summary"],
        metrics=metrics,
    )


def init_scene(
    *,
    mode: Mode = "sim",
    out_dir: str | Path = "outputs",
) -> RunResult:
    """Initialize 3xSFP+3xSC ZED X Nano taskboard scene and baseline ``v0`` graph."""
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    if mode == "hardware":
        scene_resp = hardware.capture_zed_scene()
        if scene_resp["status"] != "ok":
            return RunResult(
                project="reflexgraph",
                command="scene-init",
                mode=mode,
                status=scene_resp["status"],
                summary=scene_resp["summary"],
                metrics=scene_resp["metrics"],
            )
        scene_data = scene_resp["scene"]
        scene_file = out_path / "zed_scene_live.json"
        scene_file.write_text(json.dumps(scene_data, indent=2) + "\n", encoding="utf-8")
        taskboard = build_default_taskboard(scene_file)
    else:
        scene_resp = sim.load_scene()
        scene_file = Path(scene_resp["scene_path"])
        taskboard = build_default_taskboard(scene_file)

    graph_v0 = build_baseline_v0_graph()
    graph_path = graph_v0.save(out_path / "graph_v0.json")

    return RunResult(
        project="reflexgraph",
        command="scene-init",
        mode=mode,
        status="ok",
        summary="Initialized 3xSFP+3xSC taskboard scene and baseline v0 PolicyGraph.",
        metrics={
            "scene_source": str(scene_file.name),
            "board_mm": list(taskboard.dimensions_mm),
            "bays": list(taskboard.bays.keys()),
            "graph_path": str(graph_path),
            "graph_version": graph_v0.version,
            "node_count": len(graph_v0.nodes),
            "cloud_credits_used": 0,
        },
    )


def list_skills() -> RunResult:
    """Return compact skill catalog separating nominal primitives and reflex recipes."""
    nominal = [name for name, meta in SKILL_CATALOG.items() if meta["role"] != "reflex"]
    reflexes = [
        {
            "skill": recipe.skill,
            "fault": recipe.fault_type,
            "connector": recipe.connector,
            "source": recipe.source_node,
            "rejoin": recipe.rejoin_node,
        }
        for recipe in REFLEX_RECIPES.values()
    ]
    return RunResult(
        project="reflexgraph",
        command="list-skills",
        mode="sim",
        status="ok",
        summary=f"{len(nominal)} nominal skills and {len(reflexes)} surgical reflex primitives ready.",
        metrics={
            "nominal_skills": nominal,
            "reflex_skills": reflexes,
            "cloud_credits_used": 0,
        },
    )


def check_graph(graph_path: str | Path) -> RunResult:
    """Validate a serialized :class:`PolicyGraph` JSON file."""
    graph = PolicyGraph.load(graph_path)
    report = validate_graph(graph)
    return RunResult(
        project="reflexgraph",
        command="validate-graph",
        mode="sim",
        status="ok" if report.valid else "error",
        summary=(
            f"Graph {report.graph_version} valid ({report.node_count} nodes, {report.reflex_count} reflexes)."
            if report.valid
            else f"Graph {report.graph_version} invalid: {'; '.join(report.errors[:2])}"
        ),
        metrics={
            "valid": report.valid,
            "version": report.graph_version,
            "nodes": report.node_count,
            "edges": report.edge_count,
            "reflexes": report.reflex_count,
            "errors": report.errors,
            "warnings": report.warnings,
        },
    )


def eval_sim(
    graph_path: str | Path,
    *,
    bay: str = "ALL",
    perturbation: str = "all",
    engine: EngineName = "mujoco",
    trials: int | None = None,
) -> RunResult:
    """Evaluate a :class:`PolicyGraph` against the deterministic physics engine."""
    graph = PolicyGraph.load(graph_path)
    taskboard = build_default_taskboard()
    phys = PhysicsEngine(engine=engine)
    rep = evaluate_policy(
        graph,
        taskboard,
        phys,
        perturbation=perturbation,
        bay_filter=bay,
        max_trials=trials,
    )
    return RunResult(
        project="reflexgraph",
        command="eval-sim",
        mode="sim",
        status="ok",
        summary=(
            f"Graph {graph.version} ({engine}): perturbed {rep.perturbed_pass_rate_pct}% "
            f"({rep.perturbed_passed}/{rep.perturbed_total}), nominal {rep.nominal_pass_rate_pct}%."
        ),
        metrics={
            "version": rep.graph_version,
            "engine": rep.engine,
            "pass_rate_pct": rep.pass_rate_pct,
            "nominal_pct": rep.nominal_pass_rate_pct,
            "perturbed_pct": rep.perturbed_pass_rate_pct,
            "by_suite": {k: v["pass_rate_pct"] for k, v in rep.by_suite.items()},
            "fault_counts": rep.fault_counts,
            "mean_cycle_s": rep.mean_cycle_time_s,
            "cloud_credits_used": 0,
        },
    )


def run_calibrate_residual(
    *,
    graph_path: str | Path | None = None,
    trace_path: str | Path | None = None,
    perturbation: str = "p1",
    engine: EngineName = "mujoco",
    out_path: str | Path | None = None,
) -> RunResult:
    """Calibrate minimal physical sim perturbation from an observed failure trace."""
    taskboard = build_default_taskboard()
    graph = PolicyGraph.load(graph_path) if graph_path is not None else build_baseline_v0_graph()
    phys = PhysicsEngine(engine=engine)

    if trace_path is not None:
        trace = ObservedFailureTrace.load(trace_path)
    else:
        raw = taskboard.captured_failure_traces.get(perturbation)
        if raw is None:
            return RunResult(
                project="reflexgraph",
                command="calibrate-residual",
                mode="sim",
                status="error",
                summary=f"Unknown perturbation trace '{perturbation}'. Use p1, p2, or p3.",
                metrics={"valid_perturbations": sorted(taskboard.captured_failure_traces.keys())},
            )
        trace = ObservedFailureTrace.from_dict(raw)

    cal = calibrate_residual(trace, graph, taskboard, phys)
    saved_to = str(cal.save(out_path)) if out_path is not None else None
    pert = cal.inferred_perturbation

    return RunResult(
        project="reflexgraph",
        command="calibrate-residual",
        mode="sim",
        status="ok" if cal.reproduced_in_sim else "warning",
        summary=(
            f"Calibrated {cal.bay_id} ({cal.primary_fault}): sim match {cal.sim_match_score:.2f}, "
            f"recommend {cal.recommended_faults}."
        ),
        metrics={
            "bay_id": cal.bay_id,
            "primary_fault": cal.primary_fault,
            "recommended_faults": cal.recommended_faults,
            "friction_mu": round(pert.friction_mu, 3),
            "pose_offset_mm": [round(pert.pose_offset_mm[0], 2), round(pert.pose_offset_mm[1], 2)],
            "yaw_err_deg": round(pert.yaw_err_deg, 2),
            "key_rot_deg": round(pert.key_rot_deg, 2),
            "occupied_neighbors": pert.occupied_neighbors,
            "reproduced_in_sim": cal.reproduced_in_sim,
            "sim_match_score": cal.sim_match_score,
            "evals": cal.optimization_evals,
            "saved_path": saved_to,
        },
    )


def run_splice_reflex(
    graph_path: str | Path,
    *,
    calibration_path: str | Path | None = None,
    fault: str | None = None,
    out_path: str | Path | None = None,
    verify: bool = True,
    engine: EngineName = "mujoco",
) -> RunResult:
    """Surgically splice a reflex branch onto a :class:`PolicyGraph` and optionally gate it."""
    before = PolicyGraph.load(graph_path)
    if calibration_path is not None:
        source: CalibrationResult | list[str] | str = CalibrationResult.load(calibration_path)
    elif fault is not None:
        source = [f.strip() for f in fault.split(",") if f.strip()]
    else:
        return RunResult(
            project="reflexgraph",
            command="splice-reflex",
            mode="sim",
            status="error",
            summary="Provide either --calibration PATH or --fault FAULT_TYPE.",
            metrics={"supported_faults": sorted(REFLEX_RECIPES.keys())},
        )

    spliced = splice_reflex(before, source)
    target_path = Path(out_path) if out_path is not None else Path(graph_path).with_name(
        f"graph_{spliced.after_version}.json"
    )
    spliced.graph.save(target_path)

    metrics = spliced.to_compact_dict()
    metrics["saved_path"] = str(target_path)

    status = "ok"
    if verify:
        taskboard = build_default_taskboard()
        phys = PhysicsEngine(engine=engine)
        gate = run_regression_gate(before, spliced.graph, taskboard, phys)
        metrics["gate_passed"] = gate.gate_passed
        metrics["nominal_regression_pct"] = gate.nominal_regression_pct
        metrics["perturbed_before_pct"] = gate.perturbed_before_pct
        metrics["perturbed_after_pct"] = gate.perturbed_after_pct
        if not gate.gate_passed:
            status = "error"

    return RunResult(
        project="reflexgraph",
        command="splice-reflex",
        mode="sim",
        status=status,
        summary=(
            f"Spliced {spliced.added_node_ids} ({spliced.before_version} -> {spliced.after_version}); "
            f"nominal_preserved={spliced.diff.nominal_path_preserved}."
        ),
        metrics=metrics,
    )


def run_gauntlet(
    *,
    engine: EngineName = "mujoco",
    out_dir: str | Path = "outputs",
) -> RunResult:
    """Execute the full 3-perturbation ``v0 -> v3`` Real->Sim->Real gauntlet."""
    taskboard = build_default_taskboard()
    phys = PhysicsEngine(engine=engine)
    report = run_full_gauntlet(taskboard, phys, out_dir=out_dir)

    curve = {
        step["version"]: step["perturbed_pass_rate_pct"]
        for step in report["progression"]
    }
    return RunResult(
        project="reflexgraph",
        command="run-gauntlet",
        mode="sim",
        status="ok" if report["all_gates_passed"] else "error",
        summary=(
            f"Gauntlet v0->v3 complete: perturbed {report['v0_perturbed_pct']}% -> "
            f"{report['v3_perturbed_pct']}%, Bay 1 nominal regression {report['nominal_regression_pct']}%."
        ),
        metrics={
            "engine": engine,
            "perturbed_curve_pct": curve,
            "bay1_nominal_pct": report["v3_nominal_pct"],
            "nominal_regression_pct": report["nominal_regression_pct"],
            "all_gates_passed": report["all_gates_passed"],
            "spliced_reflexes": len(report["diff_v0_to_v3"]["added_nodes"]),
            "vram_used_gb": report["vram"]["vram_used_gb"],
            "vram_total_gb": report["vram"]["vram_total_gb"],
            "elapsed_ms": report["elapsed_ms"],
            "report_path": str(Path(out_dir) / "gauntlet_report.json"),
            "cloud_credits_used": 0,
        },
    )


def deploy_policy(
    graph_path: str | Path,
    *,
    bay_id: str = "bay2_sfp",
    mode: Mode = "sim",
    confirm: bool = False,
    out_dir: str | Path = "outputs",
) -> RunResult:
    """Deploy a validated :class:`PolicyGraph` with mandatory ``--confirm`` hardware gate."""
    graph = PolicyGraph.load(graph_path)
    val = validate_graph(graph)
    if not val.valid:
        return RunResult(
            project="reflexgraph",
            command="deploy",
            mode=mode,
            status="error",
            summary=f"Refused to deploy invalid PolicyGraph {graph.version}.",
            metrics={"errors": val.errors},
        )

    if mode == "hardware" and not confirm:
        return RunResult(
            project="reflexgraph",
            command="deploy",
            mode=mode,
            status="blocked",
            summary="Hardware deployment to Seeed reBot Arm requires --confirm after sim gate approval.",
            metrics={
                "safety_gate": "active",
                "graph_version": graph.version,
                "target_bay": bay_id,
                "required_flag": "--confirm",
            },
        )

    if mode == "sim":
        outcome = sim.deploy_replay(graph=graph, bay_id=bay_id, out_dir=out_dir)
    else:
        outcome = hardware.deploy_policy(graph=graph, bay_id=bay_id, confirm=confirm, out_dir=out_dir)

    return RunResult(
        project="reflexgraph",
        command="deploy",
        mode=mode,
        status=outcome["status"],
        summary=outcome["summary"],
        metrics=outcome["metrics"],
    )


def execute_workflow(mode: Mode = "sim", confirm: bool = False) -> RunResult:
    """Run the default end-to-end verification workflow (backward-compatible entrypoint)."""
    if mode == "hardware" and not confirm:
        return RunResult(
            project="reflexgraph",
            command="run",
            mode=mode,
            status="blocked",
            summary="Hardware execution requires --confirm after reviewing the dry-run plan.",
            metrics={"safety_gate": "active"},
        )
    if mode == "sim":
        return run_gauntlet(engine="mujoco", out_dir="outputs")
    outcome = hardware.execute()
    return RunResult(
        project="reflexgraph",
        command="run",
        mode=mode,
        status=outcome["status"],
        summary=outcome["summary"],
        metrics=outcome["metrics"],
    )
