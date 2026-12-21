#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${OUT_DIR:-$ROOT_DIR/outputs}"
PYTHON_BIN="${PYTHON_BIN:-$ROOT_DIR/.venv/bin/python}"
if [ ! -x "$PYTHON_BIN" ]; then
  PYTHON_BIN="python3"
fi

run_rg() {
  PYTHONPATH="$ROOT_DIR/src" "$PYTHON_BIN" -m reflexgraph.cli "$@"
}

echo "==> 1. Checking readiness & 96 GB VRAM telemetry (--mode sim)"
run_rg status --mode sim --engine mujoco

echo "==> 2. Initializing 3xSFP+3xSC ZED X Nano taskboard scene & v0 PolicyGraph"
run_rg scene-init --mode sim --out-dir "$OUT_DIR"

echo "==> 3. Listing nominal & surgical reflex skill primitives"
run_rg list-skills

echo "==> 4. Validating baseline v0 DAG acyclicity & workspace safety bounds"
run_rg validate-graph --graph "$OUT_DIR/graph_v0.json"

echo "==> 5. Evaluating baseline v0 across nominal + 3-perturbation gauntlet"
run_rg eval-sim --graph "$OUT_DIR/graph_v0.json" --engine mujoco

echo "==> 6. Calibrating Real->Sim residual for Perturbation 1 (Bay 2 SFP wedge + slip)"
run_rg calibrate-residual --graph "$OUT_DIR/graph_v0.json" --perturbation p1 --out "$OUT_DIR/cal_p1.json"

echo "==> 7. Surgically splicing P1 reflex onto failing node & checking 0% nominal regression"
run_rg splice-reflex --graph "$OUT_DIR/graph_v0.json" --calibration "$OUT_DIR/cal_p1.json" --out "$OUT_DIR/graph_v1_smoke.json"

echo "==> 8. Running full 3-perturbation gauntlet (v0 -> v3) + DAG Diff + Zero-Regression Gate"
run_rg run-gauntlet --engine mujoco --out-dir "$OUT_DIR"

echo "==> 9. Deploying validated v3 graph in --mode sim"
run_rg deploy --graph "$OUT_DIR/graph_v3.json" --bay bay2_sfp --mode sim --out-dir "$OUT_DIR"

echo "==> 10. Verifying hardware safety gate BLOCKS --mode hardware without --confirm"
if run_rg deploy --graph "$OUT_DIR/graph_v3.json" --bay bay2_sfp --mode hardware --out-dir "$OUT_DIR"; then
  echo "ERROR: expected safety gate to block unconfirmed hardware deploy" >&2
  exit 1
fi

echo "==> 11. Verifying guarded hardware ROS2 YAML compilation WITH --confirm"
run_rg deploy --graph "$OUT_DIR/graph_v3.json" --bay bay2_sfp --mode hardware --confirm --out-dir "$OUT_DIR"

echo "==> 12. Exporting offline Obsidian DAG Diff & Taskboard HTML dashboard"
run_rg serve --state-dir "$OUT_DIR" --export-html "$OUT_DIR/dashboard.html"

echo "All ReflexGraph smoke tests passed (0 cloud credits)."
