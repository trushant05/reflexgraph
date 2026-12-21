"""Compact JSON CLI for ReflexGraph (<450-token payloads tuned for PPLX 27B)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from reflexgraph.core import (
    check_graph,
    deploy_policy,
    eval_sim,
    execute_workflow,
    get_status,
    init_scene,
    list_skills,
    run_calibrate_residual,
    run_gauntlet,
    run_splice_reflex,
)
from reflexgraph.webapp import load_or_generate_state, render_dashboard_html, serve_dashboard


def build_parser() -> argparse.ArgumentParser:
    """Construct the ReflexGraph CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="reflexgraph",
        description=(
            "Online Real-to-Sim-to-Real failure residual calibration and surgical "
            "reflex splicing for 3xSFP + 3xSC datacenter optics insertion."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # 1. status
    status_p = sub.add_parser("status", help="Inspect driver, engine, and 96 GB VRAM readiness.")
    status_p.add_argument("--mode", choices=("sim", "hardware"), default="sim")
    status_p.add_argument("--engine", choices=("mujoco", "bart"), default="mujoco")

    # 2. scene-init
    scene_p = sub.add_parser("scene-init", help="Initialize 3xSFP+3xSC ZED scene and baseline v0 graph.")
    scene_p.add_argument("--mode", choices=("sim", "hardware"), default="sim")
    scene_p.add_argument("--out-dir", default="outputs")

    # 3. list-skills
    sub.add_parser("list-skills", help="List nominal manipulation skills and surgical reflex recipes.")

    # 4. validate-graph
    val_p = sub.add_parser("validate-graph", help="Validate DAG acyclicity, skills, and workspace bounds.")
    val_p.add_argument("--graph", required=True, help="Path to PolicyGraph JSON file.")

    # 5. eval-sim
    eval_p = sub.add_parser("eval-sim", help="Evaluate a PolicyGraph across taskboard bays in sim.")
    eval_p.add_argument("--graph", required=True, help="Path to PolicyGraph JSON file.")
    eval_p.add_argument("--bay", default="ALL", help="Bay filter (ALL or bay1_sfp..bay3_sc).")
    eval_p.add_argument("--perturbation", choices=("all", "nominal", "p1", "p2", "p3"), default="all")
    eval_p.add_argument("--engine", choices=("mujoco", "bart"), default="mujoco")
    eval_p.add_argument("--trials", type=int, default=None, help="Optional cap on trial count.")

    # 6. calibrate-residual
    cal_p = sub.add_parser("calibrate-residual", help="Infer minimal physical sim perturbation from failure trace.")
    cal_p.add_argument("--graph", default=None, help="PolicyGraph JSON (defaults to v0).")
    cal_p.add_argument("--trace", default=None, help="Custom ObservedFailureTrace JSON path.")
    cal_p.add_argument("--perturbation", choices=("p1", "p2", "p3"), default="p1")
    cal_p.add_argument("--engine", choices=("mujoco", "bart"), default="mujoco")
    cal_p.add_argument("--out", default="outputs/calibration.json", help="Path to save calibration JSON.")

    # 7. splice-reflex
    splice_p = sub.add_parser("splice-reflex", help="Surgically graft a reflex sub-graph onto the failing node.")
    splice_p.add_argument("--graph", required=True, help="Input PolicyGraph JSON path.")
    splice_p.add_argument("--calibration", default=None, help="CalibrationResult JSON path.")
    splice_p.add_argument(
        "--fault",
        default=None,
        help="Comma-separated fault code(s): low_friction_slip,sfp_cage_lip_wedge,sc_key_mismatch,neighbor_corridor_collision",
    )
    splice_p.add_argument("--out", default=None, help="Output spliced PolicyGraph JSON path.")
    splice_p.add_argument("--engine", choices=("mujoco", "bart"), default="mujoco")
    splice_p.add_argument("--no-verify", action="store_true", help="Skip adversarial zero-regression gate.")

    # 8. run-gauntlet
    gauntlet_p = sub.add_parser("run-gauntlet", help="Run full v0->v3 3-perturbation Real->Sim->Real gauntlet.")
    gauntlet_p.add_argument("--engine", choices=("mujoco", "bart"), default="mujoco")
    gauntlet_p.add_argument("--out-dir", default="outputs")

    # 9. deploy
    deploy_p = sub.add_parser("deploy", help="Compile & deploy validated PolicyGraph (--confirm required for hardware).")
    deploy_p.add_argument("--graph", required=True, help="Validated PolicyGraph JSON path.")
    deploy_p.add_argument("--bay", default="bay2_sfp", help="Target bay ID.")
    deploy_p.add_argument("--mode", choices=("sim", "hardware"), default="sim")
    deploy_p.add_argument("--out-dir", default="outputs")
    deploy_p.add_argument(
        "--confirm",
        action="store_true",
        help="Explicit operator confirmation required for --mode hardware.",
    )

    # 10. serve
    serve_p = sub.add_parser("serve", help="Serve the local Obsidian DAG Diff & Taskboard Web UI.")
    serve_p.add_argument("--host", default="0.0.0.0")
    serve_p.add_argument("--port", type=int, default=8081)
    serve_p.add_argument("--state-dir", default="outputs")
    serve_p.add_argument("--engine", choices=("mujoco", "bart"), default="mujoco")
    serve_p.add_argument(
        "--export-html",
        default=None,
        help="Render standalone dashboard HTML to PATH and exit (non-blocking).",
    )

    # Convenience alias `run`
    run_p = sub.add_parser("run", help="Alias for running the default sim gauntlet or hardware probe.")
    run_p.add_argument("--mode", choices=("sim", "hardware"), default="sim")
    run_p.add_argument("--confirm", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint emitting compact, deterministic JSON (<450 tokens)."""
    args = build_parser().parse_args(argv)

    if args.command == "serve":
        if args.export_html:
            state = load_or_generate_state(args.state_dir, engine=args.engine)
            out_file = Path(args.export_html)
            out_file.parent.mkdir(parents=True, exist_ok=True)
            out_file.write_text(render_dashboard_html(state), encoding="utf-8")
            print(
                json.dumps(
                    {
                        "project": "reflexgraph",
                        "command": "serve",
                        "mode": "sim",
                        "status": "ok",
                        "summary": f"Exported offline Obsidian dashboard to {out_file}.",
                        "metrics": {"html_path": str(out_file), "external_cdns": 0},
                    },
                    indent=2,
                )
            )
            return 0
        serve_dashboard(host=args.host, port=args.port, state_dir=args.state_dir, engine=args.engine)
        return 0

    if args.command == "status":
        result = get_status(mode=args.mode, engine=args.engine)
    elif args.command == "scene-init":
        result = init_scene(mode=args.mode, out_dir=args.out_dir)
    elif args.command == "list-skills":
        result = list_skills()
    elif args.command == "validate-graph":
        result = check_graph(args.graph)
    elif args.command == "eval-sim":
        result = eval_sim(
            args.graph,
            bay=args.bay,
            perturbation=args.perturbation,
            engine=args.engine,
            trials=args.trials,
        )
    elif args.command == "calibrate-residual":
        result = run_calibrate_residual(
            graph_path=args.graph,
            trace_path=args.trace,
            perturbation=args.perturbation,
            engine=args.engine,
            out_path=args.out,
        )
    elif args.command == "splice-reflex":
        result = run_splice_reflex(
            args.graph,
            calibration_path=args.calibration,
            fault=args.fault,
            out_path=args.out,
            verify=(not args.no_verify),
            engine=args.engine,
        )
    elif args.command == "run-gauntlet":
        result = run_gauntlet(engine=args.engine, out_dir=args.out_dir)
    elif args.command == "deploy":
        result = deploy_policy(
            args.graph,
            bay_id=args.bay,
            mode=args.mode,
            confirm=args.confirm,
            out_dir=args.out_dir,
        )
    else:
        result = execute_workflow(mode=args.mode, confirm=args.confirm)

    print(json.dumps(result.to_dict(), indent=2))
    return 0 if result.status == "ok" else 2


if __name__ == "__main__":
    raise SystemExit(main())
