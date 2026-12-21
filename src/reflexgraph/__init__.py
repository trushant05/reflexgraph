"""ReflexGraph — Online Real-to-Sim-to-Real Residual Calibration & Surgical Reflex Splicing."""

from __future__ import annotations

from reflexgraph.graph_ir import (
    GraphDiff,
    GraphValidationReport,
    PolicyGraph,
    ReflexEdge,
    SkillNode,
    build_baseline_v0_graph,
    diff_graphs,
    validate_graph,
)
from reflexgraph.regression import (
    EvaluationReport,
    RegressionGateResult,
    evaluate_policy,
    run_full_gauntlet,
    run_regression_gate,
)
from reflexgraph.residuals import CalibrationResult, ObservedFailureTrace, calibrate_residual
from reflexgraph.sim_engine import PerturbationSpec, PhysicsEngine, TrialTelemetry, probe_gpu_vram
from reflexgraph.splicer import SpliceResult, splice_reflex
from reflexgraph.taskboard import BaySpec, ConnectorSpec, TaskboardModel, build_default_taskboard

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "BaySpec",
    "CalibrationResult",
    "ConnectorSpec",
    "EvaluationReport",
    "GraphDiff",
    "GraphValidationReport",
    "ObservedFailureTrace",
    "PerturbationSpec",
    "PhysicsEngine",
    "PolicyGraph",
    "ReflexEdge",
    "RegressionGateResult",
    "SkillNode",
    "SpliceResult",
    "TaskboardModel",
    "TrialTelemetry",
    "build_baseline_v0_graph",
    "build_default_taskboard",
    "calibrate_residual",
    "diff_graphs",
    "evaluate_policy",
    "probe_gpu_vram",
    "run_full_gauntlet",
    "run_regression_gate",
    "splice_reflex",
    "validate_graph",
]
