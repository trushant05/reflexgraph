---
name: reflexgraph
description: Online Real-to-Sim-to-Real failure residual calibration and surgical reflex splicing for 3xSFP + 3xSC datacenter optics insertion on Dell Pro Max T2 RTX PRO 6000 (100% local, 0 cloud credits).
---

# ReflexGraph: Perplexity Portable Computer (`PPLX 27B`) Skill

## Mission

Drive the **ReflexGraph** online Real-to-Sim-to-Real policy repair loop 100% locally on the **Dell Pro Max T2 (NVIDIA RTX PRO 6000 Blackwell, 96 GB ECC VRAM)** with **0 cloud credits** and **0 external APIs**. Every CLI invocation emits compact, deterministic JSON (`<450` tokens) tailored to `PPLX 27B`'s context window.

Target hardware cell:
- **Workstation:** Dell Pro Max T2 (`PPLX 27B` + local MuJoCo/BART physics sim co-resident in 96 GB VRAM)
- **Robot Arm:** Seeed Studio **reBot Arm** (`rebotArm_ctrl` / ROS2 YAML bridge, `B601-DM` / `B601-RS`)
- **Vision Node:** **NVIDIA Jetson Orin AGX + Stereolabs ZED X Nano** (or Jetson Thor)
- **Taskboard:** Compact `180 x 120 x 28 mm` 3D-printed **3xSFP (`13.9 x 9.2 mm`) + 3xSC (`9.4 x 9.4 mm` keyed)** Datacenter Optics Taskboard fabricated by Entry #2 (`rapidprototyper`): Bay 1 Nominal `0.40 mm`, Bay 2 Tight-Fit `0.15 mm` + low-friction `mu=0.16`, Bay 3 Crowded `4 mm` pitch neighbor corridor.

---

## Standard Agent Loop (`scene-init -> eval-sim -> calibrate-residual -> splice-reflex -> regression gate -> deploy`)

Run all commands via `pixi run reflexgraph ...` (or `reflexgraph ...` inside an activated `.venv`):

### 1. Inspect Readiness & 96 GB VRAM Co-Residency
```bash
pixi run reflexgraph status --mode sim --engine mujoco
# Or verify physical Seeed reBot Arm & Orin AGX ZED endpoints:
pixi run reflexgraph status --mode hardware --engine mujoco
```
Verify `"status": "ok"`, `"co_resident_ok": true`, and `"cloud_credits_used": 0`.

### 2. Initialize Taskboard Scene & Baseline `v0` PolicyGraph
```bash
# Zero-hardware ZED replay:
pixi run reflexgraph scene-init --mode sim --out-dir outputs

# Live Jetson Orin AGX / ZED X Nano capture:
pixi run reflexgraph scene-init --mode hardware --out-dir outputs
```
Creates `outputs/graph_v0.json` (6-node rigid nominal DAG) from the captured ZED X Nano 3xSFP + 3xSC taskboard scene.

### 3. Inspect Typed Skill & Reflex Catalog
```bash
pixi run reflexgraph list-skills
```
Lists the 6 nominal skills and 4 typed surgical reflexes:
- `ForceRampRegrasp` (`low_friction_slip` on `n1_grasp`)
- `CompliantLeadInWiggle` (`sfp_cage_lip_wedge` on `n4_insert`)
- `KeyAlignRotateAndSeat` (`sc_key_mismatch` on `n4_insert`)
- `VerticalClearanceDropIn` (`neighbor_corridor_collision` on `n3_approach`)

### 4. Validate & Evaluate Current PolicyGraph in Sim
```bash
pixi run reflexgraph validate-graph --graph outputs/graph_v0.json
pixi run reflexgraph eval-sim --graph outputs/graph_v0.json --engine mujoco
```
Confirm baseline Bay 1 nominal passes (`100.0%`) while perturbed bays fail (`~16.7%`). Pass `--engine bart` when dispatching to a local checkout of upstream BART (`graph-as-policy` / `robosimstudio`) on the RTX PRO 6000.

### 5. Calibrate Real-to-Sim Failure Residual
When a physical or replayed failure trace is observed (`p1`, `p2`, `p3`, or a live Orin+reBot trace via `--trace <path.json>`):
```bash
# Replayed benchmark trace:
pixi run reflexgraph calibrate-residual \
  --graph outputs/graph_v0.json \
  --perturbation p1 \
  --out outputs/cal_p1.json

# Live physical failure trace captured from Orin ZED + reBot Arm:
pixi run reflexgraph calibrate-residual \
  --graph outputs/graph_v0.json \
  --trace outputs/live_failure_trace.json \
  --out outputs/cal_live.json
```
Check `"reproduced_in_sim": true`, `"sim_match_score" >= 0.90`, and inspect `"recommended_faults"`.

### 6. Surgically Splice Reflex & Verify Zero-Regression Gate
**NEVER rewrite the entire policy graph blindly.** Splice ONLY the calibrated reflex branch onto the failing node:
```bash
pixi run reflexgraph splice-reflex \
  --graph outputs/graph_v0.json \
  --calibration outputs/cal_p1.json \
  --out outputs/graph_v1.json
```
Verify:
- `"nominal_path_preserved": true`
- `"dag_valid": true`
- `"gate_passed": true`
- `"nominal_regression_pct": 0.0`

### 7. One-Shot 3-Perturbation Gauntlet (`v0 -> v3`) & Live Graph Diff Dashboard
```bash
pixi run reflexgraph run-gauntlet --engine mujoco --out-dir outputs
pixi run reflexgraph serve --host 0.0.0.0 --port 8081 --state-dir outputs
```
Expected progression: Perturbed gauntlet climbs **16.7% -> 41.7% -> 66.7% -> 94.4%** with **0.0% Bay 1 nominal regression**.

### 8. Guarded Deployment to Seeed Studio reBot Arm
First verify in simulation replay:
```bash
pixi run reflexgraph deploy --graph outputs/graph_v3.json --bay bay2_sfp --mode sim
```
Only after showing the operator the verified DAG diff, zero-regression verdict, and safety envelope (`table_z_floor_mm = 22.0`, `max_joint_torque_nm = 2.2`, `max_axial_force_n = 15.0`), testing at slow dry-run speed (`REBOT_SPEED_SCALE=0.25`) when on first bring-up, AND receiving explicit human approval:
```bash
pixi run reflexgraph deploy --graph outputs/graph_v3.json --bay bay2_sfp --mode hardware --confirm
```

---

## Mandatory Safety & Locality Rules

1. **Zero Cloud Credits:** Never call remote LLM APIs, cloud simulators, or external CDNs.
2. **Never Bypass `--confirm`:** `--mode hardware` deployment intentionally returns `"status": "blocked"` (exit code `2`) without `--confirm`. Never add `--confirm` autonomously without explicit operator approval.
3. **Never Modify Nominal Spine Nodes:** Always use `splice-reflex` so nominal Bay 1 behavior stays at `0.0%` regression.
4. **Always Validate Before Deploy:** Run `validate-graph` and the zero-regression gate before compiling or streaming `rebotArm_ctrl` ROS2 YAML.
5. **Never Commit Secrets or Heavy Captures:** Keep `.env`, `recordings/`, `*.mcap`, and `*.svo2` strictly untracked.
