# Examples

## Example 1: Full `v0 → v3` 3-Perturbation Gauntlet (`--mode sim`)

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
pixi run reflexgraph run-gauntlet --engine mujoco --out-dir outputs
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
pixi run reflexgraph run-gauntlet --engine mujoco --out-dir outputs
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
pixi run reflexgraph run-gauntlet --engine mujoco --out-dir outputs
```
:::

::::

Actual compact JSON response (`~169` tokens):

```json
{
  "project": "reflexgraph",
  "command": "run-gauntlet",
  "mode": "sim",
  "status": "ok",
  "summary": "Gauntlet v0->v3 complete: perturbed 16.7% -> 94.4%, Bay 1 nominal regression 0.0%.",
  "metrics": {
    "engine": "mujoco",
    "perturbed_curve_pct": {
      "v0": 16.7,
      "v1": 41.7,
      "v2": 66.7,
      "v3": 94.4
    },
    "bay1_nominal_pct": 100.0,
    "nominal_regression_pct": 0.0,
    "all_gates_passed": true,
    "spliced_reflexes": 4,
    "vram_used_gb": 32.7,
    "vram_total_gb": 96.0,
    "elapsed_ms": 3.4,
    "report_path": "outputs/gauntlet_report.json",
    "cloud_credits_used": 0
  }
}
```

## Example 2: Online Residual Calibration & Surgical Splice (Bay 2 SFP)

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
pixi run reflexgraph calibrate-residual --graph outputs/graph_v0.json --perturbation p1 --out outputs/cal_p1.json
pixi run reflexgraph splice-reflex --graph outputs/graph_v0.json --calibration outputs/cal_p1.json --out outputs/graph_v1.json
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
pixi run reflexgraph calibrate-residual --graph outputs/graph_v0.json --perturbation p1 --out outputs/cal_p1.json
pixi run reflexgraph splice-reflex --graph outputs/graph_v0.json --calibration outputs/cal_p1.json --out outputs/graph_v1.json
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
pixi run reflexgraph calibrate-residual --graph outputs\graph_v0.json --perturbation p1 --out outputs\cal_p1.json
pixi run reflexgraph splice-reflex --graph outputs\graph_v0.json --calibration outputs\cal_p1.json --out outputs\graph_v1.json
```
:::

::::

Measured `calibrate-residual` output (`~184` tokens):

```json
{
  "project": "reflexgraph",
  "command": "calibrate-residual",
  "mode": "sim",
  "status": "ok",
  "summary": "Calibrated bay2_sfp (low_friction_slip): sim match 0.98, recommend ['low_friction_slip', 'sfp_cage_lip_wedge'].",
  "metrics": {
    "bay_id": "bay2_sfp",
    "primary_fault": "low_friction_slip",
    "recommended_faults": ["low_friction_slip", "sfp_cage_lip_wedge"],
    "friction_mu": 0.167,
    "pose_offset_mm": [0.85, -0.45],
    "yaw_err_deg": 2.9,
    "key_rot_deg": 0.0,
    "occupied_neighbors": 0,
    "reproduced_in_sim": true,
    "sim_match_score": 0.9769,
    "evals": 122,
    "saved_path": "outputs/cal_p1.json"
  }
}
```

## Example 3: Guarded Hardware Deployment (`--mode hardware`)

Without `--confirm`, ReflexGraph exits with code `2` and `"status": "blocked"`. With `--confirm`, it validates the Seeed Studio reBot Arm envelope (`table_z_floor_mm = 22.0`, `max_joint_torque_nm = 2.2`, `max_axial_force_n = 15.0`) and emits `outputs/deploy_rebot_v3_bay2_sfp.yaml`:

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
# Blocked cleanly (exit code 2):
pixi run reflexgraph deploy --graph outputs/graph_v3.json --bay bay2_sfp --mode hardware

# Guarded ROS2 YAML compile + live dispatch when REBOT_ARM_HOST is reachable:
pixi run reflexgraph deploy --graph outputs/graph_v3.json --bay bay2_sfp --mode hardware --confirm
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
# Blocked cleanly (exit code 2):
pixi run reflexgraph deploy --graph outputs/graph_v3.json --bay bay2_sfp --mode hardware

# Guarded ROS2 YAML compile + live dispatch when REBOT_ARM_HOST is reachable:
pixi run reflexgraph deploy --graph outputs/graph_v3.json --bay bay2_sfp --mode hardware --confirm
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
# Blocked cleanly (exit code 2):
pixi run reflexgraph deploy --graph outputs\graph_v3.json --bay bay2_sfp --mode hardware

# Guarded ROS2 YAML compile + live dispatch when REBOT_ARM_HOST is reachable:
pixi run reflexgraph deploy --graph outputs\graph_v3.json --bay bay2_sfp --mode hardware --confirm
```
:::

::::
