"""Zero-Regression Adversarial Gate and 3-Perturbation Optics Gauntlet.

Evaluates a :class:`PolicyGraph` across:
- **Bay 1 Nominal Zero-Regression Lock** (12 deterministic SFP + SC trials),
- **Perturbation 1 (``p1``):** Bay 2 Tight-Fit ``0.15 mm`` SFP cage bevel wedge + smooth low-friction slip,
- **Perturbation 2 (``p2``):** Bay 2 Keyed SC rotation mismatch / incomplete latch seat,
- **Perturbation 3 (``p3``):** Bay 3 Crowded ``4 mm`` pitch neighbor fiber-boot corridor.

Enforces that every surgical reflex splice increases perturbed gauntlet pass
rate while maintaining **0.0% regression** on Bay 1 nominal tasks.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from reflexgraph.graph_ir import (
    GraphDiff,
    PolicyGraph,
    build_baseline_v0_graph,
    diff_graphs,
    validate_graph,
)
from reflexgraph.residuals import ObservedFailureTrace, calibrate_residual
from reflexgraph.sim_engine import (
    PerturbationSpec,
    PhysicsEngine,
    TrialTelemetry,
    probe_gpu_vram,
)
from reflexgraph.splicer import splice_reflex
from reflexgraph.taskboard import TaskboardModel


@dataclass(frozen=True)
class GauntletCase:
    """Single deterministic trial case inside the evaluation suite."""

    case_id: str
    suite: str  # "nominal", "p1", "p2", "p3"
    bay_id: str
    perturbation: PerturbationSpec


@dataclass(frozen=True)
class EvaluationReport:
    """Aggregated simulation evaluation results for one :class:`PolicyGraph`."""

    graph_version: str
    engine: str
    total_trials: int
    passed_trials: int
    pass_rate_pct: float
    nominal_passed: int
    nominal_total: int
    nominal_pass_rate_pct: float
    perturbed_passed: int
    perturbed_total: int
    perturbed_pass_rate_pct: float
    by_suite: dict[str, dict[str, Any]]
    by_bay: dict[str, dict[str, Any]]
    fault_counts: dict[str, int]
    mean_cycle_time_s: float
    trials: list[TrialTelemetry]

    def to_dict(self, *, include_trials: bool = False) -> dict[str, Any]:
        """Serialize evaluation report into JSON-compatible dict."""
        data: dict[str, Any] = {
            "graph_version": self.graph_version,
            "engine": self.engine,
            "total_trials": self.total_trials,
            "passed_trials": self.passed_trials,
            "pass_rate_pct": self.pass_rate_pct,
            "nominal_passed": self.nominal_passed,
            "nominal_total": self.nominal_total,
            "nominal_pass_rate_pct": self.nominal_pass_rate_pct,
            "perturbed_passed": self.perturbed_passed,
            "perturbed_total": self.perturbed_total,
            "perturbed_pass_rate_pct": self.perturbed_pass_rate_pct,
            "by_suite": self.by_suite,
            "by_bay": self.by_bay,
            "fault_counts": self.fault_counts,
            "mean_cycle_time_s": self.mean_cycle_time_s,
        }
        if include_trials:
            data["trials"] = [t.to_dict() for t in self.trials]
        return data


@dataclass(frozen=True)
class RegressionGateResult:
    """Adversarial zero-regression gate verdict comparing ``before`` vs ``after``."""

    before_version: str
    after_version: str
    gate_passed: bool
    nominal_before_pct: float
    nominal_after_pct: float
    nominal_regression_pct: float
    perturbed_before_pct: float
    perturbed_after_pct: float
    perturbed_gain_pct: float
    dag_valid: bool
    nominal_path_preserved: bool
    reason: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize gate verdict."""
        return {
            "before_version": self.before_version,
            "after_version": self.after_version,
            "gate_passed": self.gate_passed,
            "nominal_before_pct": self.nominal_before_pct,
            "nominal_after_pct": self.nominal_after_pct,
            "nominal_regression_pct": self.nominal_regression_pct,
            "perturbed_before_pct": self.perturbed_before_pct,
            "perturbed_after_pct": self.perturbed_after_pct,
            "perturbed_gain_pct": self.perturbed_gain_pct,
            "dag_valid": self.dag_valid,
            "nominal_path_preserved": self.nominal_path_preserved,
            "reason": self.reason,
        }


