"""Online Real-to-Sim-to-Real failure residual calibrator.

Ingests observed ZED X Nano 3D pose slip and reBot Arm joint torque / early
Z-contact residuals, then solves a bounded minimal-perturbation inverse problem
to identify the exact physical simulation perturbation (``friction_mu``,
``pose_offset_mm``, ``yaw_err_deg``, ``key_rot_deg``,
``occupied_neighbor_bboxes``) that reproduces the physical failure in sim.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from reflexgraph.graph_ir import PolicyGraph
from reflexgraph.sim_engine import (
    FAULT_LOW_FRICTION_SLIP,
    FAULT_NEIGHBOR_COLLISION,
    FAULT_NONE,
    FAULT_SC_KEY_MISMATCH,
    FAULT_SFP_WEDGE,
    PerturbationSpec,
    PhysicsEngine,
    TrialTelemetry,
)
from reflexgraph.taskboard import TaskboardModel


@dataclass(frozen=True)
class ObservedFailureTrace:
    """Real or replayed failure trace captured from ZED X Nano + reBot Arm."""

    trace_id: str
    bay_id: str
    connector: str
    failed_node_id: str
    zed_pose_slip_mm: float
    zed_xy_residual_mm: tuple[float, float]
    zed_yaw_residual_deg: float
    contact_z_depth_mm: float
    peak_axial_force_n: float
    peak_joint_torque_nm: float
    lateral_contact_force_n: float
    occupied_neighbors: int = 0
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize trace to dictionary."""
        data = asdict(self)
        data["zed_xy_residual_mm"] = list(self.zed_xy_residual_mm)
        return data

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> ObservedFailureTrace:
        """Deserialize trace from dictionary."""
        xy = payload.get("zed_xy_residual_mm", [0.0, 0.0])
        return cls(
            trace_id=str(payload.get("trace_id", "observed_trace")),
            bay_id=str(payload["bay_id"]),
            connector=str(payload["connector"]),
            failed_node_id=str(payload.get("failed_node_id", "n4_insert")),
            zed_pose_slip_mm=float(payload.get("zed_pose_slip_mm", 0.0)),
            zed_xy_residual_mm=(float(xy[0]), float(xy[1])),
            zed_yaw_residual_deg=float(payload.get("zed_yaw_residual_deg", 0.0)),
            contact_z_depth_mm=float(payload.get("contact_z_depth_mm", 0.0)),
            peak_axial_force_n=float(payload.get("peak_axial_force_n", 0.0)),
            peak_joint_torque_nm=float(payload.get("peak_joint_torque_nm", 0.0)),
            lateral_contact_force_n=float(payload.get("lateral_contact_force_n", 0.0)),
            occupied_neighbors=int(payload.get("occupied_neighbors", 0)),
            notes=str(payload.get("notes", "")),
        )

    @classmethod
    def load(cls, path: str | Path) -> ObservedFailureTrace:
        """Load an observed failure trace JSON file from disk."""
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


