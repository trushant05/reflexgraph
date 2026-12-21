"""Comprehensive unit tests for ReflexGraph IR, calibrator, splicer, gauntlet, CLI, and UI."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from reflexgraph.cli import main as cli_main
from reflexgraph.drivers import hardware
from reflexgraph.graph_ir import (
    PolicyGraph,
    ReflexEdge,
    SkillNode,
    build_baseline_v0_graph,
    diff_graphs,
    validate_graph,
)
from reflexgraph.regression import evaluate_policy, run_full_gauntlet, run_regression_gate
from reflexgraph.residuals import ObservedFailureTrace, calibrate_residual
from reflexgraph.sim_engine import (
    FAULT_LOW_FRICTION_SLIP,
    FAULT_NEIGHBOR_COLLISION,
    FAULT_SC_KEY_MISMATCH,
    FAULT_SFP_WEDGE,
    PerturbationSpec,
    PhysicsEngine,
    probe_gpu_vram,
)
from reflexgraph.splicer import splice_reflex
from reflexgraph.taskboard import SC_SPEC, SFP_SPEC, build_default_taskboard
from reflexgraph.webapp import load_or_generate_state, render_dashboard_html


class TestReflexGraphIR(unittest.TestCase):
    """Validate PolicyGraph serialization, DAG acyclicity, workspace bounds, and diffs."""

    def test_baseline_v0_valid_and_roundtrips_json(self) -> None:
        g0 = build_baseline_v0_graph()
        rep = validate_graph(g0)
        self.assertTrue(rep.valid, rep.errors)
        self.assertEqual(rep.node_count, 6)
        self.assertEqual(rep.reflex_count, 0)

        reloaded = PolicyGraph.from_json(g0.to_json())
        self.assertEqual(g0.to_dict(), reloaded.to_dict())
        bart_spec = g0.to_bart_graph_spec()
        self.assertEqual(bart_spec["root"], "n0_pregrasp")
        self.assertEqual(len(bart_spec["skills"]), 6)

    def test_cycle_detection_rejects_cyclic_graph(self) -> None:
        g = build_baseline_v0_graph()
        g.edges.append(
            ReflexEdge("e_bad_cycle", "n4_insert", "n1_grasp", "on_fault:test", 99, True, "bad")
        )
        rep = validate_graph(g)
        self.assertFalse(rep.valid)
        self.assertTrue(any("Cycle detected" in err for err in rep.errors))

    def test_workspace_and_force_bounds_rejected(self) -> None:
        g = build_baseline_v0_graph()
        g.nodes["n4_insert"].params["max_force_n"] = 45.0
        g.nodes["n4_insert"].params["target_z_mm"] = 5.0
        rep = validate_graph(g)
        self.assertFalse(rep.valid)
        self.assertTrue(any("force limit" in err for err in rep.errors))
        self.assertTrue(any("Z safety envelope" in err for err in rep.errors))

    def test_unreachable_node_rejected(self) -> None:
        g = build_baseline_v0_graph()
        g.nodes["orphan"] = SkillNode("orphan", "LiftClear", "any", "nominal", {"speed_mm_s": 20.0})
        rep = validate_graph(g)
        self.assertFalse(rep.valid)
        self.assertTrue(any("Unreachable" in err for err in rep.errors))


class TestTaskboardAndPhysics(unittest.TestCase):
    """Validate 3xSFP+3xSC geometry, pluggable engines, and VRAM telemetry."""

    def test_taskboard_exact_optics_dimensions(self) -> None:
        tb = build_default_taskboard()
        self.assertEqual(tb.dimensions_mm, (180.0, 120.0, 28.0))
        self.assertEqual(len(tb.bays), 6)
        self.assertEqual((SFP_SPEC.width_mm, SFP_SPEC.height_mm), (13.9, 9.2))
        self.assertEqual((SC_SPEC.width_mm, SC_SPEC.height_mm), (9.4, 9.4))
        self.assertTrue(SC_SPEC.keyed)
        self.assertAlmostEqual(tb.get_bay("bay1_sfp").clearance_mm, 0.40)
        self.assertAlmostEqual(tb.get_bay("bay2_sfp").clearance_mm, 0.15)
        self.assertAlmostEqual(tb.get_bay("bay3_sfp").neighbor_pitch_mm, 4.0)
        self.assertEqual(len(tb.get_bay("bay3_sfp").occupied_neighbor_bboxes), 2)

    def test_both_engines_and_vram_probe(self) -> None:
        tb = build_default_taskboard()
        g0 = build_baseline_v0_graph()
        for engine_name in ("mujoco", "bart"):
            eng = PhysicsEngine(engine_name)  # type: ignore[arg-type]
            tel = eng.simulate_trial(
                g0,
                tb,
                "bay1_sfp",
                PerturbationSpec(friction_mu=0.42, pose_offset_mm=(0.1, -0.1), yaw_err_deg=0.4),
            )
            self.assertTrue(tel.success)
            self.assertEqual(tel.engine, engine_name)

        vram = probe_gpu_vram()
        self.assertGreater(vram["vram_total_gb"], 0.0)
        self.assertIn("telemetry_source", vram)


class TestCalibratorSplicerAndGauntlet(unittest.TestCase):
    """Validate Real->Sim calibration, surgical splicing, and 0%-regression gauntlet."""

    def test_residual_calibration_reproduces_all_three_perturbations(self) -> None:
        tb = build_default_taskboard()
        g0 = build_baseline_v0_graph()
        eng = PhysicsEngine("mujoco")

        cal_p1 = calibrate_residual(
            ObservedFailureTrace.from_dict(tb.captured_failure_traces["p1"]), g0, tb, eng
        )
        self.assertTrue(cal_p1.reproduced_in_sim)
        self.assertGreaterEqual(cal_p1.sim_match_score, 0.90)
        self.assertIn(FAULT_LOW_FRICTION_SLIP, cal_p1.recommended_faults)
        self.assertIn(FAULT_SFP_WEDGE, cal_p1.recommended_faults)

        cal_p2 = calibrate_residual(
            ObservedFailureTrace.from_dict(tb.captured_failure_traces["p2"]), g0, tb, eng
        )
        self.assertTrue(cal_p2.reproduced_in_sim)
        self.assertGreaterEqual(cal_p2.sim_match_score, 0.90)
        self.assertIn(FAULT_SC_KEY_MISMATCH, cal_p2.recommended_faults)

        cal_p3 = calibrate_residual(
            ObservedFailureTrace.from_dict(tb.captured_failure_traces["p3"]), g0, tb, eng
        )
        self.assertTrue(cal_p3.reproduced_in_sim)
        self.assertGreaterEqual(cal_p3.sim_match_score, 0.95)
        self.assertIn(FAULT_NEIGHBOR_COLLISION, cal_p3.recommended_faults)

    def test_surgical_splicer_preserves_nominal_spine(self) -> None:
        g0 = build_baseline_v0_graph()
        s1 = splice_reflex(g0, [FAULT_LOW_FRICTION_SLIP, FAULT_SFP_WEDGE])
        self.assertEqual(s1.after_version, "v1")
        self.assertTrue(s1.validation.valid)
        self.assertTrue(s1.diff.nominal_path_preserved)
        self.assertEqual(len(s1.diff.added_nodes), 2)
        self.assertEqual(len(s1.diff.modified_nodes), 0)
        self.assertEqual(len(s1.diff.removed_nodes), 0)

        # Idempotency check
        s1_dup = splice_reflex(s1.graph, FAULT_SFP_WEDGE)
        self.assertEqual(len(s1_dup.added_node_ids), 0)

    def test_full_gauntlet_v0_to_v3_zero_regression(self) -> None:
        tb = build_default_taskboard()
        eng = PhysicsEngine("mujoco")
        with tempfile.TemporaryDirectory() as tmp:
            rep = run_full_gauntlet(tb, eng, out_dir=tmp)
            self.assertTrue(rep["all_gates_passed"])
            self.assertEqual(rep["nominal_regression_pct"], 0.0)
            self.assertEqual(rep["v0_nominal_pct"], 100.0)
            self.assertEqual(rep["v3_nominal_pct"], 100.0)
            self.assertLessEqual(rep["v0_perturbed_pct"], 20.0)
            self.assertGreaterEqual(rep["v3_perturbed_pct"], 93.0)
            self.assertEqual(rep["cloud_credits_used"], 0)
            self.assertTrue((Path(tmp) / "graph_v3.json").exists())
            self.assertTrue((Path(tmp) / "gauntlet_report.json").exists())

            # Explicitly verify regression gate on v0 vs v3
            g0 = PolicyGraph.load(Path(tmp) / "graph_v0.json")
            g3 = PolicyGraph.load(Path(tmp) / "graph_v3.json")
            gate = run_regression_gate(g0, g3, tb, eng)
            self.assertTrue(gate.gate_passed)
            self.assertEqual(gate.nominal_regression_pct, 0.0)
            self.assertTrue(diff_graphs(g0, g3).nominal_path_preserved)

            eval_v3 = evaluate_policy(g3, tb, eng, perturbation="nominal")
            self.assertEqual(eval_v3.nominal_pass_rate_pct, 100.0)


class TestDriversCLIAndWebapp(unittest.TestCase):
    """Validate hardware safety YAML compiler, <450-token CLI, and offline web dashboard."""

    def test_hardware_yaml_compiler_and_envelope(self) -> None:
        g0 = build_baseline_v0_graph()
        g3 = splice_reflex(
            g0,
            [
                FAULT_LOW_FRICTION_SLIP,
                FAULT_SFP_WEDGE,
                FAULT_SC_KEY_MISMATCH,
                FAULT_NEIGHBOR_COLLISION,
            ],
            next_version="v3",
        ).graph
        self.assertEqual(hardware.check_hardware_envelope(g3), [])
        yaml_str = hardware.compile_rebot_yaml(g3, "bay2_sfp")
        self.assertIn("table_z_floor_mm: 22.0", yaml_str)
        self.assertIn("CompliantLeadInWiggle", yaml_str)
        self.assertIn("VerticalClearanceDropIn", yaml_str)

        with tempfile.TemporaryDirectory() as tmp:
            blocked = hardware.deploy_policy(graph=g3, bay_id="bay2_sfp", confirm=False, out_dir=tmp)
            self.assertEqual(blocked["status"], "blocked")
            ok = hardware.deploy_policy(graph=g3, bay_id="bay2_sfp", confirm=True, out_dir=tmp)
            self.assertEqual(ok["status"], "ok")
            self.assertTrue(Path(ok["metrics"]["yaml_path"]).exists())

    def test_all_cli_subcommands_stay_under_450_tokens(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            def invoke(*argv: str) -> tuple[int, dict]:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = cli_main(list(argv))
                text = buf.getvalue()
                est_tokens = len(text) / 4.0
                self.assertLess(est_tokens, 450.0, f"{argv[0]} exceeded 450 tokens: {est_tokens}")
                return rc, json.loads(text)

            self.assertEqual(invoke("status", "--mode", "sim")[0], 0)
            self.assertEqual(invoke("scene-init", "--mode", "sim", "--out-dir", tmp)[0], 0)
            self.assertEqual(invoke("list-skills")[0], 0)
            g0 = str(Path(tmp) / "graph_v0.json")
            self.assertEqual(invoke("validate-graph", "--graph", g0)[0], 0)
            self.assertEqual(invoke("eval-sim", "--graph", g0)[0], 0)
            cal = str(Path(tmp) / "cal.json")
            self.assertEqual(invoke("calibrate-residual", "--graph", g0, "--perturbation", "p1", "--out", cal)[0], 0)
            g1 = str(Path(tmp) / "graph_v1.json")
            self.assertEqual(invoke("splice-reflex", "--graph", g0, "--calibration", cal, "--out", g1)[0], 0)
            self.assertEqual(invoke("run-gauntlet", "--out-dir", tmp)[0], 0)
            g3 = str(Path(tmp) / "graph_v3.json")
            self.assertEqual(invoke("deploy", "--graph", g3, "--mode", "sim", "--out-dir", tmp)[0], 0)
            rc_blk, blk = invoke("deploy", "--graph", g3, "--mode", "hardware", "--out-dir", tmp)
            self.assertEqual(rc_blk, 2)
            self.assertEqual(blk["status"], "blocked")
            self.assertEqual(invoke("deploy", "--graph", g3, "--mode", "hardware", "--confirm", "--out-dir", tmp)[0], 0)
            dash = str(Path(tmp) / "dash.html")
            self.assertEqual(invoke("serve", "--state-dir", tmp, "--export-html", dash)[0], 0)

    def test_obsidian_webapp_html_offline_and_themed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = load_or_generate_state(tmp)
            html = render_dashboard_html(state)
            self.assertNotIn("http://", html)
            self.assertNotIn("https://", html)
            self.assertIn("#050505", html)
            self.assertIn("#52a65a", html)
            self.assertIn("Before vs. After ReflexGraph DAG Diff", html)
            self.assertIn("3&times;SFP + 3&times;SC Taskboard Heatmap", html)
            self.assertIn("Co-Resident 96 GB VRAM Telemetry", html)


if __name__ == "__main__":
    unittest.main()