def build_gauntlet_suite(taskboard: TaskboardModel) -> list[GauntletCase]:
    """Build deterministic 48-trial gauntlet (12 nominal + 36 perturbed across P1/P2/P3)."""
    cases: list[GauntletCase] = []

    # ------------------------------------------------------------------
    # Bay 1 Nominal Zero-Regression Lock (12 trials: 6 SFP + 6 SC)
    # ------------------------------------------------------------------
    nominal_sfp_offsets = [
        (0.10, -0.08, 0.3, 0.43),
        (-0.18, 0.14, -0.5, 0.42),
        (0.22, 0.12, 0.7, 0.41),
        (-0.12, -0.20, -0.4, 0.44),
        (0.25, -0.15, 0.8, 0.40),
        (-0.20, 0.18, -0.6, 0.42),
    ]
    for idx, (ox, oy, yaw, mu) in enumerate(nominal_sfp_offsets, start=1):
        cases.append(
            GauntletCase(
                case_id=f"nom_sfp_{idx:02d}",
                suite="nominal",
                bay_id="bay1_sfp",
                perturbation=PerturbationSpec(
                    friction_mu=mu,
                    pose_offset_mm=(ox, oy),
                    yaw_err_deg=yaw,
                    key_rot_deg=0.0,
                    occupied_neighbors=0,
                    label="bay1_nominal_sfp",
                ),
            )
        )

    nominal_sc_offsets = [
        (0.12, 0.08, 0.5, 0.42),
        (-0.16, -0.10, -0.8, 0.43),
        (0.18, -0.14, 1.1, 0.41),
        (-0.14, 0.16, -0.9, 0.44),
        (0.20, 0.10, 1.2, 0.40),
        (-0.18, -0.12, -1.0, 0.42),
    ]
    for idx, (ox, oy, rot, mu) in enumerate(nominal_sc_offsets, start=1):
        cases.append(
            GauntletCase(
                case_id=f"nom_sc_{idx:02d}",
                suite="nominal",
                bay_id="bay1_sc",
                perturbation=PerturbationSpec(
                    friction_mu=mu,
                    pose_offset_mm=(ox, oy),
                    yaw_err_deg=rot * 0.5,
                    key_rot_deg=rot,
                    occupied_neighbors=0,
                    label="bay1_nominal_sc",
                ),
            )
        )

    # ------------------------------------------------------------------
    # Perturbation 1 (12 trials): Bay 2 Tight-Fit 0.15 mm SFP Wedge + Slip
    # 2 mild edge passes on v0, 9 solved by v1, 1 extreme out-of-envelope corner
    # ------------------------------------------------------------------
    p1_specs = [
        # 2 mild edge trials where v0 passes
        (0.39, (0.22, -0.14), 0.5, "p1_mild_01"),
        (0.41, (-0.18, 0.20), -0.6, "p1_mild_02"),
        # 9 realistic tight-fit bevel wedge + smooth low-friction slip trials
        (0.16, (0.85, -0.45), 2.9, "p1_wedge_slip_01"),
        (0.15, (-0.95, 0.50), -3.2, "p1_wedge_slip_02"),
        (0.17, (1.10, 0.35), 2.4, "p1_wedge_slip_03"),
        (0.18, (-0.75, -0.80), -2.8, "p1_wedge_slip_04"),
        (0.16, (0.90, 0.65), 3.6, "p1_wedge_slip_05"),
        (0.20, (-1.20, 0.30), -2.1, "p1_wedge_slip_06"),
        (0.15, (0.70, -0.95), 3.1, "p1_wedge_slip_07"),
        (0.28, (1.15, -0.55), 3.4, "p1_wedge_only_08"),
        (0.17, (-0.85, 0.70), -3.7, "p1_wedge_slip_09"),
        # 1 honest extreme out-of-envelope corner case
        (0.14, (2.25, -1.10), 6.4, "p1_extreme_oob_10"),
    ]
    for idx, (mu, offset, yaw, label) in enumerate(p1_specs, start=1):
        cases.append(
            GauntletCase(
                case_id=f"p1_{idx:02d}",
                suite="p1",
                bay_id="bay2_sfp",
                perturbation=PerturbationSpec(
                    friction_mu=mu,
                    pose_offset_mm=offset,
                    yaw_err_deg=yaw,
                    key_rot_deg=0.0,
                    occupied_neighbors=0,
                    label=label,
                ),
            )
        )

    # ------------------------------------------------------------------
    # Perturbation 2 (12 trials): Bay 2 Keyed SC Rotation Mismatch
    # 2 mild edge passes on v0, 9 solved by v2, 1 extreme out-of-envelope corner
    # ------------------------------------------------------------------
    p2_specs = [
        # 2 mild edge trials where v0 passes
        (0.38, (0.16, -0.12), 0.8, "p2_mild_01"),
        (0.40, (-0.15, 0.14), -0.9, "p2_mild_02"),
        # 9 keyed SC rotation mismatch + tight-fit offset trials
        (0.34, (0.42, 0.31), 6.2, "p2_key_stall_01"),
        (0.32, (-0.50, 0.35), -5.4, "p2_key_stall_02"),
        (0.35, (0.65, -0.40), 7.5, "p2_key_stall_03"),
        (0.30, (-0.45, -0.55), -4.6, "p2_key_stall_04"),
        (0.36, (0.72, 0.38), 8.1, "p2_key_stall_05"),
        (0.28, (-0.60, 0.45), -6.8, "p2_key_stall_06"),
        (0.18, (0.48, -0.35), 5.8, "p2_key_slip_07"),
        (0.34, (-0.75, -0.30), -7.9, "p2_key_stall_08"),
        (0.33, (0.55, 0.50), 4.9, "p2_key_stall_09"),
        # 1 honest extreme out-of-envelope key rotation (> 9.2 deg safe sweep cap)
        (0.32, (0.60, -0.40), 11.4, "p2_extreme_oob_10"),
    ]
    for idx, (mu, offset, key_rot, label) in enumerate(p2_specs, start=1):
        cases.append(
            GauntletCase(
                case_id=f"p2_{idx:02d}",
                suite="p2",
                bay_id="bay2_sc",
                perturbation=PerturbationSpec(
                    friction_mu=mu,
                    pose_offset_mm=offset,
                    yaw_err_deg=key_rot * 0.4,
                    key_rot_deg=key_rot,
                    occupied_neighbors=0,
                    label=label,
                ),
            )
        )

    # ------------------------------------------------------------------
    # Perturbation 3 (12 trials): Bay 3 Crowded 4 mm Pitch Neighbor Corridor
    # 2 unpopulated-neighbor baseline passes, 10 crowded boot trials solved in v3
    # ------------------------------------------------------------------
    bay3_sfp_nb = [nb.to_dict() for nb in taskboard.get_bay("bay3_sfp").occupied_neighbor_bboxes]
    bay3_sc_nb = [nb.to_dict() for nb in taskboard.get_bay("bay3_sc").occupied_neighbor_bboxes]

    p3_specs = [
        # 2 edge trials with adjacent ports temporarily vacant (v0 passes)
        ("bay3_sfp", 0.38, (0.22, -0.18), 0.6, 0.0, 0, [], "p3_open_sfp_01"),
        ("bay3_sc", 0.39, (-0.18, 0.20), 0.5, 0.9, 0, [], "p3_open_sc_02"),
        # 5 crowded Bay 3 SFP trials (2 occupied neighbors at 4 mm pitch)
        ("bay3_sfp", 0.34, (0.55, -0.30), 1.8, 0.0, 2, bay3_sfp_nb, "p3_crowd_sfp_01"),
        ("bay3_sfp", 0.32, (-0.80, 0.45), -2.5, 0.0, 2, bay3_sfp_nb, "p3_crowd_sfp_02"),
        ("bay3_sfp", 0.17, (0.95, 0.40), 2.9, 0.0, 2, bay3_sfp_nb, "p3_crowd_sfp_03"),
        ("bay3_sfp", 0.35, (-0.65, -0.50), -2.2, 0.0, 2, bay3_sfp_nb, "p3_crowd_sfp_04"),
        ("bay3_sfp", 0.33, (1.05, -0.35), 3.1, 0.0, 2, bay3_sfp_nb, "p3_crowd_sfp_05"),
        # 5 crowded Bay 3 SC trials (2 occupied neighbors at 4 mm pitch + key drift)
        ("bay3_sc", 0.34, (0.45, 0.35), 1.6, 4.8, 2, bay3_sc_nb, "p3_crowd_sc_01"),
        ("bay3_sc", 0.32, (-0.60, -0.30), -2.0, -5.5, 2, bay3_sc_nb, "p3_crowd_sc_02"),
        ("bay3_sc", 0.18, (0.50, -0.45), 1.9, 6.2, 2, bay3_sc_nb, "p3_crowd_sc_03"),
        ("bay3_sc", 0.35, (-0.55, 0.40), -1.5, -4.4, 2, bay3_sc_nb, "p3_crowd_sc_04"),
        ("bay3_sc", 0.33, (0.70, 0.25), 2.1, 5.1, 2, bay3_sc_nb, "p3_crowd_sc_05"),
    ]
    for idx, (bay_id, mu, offset, yaw, key_rot, nb_cnt, nb_boxes, label) in enumerate(p3_specs, start=1):
        cases.append(
            GauntletCase(
                case_id=f"p3_{idx:02d}",
                suite="p3",
                bay_id=bay_id,
                perturbation=PerturbationSpec(
                    friction_mu=mu,
                    pose_offset_mm=offset,
                    yaw_err_deg=yaw,
                    key_rot_deg=key_rot,
                    occupied_neighbors=nb_cnt,
                    occupied_neighbor_bboxes=nb_boxes,
                    label=label,
                ),
            )
        )

    return cases


