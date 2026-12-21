# Quickstart

## 1. Zero-Hardware 3-Perturbation Gauntlet (`--mode sim`)

Run the complete `v0 → v3` Real→Sim→Real calibration, surgical reflex splicing, zero-regression check, and safety-gate verification without connecting any physical hardware:

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
bash scripts/smoke_test.sh

# Or run individual commands via Pixi
pixi run reflexgraph status --mode sim --engine mujoco
pixi run reflexgraph run-gauntlet --engine mujoco --out-dir outputs
pixi run reflexgraph serve --host 0.0.0.0 --port 8081 --state-dir outputs
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
bash scripts/smoke_test.sh

# Or run individual commands via Pixi
pixi run reflexgraph status --mode sim --engine mujoco
pixi run reflexgraph run-gauntlet --engine mujoco --out-dir outputs
pixi run reflexgraph serve --host 0.0.0.0 --port 8081 --state-dir outputs
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
pixi run reflexgraph status --mode sim --engine mujoco
pixi run reflexgraph run-gauntlet --engine mujoco --out-dir outputs
pixi run reflexgraph serve --host 0.0.0.0 --port 8081 --state-dir outputs
```
:::

::::

Open `http://localhost:8081` to inspect the live **Before vs. After ReflexGraph DAG Diff SVG**, the **3×SFP + 3×SC Taskboard Heatmap**, the **96 GB Co-Resident VRAM Gauge**, and the **`v0 → v3` Pass-Rate Progression Chart**.

## 2. Step-by-Step Interactive Policy Repair

Reproduce what `PPLX 27B` executes automatically during an online failure:

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
pixi run reflexgraph scene-init --mode sim --out-dir outputs
pixi run reflexgraph eval-sim --graph outputs/graph_v0.json --engine mujoco
pixi run reflexgraph calibrate-residual --graph outputs/graph_v0.json --perturbation p1 --out outputs/cal_p1.json
pixi run reflexgraph splice-reflex --graph outputs/graph_v0.json --calibration outputs/cal_p1.json --out outputs/graph_v1.json
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
pixi run reflexgraph scene-init --mode sim --out-dir outputs
pixi run reflexgraph eval-sim --graph outputs/graph_v0.json --engine mujoco
pixi run reflexgraph calibrate-residual --graph outputs/graph_v0.json --perturbation p1 --out outputs/cal_p1.json
pixi run reflexgraph splice-reflex --graph outputs/graph_v0.json --calibration outputs/cal_p1.json --out outputs/graph_v1.json
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
pixi run reflexgraph scene-init --mode sim --out-dir outputs
pixi run reflexgraph eval-sim --graph outputs\graph_v0.json --engine mujoco
pixi run reflexgraph calibrate-residual --graph outputs\graph_v0.json --perturbation p1 --out outputs\cal_p1.json
pixi run reflexgraph splice-reflex --graph outputs\graph_v0.json --calibration outputs\cal_p1.json --out outputs\graph_v1.json
```
:::

::::

## 3. Guarded Seeed Studio reBot Arm Deployment (`--mode hardware`)

Copy `.env.example` to `.env`, configure `REBOT_ARM_HOST` and `ORIN_ZED_URL` on your local LAN, verify read-only status, and pass `--confirm` only after reviewing the verified DAG diff and safety envelope (`table_z_floor_mm = 22.0`, `max_joint_torque_nm = 2.2`, `max_axial_force_n = 15.0`):

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
cp .env.example .env
# Edit .env with REBOT_ARM_HOST and ORIN_ZED_URL
pixi run reflexgraph status --mode hardware
pixi run reflexgraph deploy --graph outputs/graph_v3.json --bay bay2_sfp --mode hardware --confirm
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
cp .env.example .env
# Edit .env with REBOT_ARM_HOST and ORIN_ZED_URL
pixi run reflexgraph status --mode hardware
pixi run reflexgraph deploy --graph outputs/graph_v3.json --bay bay2_sfp --mode hardware --confirm
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
Copy-Item .env.example .env
# Edit .env with REBOT_ARM_HOST and ORIN_ZED_URL
pixi run reflexgraph status --mode hardware
pixi run reflexgraph deploy --graph outputs\graph_v3.json --bay bay2_sfp --mode hardware --confirm
```
:::

::::

## 4. Driving ReflexGraph With Perplexity Portable Computer (`PPLX 27B`)

Load `skills/reflexgraph/SKILL.md` into Perplexity Portable Computer on your Dell Pro Max T2 workstation. Every subcommand returns deterministic JSON under **450 tokens**, allowing `PPLX 27B` to iterate across multiple calibration and splice cycles locally with **0 cloud credits**.