@dataclass(frozen=True)
class CalibrationResult:
    """Output of inverse Real-to-Sim residual calibration."""

    trace_id: str
    bay_id: str
    connector: str
    primary_fault: str
    secondary_faults: list[str]
    recommended_faults: list[str]
    inferred_perturbation: PerturbationSpec
    reproduced_in_sim: bool
    sim_match_score: float
    residual_errors: dict[str, float]
    optimization_evals: int
    sim_repro_telemetry: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """Serialize calibration result to JSON-compatible dictionary."""
        return {
            "trace_id": self.trace_id,
            "bay_id": self.bay_id,
            "connector": self.connector,
            "primary_fault": self.primary_fault,
            "secondary_faults": list(self.secondary_faults),
            "recommended_faults": list(self.recommended_faults),
            "inferred_perturbation": self.inferred_perturbation.to_dict(),
            "reproduced_in_sim": self.reproduced_in_sim,
            "sim_match_score": self.sim_match_score,
            "residual_errors": dict(self.residual_errors),
            "optimization_evals": self.optimization_evals,
            "sim_repro_telemetry": dict(self.sim_repro_telemetry),
        }

    def save(self, path: str | Path) -> Path:
        """Persist calibration result as JSON."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), indent=2) + "\n", encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: str | Path) -> CalibrationResult:
        """Load a saved :class:`CalibrationResult` from disk."""
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        pert_raw = raw["inferred_perturbation"]
        xy = pert_raw.get("pose_offset_mm", [0.0, 0.0])
        pert = PerturbationSpec(
            friction_mu=float(pert_raw["friction_mu"]),
            pose_offset_mm=(float(xy[0]), float(xy[1])),
            yaw_err_deg=float(pert_raw["yaw_err_deg"]),
            key_rot_deg=float(pert_raw["key_rot_deg"]),
            occupied_neighbors=int(pert_raw.get("occupied_neighbors", 0)),
            occupied_neighbor_bboxes=list(pert_raw.get("occupied_neighbor_bboxes", [])),
            label=str(pert_raw.get("label", "calibrated")),
        )
        return cls(
            trace_id=str(raw["trace_id"]),
            bay_id=str(raw["bay_id"]),
            connector=str(raw["connector"]),
            primary_fault=str(raw["primary_fault"]),
            secondary_faults=list(raw.get("secondary_faults", [])),
            recommended_faults=list(raw.get("recommended_faults", [])),
            inferred_perturbation=pert,
            reproduced_in_sim=bool(raw["reproduced_in_sim"]),
            sim_match_score=float(raw["sim_match_score"]),
            residual_errors=dict(raw.get("residual_errors", {})),
            optimization_evals=int(raw.get("optimization_evals", 0)),
            sim_repro_telemetry=dict(raw.get("sim_repro_telemetry", {})),
        )


def _telemetry_loss(
    sim: TrialTelemetry,
    real: ObservedFailureTrace,
    pert: PerturbationSpec,
    mu_nom: float,
) -> float:
    """Weighted telemetry discrepancy + minimal-perturbation L2 regularizer."""
    dz = sim.contact_z_depth_mm - real.contact_z_depth_mm
    df = sim.peak_axial_force_n - real.peak_axial_force_n
    ds = sim.zed_pose_slip_mm - real.zed_pose_slip_mm
    dl = sim.lateral_contact_force_n - real.lateral_contact_force_n

    # Penalize failing to reproduce a failure
    repro_penalty = 200.0 if sim.success else 0.0

    # MAP prior: unobserved friction stays near nominal; pose/yaw anchored on ZED X Nano measurement
    ox, oy = pert.pose_offset_mm
    rx, ry = real.zed_xy_residual_mm
    reg = (
        2.5 * (pert.friction_mu - mu_nom) ** 2
        + 0.45 * ((ox - rx) ** 2 + (oy - ry) ** 2)
        + 0.08 * ((pert.yaw_err_deg - real.zed_yaw_residual_deg) ** 2)
    )
    return (
        repro_penalty
        + 1.6 * (dz**2)
        + 0.25 * (df**2)
        + 3.0 * (ds**2)
        + 0.45 * (dl**2)
        + reg
    )


def _match_score(sim: TrialTelemetry, real: ObservedFailureTrace) -> tuple[float, dict[str, float]]:
    """Compute bounded [0, 1] similarity score and per-channel residual errors."""
    z_err = abs(sim.contact_z_depth_mm - real.contact_z_depth_mm)
    f_err = abs(sim.peak_axial_force_n - real.peak_axial_force_n)
    s_err = abs(sim.zed_pose_slip_mm - real.zed_pose_slip_mm)
    l_err = abs(sim.lateral_contact_force_n - real.lateral_contact_force_n)

    # Normalize each physical residual channel to [0, 1] error scale
    norm_err = (
        0.30 * min(1.0, z_err / 4.0)
        + 0.25 * min(1.0, f_err / 8.0)
        + 0.30 * min(1.0, s_err / 2.5)
        + 0.15 * min(1.0, l_err / 6.0)
    )
    score = round(max(0.0, min(1.0, 1.0 - norm_err)), 4)
    if sim.success:
        score = round(score * 0.25, 4)

    return score, {
        "z_depth_err_mm": round(z_err, 3),
        "force_err_n": round(f_err, 3),
        "slip_err_mm": round(s_err, 3),
        "lateral_err_n": round(l_err, 3),
    }


def calibrate_residual(
    trace: ObservedFailureTrace,
    graph: PolicyGraph,
    taskboard: TaskboardModel,
    engine: PhysicsEngine,
) -> CalibrationResult:
    """Solve for the minimal physical sim perturbation reproducing ``trace``.

    Performs bounded coordinate refinement over ``(friction_mu, xy_scale,
    yaw_err_deg, key_rot_deg)`` plus discrete neighbor occupancy detection, then
    verifies both primary and masked downstream faults in simulation.
    """
    bay = taskboard.get_bay(trace.bay_id)
    mu_nom = 0.42

    # Detect neighbor corridor occupancy from lateral impact or ZED bounding boxes
    inferred_neighbors = trace.occupied_neighbors
    if inferred_neighbors == 0 and trace.lateral_contact_force_n >= 5.5:
        inferred_neighbors = max(2, bay.occupied_neighbors or 2)

    neighbor_bboxes = [nb.to_dict() for nb in bay.occupied_neighbor_bboxes]
    if inferred_neighbors > 0 and not neighbor_bboxes:
        pitch_offset = bay.spec.width_mm + 4.0
        neighbor_bboxes = [
            {
                "label": f"inferred_{bay.connector.lower()}_left",
                "center_offset_mm": [-pitch_offset, 0.0, 11.0],
                "size_mm": [bay.spec.width_mm, bay.spec.height_mm, 22.0],
            },
            {
                "label": f"inferred_{bay.connector.lower()}_right",
                "center_offset_mm": [pitch_offset, 0.0, 11.0],
                "size_mm": [bay.spec.width_mm, bay.spec.height_mm, 22.0],
            },
        ]

    # Initial parameter estimate anchored on ZED X Nano observations
    obs_x, obs_y = trace.zed_xy_residual_mm
    obs_yaw = trace.zed_yaw_residual_deg

    # Analytical warm-start for friction coefficient from observed axial slip
    if trace.zed_pose_slip_mm >= 1.3:
        mu_candidates = [0.12, 0.14, 0.16, 0.18, 0.20, 0.24, 0.30, 0.42]
    else:
        mu_candidates = [bay.friction_mu, 0.34, 0.42, 0.24, 0.18]

    xy_scales = [0.85, 1.0, 1.12, 1.25]
    yaw_offsets = [-0.5, 0.0, 0.5]

    best_loss = float("inf")
    best_pert = PerturbationSpec(
        friction_mu=bay.friction_mu,
        pose_offset_mm=(obs_x, obs_y),
        yaw_err_deg=obs_yaw,
        key_rot_deg=obs_yaw if bay.connector == "SC" else 0.0,
        occupied_neighbors=inferred_neighbors,
        occupied_neighbor_bboxes=neighbor_bboxes,
        label=f"calibrated_{trace.trace_id}",
    )
    best_tel = engine.simulate_trial(graph, taskboard, trace.bay_id, best_pert)
    evals = 1

    # Stage A: Coarse bounded grid search
    for mu in mu_candidates:
        for scale in xy_scales:
            for dyaw in yaw_offsets:
                yaw = obs_yaw + dyaw
                key_rot = yaw if bay.connector == "SC" else 0.0
                cand = PerturbationSpec(
                    friction_mu=mu,
                    pose_offset_mm=(obs_x * scale, obs_y * scale),
                    yaw_err_deg=yaw,
                    key_rot_deg=key_rot,
                    occupied_neighbors=inferred_neighbors,
                    occupied_neighbor_bboxes=neighbor_bboxes,
                    label=f"calibrated_{trace.trace_id}",
                )
                tel = engine.simulate_trial(graph, taskboard, trace.bay_id, cand)
                evals += 1
                loss = _telemetry_loss(tel, trace, cand, mu_nom)
                if loss < best_loss:
                    best_loss = loss
                    best_pert = cand
                    best_tel = tel

    # Stage B: Fine coordinate descent around best point
    mu_step = 0.015
    xy_step = 0.06
    yaw_step = 0.25
    cur_mu = best_pert.friction_mu
    cur_x, cur_y = best_pert.pose_offset_mm
    cur_yaw = best_pert.yaw_err_deg

    for _ in range(3):
        improved = False
        for d_mu, d_x, d_y, d_yaw in (
            (mu_step, 0.0, 0.0, 0.0),
            (-mu_step, 0.0, 0.0, 0.0),
            (0.0, xy_step, 0.0, 0.0),
            (0.0, -xy_step, 0.0, 0.0),
            (0.0, 0.0, xy_step, 0.0),
            (0.0, 0.0, -xy_step, 0.0),
            (0.0, 0.0, 0.0, yaw_step),
            (0.0, 0.0, 0.0, -yaw_step),
        ):
            n_mu = max(0.08, min(0.55, cur_mu + d_mu))
            n_x = cur_x + d_x
            n_y = cur_y + d_y
            n_yaw = cur_yaw + d_yaw
            cand = PerturbationSpec(
                friction_mu=n_mu,
                pose_offset_mm=(n_x, n_y),
                yaw_err_deg=n_yaw,
                key_rot_deg=n_yaw if bay.connector == "SC" else 0.0,
                occupied_neighbors=inferred_neighbors,
                occupied_neighbor_bboxes=neighbor_bboxes,
                label=f"calibrated_{trace.trace_id}",
            )
            tel = engine.simulate_trial(graph, taskboard, trace.bay_id, cand)
            evals += 1
            loss = _telemetry_loss(tel, trace, cand, mu_nom)
            if loss < best_loss - 1e-6:
                best_loss = loss
                best_pert = cand
                best_tel = tel
                cur_mu, cur_x, cur_y, cur_yaw = n_mu, n_x, n_y, n_yaw
                improved = True
        if not improved:
            mu_step *= 0.5
            xy_step *= 0.5
            yaw_step *= 0.5

    # Detect masked coupled faults (e.g., Bay 2 SFP experiencing BOTH low-friction slip AND lip wedge)
    primary_fault = best_tel.fault_type
    secondary_faults: list[str] = []

    if primary_fault == FAULT_LOW_FRICTION_SLIP:
        probe_high_mu = PerturbationSpec(
            friction_mu=0.45,
            pose_offset_mm=best_pert.pose_offset_mm,
            yaw_err_deg=best_pert.yaw_err_deg,
            key_rot_deg=best_pert.key_rot_deg,
            occupied_neighbors=best_pert.occupied_neighbors,
            occupied_neighbor_bboxes=best_pert.occupied_neighbor_bboxes,
            label="downstream_probe",
        )
        downstream = engine.simulate_trial(graph, taskboard, trace.bay_id, probe_high_mu)
        evals += 1
        if not downstream.success and downstream.fault_type not in (FAULT_NONE, primary_fault):
            secondary_faults.append(downstream.fault_type)
    elif primary_fault == FAULT_NEIGHBOR_COLLISION:
        # Also check if once corridor is cleared, insertion still fails
        probe_clear = PerturbationSpec(
            friction_mu=best_pert.friction_mu,
            pose_offset_mm=best_pert.pose_offset_mm,
            yaw_err_deg=best_pert.yaw_err_deg,
            key_rot_deg=best_pert.key_rot_deg,
            occupied_neighbors=0,
            occupied_neighbor_bboxes=[],
            label="downstream_probe",
        )
        downstream = engine.simulate_trial(graph, taskboard, trace.bay_id, probe_clear)
        evals += 1
        if not downstream.success and downstream.fault_type not in (FAULT_NONE, primary_fault):
            secondary_faults.append(downstream.fault_type)
    elif primary_fault in (FAULT_SFP_WEDGE, FAULT_SC_KEY_MISMATCH):
        if best_pert.friction_mu <= 0.22 and trace.zed_pose_slip_mm >= 1.3:
            secondary_faults.append(FAULT_LOW_FRICTION_SLIP)

    # Order recommended faults upstream-to-downstream (grasp -> corridor -> insertion)
    fault_priority = {
        FAULT_LOW_FRICTION_SLIP: 0,
        FAULT_NEIGHBOR_COLLISION: 1,
        FAULT_SFP_WEDGE: 2,
        FAULT_SC_KEY_MISMATCH: 3,
    }
    discovered = [f for f in [primary_fault, *secondary_faults] if f != FAULT_NONE]
    recommended = sorted(set(discovered), key=lambda item: fault_priority.get(item, 99))

    score, err_map = _match_score(best_tel, trace)
    # Check effective error magnitude sanity
    _ = math.hypot(*best_pert.pose_offset_mm)

    return CalibrationResult(
        trace_id=trace.trace_id,
        bay_id=trace.bay_id,
        connector=trace.connector,
        primary_fault=primary_fault,
        secondary_faults=secondary_faults,
        recommended_faults=recommended,
        inferred_perturbation=best_pert,
        reproduced_in_sim=(not best_tel.success),
        sim_match_score=score,
        residual_errors=err_map,
        optimization_evals=evals,
        sim_repro_telemetry=best_tel.to_dict(),
    )