def evaluate_policy(
    graph: PolicyGraph,
    taskboard: TaskboardModel,
    engine: PhysicsEngine,
    *,
    perturbation: str = "all",
    bay_filter: str = "ALL",
    max_trials: int | None = None,
) -> EvaluationReport:
    """Evaluate a :class:`PolicyGraph` across the deterministic gauntlet suite."""
    all_cases = build_gauntlet_suite(taskboard)
    selected = [
        case
        for case in all_cases
        if (perturbation == "all" or case.suite == perturbation)
        and (bay_filter == "ALL" or case.bay_id == bay_filter)
    ]
    if max_trials is not None and max_trials > 0:
        selected = selected[:max_trials]

    trials: list[TrialTelemetry] = []
    suite_stats: dict[str, list[bool]] = {}
    bay_stats: dict[str, list[bool]] = {}
    fault_counts: dict[str, int] = {}

    for case in selected:
        tel = engine.simulate_trial(graph, taskboard, case.bay_id, case.perturbation)
        trials.append(tel)
        suite_stats.setdefault(case.suite, []).append(tel.success)
        bay_stats.setdefault(case.bay_id, []).append(tel.success)
        if not tel.success:
            fault_counts[tel.fault_type] = fault_counts.get(tel.fault_type, 0) + 1

    total = len(trials)
    passed = sum(1 for t in trials if t.success)
    pass_rate = round((100.0 * passed / total), 1) if total else 0.0

    nom_list = suite_stats.get("nominal", [])
    nom_passed = sum(1 for ok in nom_list if ok)
    nom_total = len(nom_list)
    nom_rate = round((100.0 * nom_passed / nom_total), 1) if nom_total else 0.0

    pert_list = [ok for s, vals in suite_stats.items() if s != "nominal" for ok in vals]
    pert_passed = sum(1 for ok in pert_list if ok)
    pert_total = len(pert_list)
    pert_rate = round((100.0 * pert_passed / pert_total), 1) if pert_total else 0.0

    by_suite = {
        suite: {
            "passed": sum(1 for ok in vals if ok),
            "total": len(vals),
            "pass_rate_pct": round(100.0 * sum(1 for ok in vals if ok) / len(vals), 1),
        }
        for suite, vals in suite_stats.items()
    }
    by_bay = {
        bid: {
            "passed": sum(1 for ok in vals if ok),
            "total": len(vals),
            "pass_rate_pct": round(100.0 * sum(1 for ok in vals if ok) / len(vals), 1),
        }
        for bid, vals in bay_stats.items()
    }
    mean_cycle = round(sum(t.cycle_time_s for t in trials) / total, 2) if total else 0.0

    return EvaluationReport(
        graph_version=graph.version,
        engine=engine.engine,
        total_trials=total,
        passed_trials=passed,
        pass_rate_pct=pass_rate,
        nominal_passed=nom_passed,
        nominal_total=nom_total,
        nominal_pass_rate_pct=nom_rate,
        perturbed_passed=pert_passed,
        perturbed_total=pert_total,
        perturbed_pass_rate_pct=pert_rate,
        by_suite=by_suite,
        by_bay=by_bay,
        fault_counts=fault_counts,
        mean_cycle_time_s=mean_cycle,
        trials=trials,
    )


def run_regression_gate(
    before_graph: PolicyGraph,
    after_graph: PolicyGraph,
    taskboard: TaskboardModel,
    engine: PhysicsEngine,
) -> RegressionGateResult:
    """Verify 0% nominal regression and strict perturbed improvement after a splice."""
    val = validate_graph(after_graph)
    diff = diff_graphs(before_graph, after_graph)
    eval_before = evaluate_policy(before_graph, taskboard, engine, perturbation="all")
    eval_after = evaluate_policy(after_graph, taskboard, engine, perturbation="all")

    nominal_reg = round(eval_before.nominal_pass_rate_pct - eval_after.nominal_pass_rate_pct, 2)
    pert_gain = round(eval_after.perturbed_pass_rate_pct - eval_before.perturbed_pass_rate_pct, 2)

    passed = (
        val.valid
        and diff.nominal_path_preserved
        and nominal_reg <= 0.0
        and pert_gain > 0.0
    )
    if passed:
        reason = (
            f"PASS: perturbed +{pert_gain}% ({eval_before.perturbed_pass_rate_pct}% -> "
            f"{eval_after.perturbed_pass_rate_pct}%), Bay 1 nominal regression {nominal_reg}%."
        )
    else:
        reason = (
            f"FAIL: dag_valid={val.valid}, nominal_preserved={diff.nominal_path_preserved}, "
            f"nominal_regression={nominal_reg}%, perturbed_gain={pert_gain}%."
        )

    return RegressionGateResult(
        before_version=before_graph.version,
        after_version=after_graph.version,
        gate_passed=passed,
        nominal_before_pct=eval_before.nominal_pass_rate_pct,
        nominal_after_pct=eval_after.nominal_pass_rate_pct,
        nominal_regression_pct=nominal_reg,
        perturbed_before_pct=eval_before.perturbed_pass_rate_pct,
        perturbed_after_pct=eval_after.perturbed_pass_rate_pct,
        perturbed_gain_pct=pert_gain,
        dag_valid=val.valid,
        nominal_path_preserved=diff.nominal_path_preserved,
        reason=reason,
    )


def run_full_gauntlet(
    taskboard: TaskboardModel,
    engine: PhysicsEngine,
    *,
    out_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Run the complete 3-perturbation Real->Sim->Real gauntlet (``v0 -> v3``).

    Executes:
    1. Baseline ``v0`` evaluation (Bay 1 nominal vs P1/P2/P3 perturbed).
    2. Cycle 1 (``p1``): calibrate Bay 2 SFP wedge+slip residual -> splice ``v1`` -> gate.
    3. Cycle 2 (``p2``): calibrate Bay 2 SC key-mismatch residual -> splice ``v2`` -> gate.
    4. Cycle 3 (``p3``): calibrate Bay 3 crowded 4 mm corridor -> splice ``v3`` -> gate.

    Persists versioned graphs, structural diffs, and full telemetry report under
    ``out_dir`` when supplied.
    """
    t0 = time.perf_counter()
    graphs: dict[str, PolicyGraph] = {}
    evaluations: dict[str, EvaluationReport] = {}
    calibrations: list[dict[str, Any]] = []
    gates: list[dict[str, Any]] = []
    diffs: dict[str, GraphDiff] = {}

    current = build_baseline_v0_graph()
    graphs[current.version] = current
    evaluations[current.version] = evaluate_policy(current, taskboard, engine, perturbation="all")

    for pert_key, target_ver in (("p1", "v1"), ("p2", "v2"), ("p3", "v3")):
        trace_raw = taskboard.captured_failure_traces.get(pert_key)
        if trace_raw is None:
            raise KeyError(f"Captured failure trace '{pert_key}' missing from taskboard scene.")
        trace = ObservedFailureTrace.from_dict(trace_raw)

        cal = calibrate_residual(trace, current, taskboard, engine)
        spliced = splice_reflex(current, cal, next_version=target_ver)
        gate = run_regression_gate(current, spliced.graph, taskboard, engine)

        calibrations.append(cal.to_dict())
        gates.append(gate.to_dict())
        diffs[f"{current.version}_to_{spliced.graph.version}"] = spliced.diff

        current = spliced.graph
        graphs[current.version] = current
        evaluations[current.version] = evaluate_policy(current, taskboard, engine, perturbation="all")

    full_diff = diff_graphs(graphs["v0"], graphs["v3"])
    diffs["v0_to_v3"] = full_diff
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    vram = probe_gpu_vram()

    progression = [
        {
            "version": ver,
            "perturbed_pass_rate_pct": evaluations[ver].perturbed_pass_rate_pct,
            "perturbed_passed": evaluations[ver].perturbed_passed,
            "perturbed_total": evaluations[ver].perturbed_total,
            "nominal_pass_rate_pct": evaluations[ver].nominal_pass_rate_pct,
            "nominal_passed": evaluations[ver].nominal_passed,
            "nominal_total": evaluations[ver].nominal_total,
            "reflex_count": len(graphs[ver].reflex_nodes()),
            "node_count": len(graphs[ver].nodes),
            "by_suite": evaluations[ver].by_suite,
            "by_bay": evaluations[ver].by_bay,
            "fault_counts": evaluations[ver].fault_counts,
        }
        for ver in ("v0", "v1", "v2", "v3")
    ]

    all_gates_passed = all(g["gate_passed"] for g in gates)
    max_nominal_reg = max(g["nominal_regression_pct"] for g in gates)

    report = {
        "project": "reflexgraph",
        "engine": engine.info(),
        "elapsed_ms": elapsed_ms,
        "cloud_credits_used": 0,
        "all_gates_passed": all_gates_passed,
        "nominal_regression_pct": max_nominal_reg,
        "v0_perturbed_pct": evaluations["v0"].perturbed_pass_rate_pct,
        "v3_perturbed_pct": evaluations["v3"].perturbed_pass_rate_pct,
        "v0_nominal_pct": evaluations["v0"].nominal_pass_rate_pct,
        "v3_nominal_pct": evaluations["v3"].nominal_pass_rate_pct,
        "progression": progression,
        "calibrations": calibrations,
        "gates": gates,
        "diff_v0_to_v3": full_diff.to_dict(),
        "taskboard": taskboard.to_summary_dict(),
        "vram": vram,
        "graphs": {ver: g.to_dict() for ver, g in graphs.items()},
    }

    if out_dir is not None:
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        for ver, g in graphs.items():
            g.save(out_path / f"graph_{ver}.json")
        (out_path / "diff_v0_to_v3.json").write_text(
            json.dumps(full_diff.to_dict(), indent=2) + "\n", encoding="utf-8"
        )
        (out_path / "gauntlet_report.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )

    return report
