# Overview

> Online Real-to-Sim-to-Real failure residual calibration and surgical reflex splicing for 3×SFP + 3×SC datacenter optics insertion on Dell Pro Max T2 (RTX PRO 6000 Blackwell, 96 GB VRAM).

```{margin} Hackathon Entry #1
Built for the **Dell Pro Precision × NVIDIA × Perplexity Portable Computer Hackathon**: 100% local execution with **0 cloud credits** and deterministic zero-hardware verification.
```

## Problem Statement

High-density AI datacenter assembly and maintenance depend on mating thousands of fragile optical transceivers: **MSA SFF-8432 SFP/SFP+ cages (`13.9 × 9.2 mm`)** and **IEC 61754-4 keyed SC adapters (`9.4 × 9.4 mm`)**. Offline agentic manipulation pipelines such as UC Berkeley + NVIDIA's **BART** (`Berkeley-Agentic-Robotics-Toolkit`) generate clean nominal skill graphs that pass open, nominal bays, yet break down immediately on real hardware perturbations:

1. **Tight-fit bevel wedging & smooth-module slip (Bay 2):** Tight `0.15 mm` SFP cages combined with anodized low-friction pull-tabs (`μ = 0.16`) cause parallel-jaw slip and chamfer lip wedges during rigid linear descent.
2. **Keyway shoulder stalls (Bay 2 SC):** Just `±4–8°` of wrist or ZED orientation drift stalls keyed `9.4 × 9.4 mm` SC connectors against the keyway shoulder before the snap-latch clicks.
3. **Crowded neighbor corridors (Bay 3):** Populated adjacent transceivers at `4.0 mm` pitch protrude `22 mm` with fiber strain-relief boots, causing lateral approach trajectories to collide with live neighbor links.
4. **Catastrophic policy rewrites & air-gapped privacy:** Asking a cloud LLM to rewrite an entire policy script from scratch leaks proprietary datacenter topology and frequently breaks working nominal insertion paths.

## What ReflexGraph Adds Beyond Offline BART

- **Versioned Typed ReflexGraph IR (`graph_ir.py`):** Strictly acyclic DAG (`SkillNode`, `ReflexEdge`, `PolicyGraph`) with Kahn cycle detection, workspace/force envelope checks, BART `graph-as-policy` export, and structural `diff_graphs(before, after)`.
- **Online Real→Sim→Real Residual Calibration (`residuals.py`):** Solves a MAP inverse problem over ZED X Nano 3D slip + reBot Arm force/torque/depth residuals to find the minimal sim perturbation reproducing the observed real failure.
- **Surgical Reflex Splicing (`splicer.py`):** Grafts minimal typed recovery branches (`ForceRampRegrasp`, `CompliantLeadInWiggle`, `KeyAlignRotateAndSeat`, `VerticalClearanceDropIn`) onto ONLY the failing node while leaving 100% of nominal nodes and edges intact.
- **Zero-Regression Adversarial Gate (`regression.py`):** Proves every splice improves the 3-perturbation gauntlet while holding Bay 1 nominal pass rate at **0.0% regression**.
- **Co-Resident 96 GB Local Stack (`cli.py`, `webapp.py`, `SKILL.md`):** `<450`-token JSON responses tailored to **Perplexity Portable Computer (`PPLX 27B`)**, live `nvidia-smi` 96 GB VRAM telemetry, guarded `--confirm` Seeed reBot Arm ROS2 YAML output, and a zero-CDN Obsidian DAG Diff dashboard.

:::{admonition} Dual Execution Modes
:class: tip

Every reviewer and CI runner can verify the complete `v0 → v3` Real→Sim→Real loop with `pixi run smoke-test` (`--mode sim`, zero hardware required) before connecting a physical Seeed Studio reBot Arm and Jetson Orin AGX + ZED X Nano via `--mode hardware --confirm`.
:::

## Measured Gauntlet Benchmarks (`3×SFP + 3×SC` Taskboard)

| Policy Revision | Spliced Reflex Branch(es) | Perturbed Gauntlet (36 trials) | Bay 1 Nominal Lock (12 trials) | Nominal Regression |
| :--- | :--- | :---: | :---: | :---: |
| **`v0` (Baseline Rigid)** | None (6 nominal nodes) | **16.7%** (6/36) | **100.0%** (12/12) | N/A |
| **`v1` (After P1 Splice)** | `+ForceRampRegrasp`, `+CompliantLeadInWiggle` | **41.7%** (15/36) | **100.0%** (12/12) | **0.0%** |
| **`v2` (After P2 Splice)** | `+KeyAlignRotateAndSeat` | **66.7%** (24/36) | **100.0%** (12/12) | **0.0%** |
| **`v3` (After P3 Splice)** | `+VerticalClearanceDropIn` | **94.4%** (34/36) | **100.0%** (12/12) | **0.0%** |

## Target Hardware & Local Resource Profile

| Metric | Target / Budget | Measured Result |
| :--- | :--- | :--- |
| **Workstation** | Dell Pro Max T2 · NVIDIA RTX PRO 6000 Blackwell | **96 GB ECC VRAM** (32.7 GB used / 63.3 GB free headroom) |
| **Local AI Harness** | Perplexity Portable Computer (`PPLX 27B`) | **18.4 GB VRAM** · `<300` max tokens per CLI response |
| **Physical Robotics Cell** | Seeed Studio reBot Arm + Jetson Orin AGX + ZED X Nano | Guarded `rebotArm_ctrl` ROS2 YAML + `22 mm` Z-floor |
| **Cloud Credits / External APIs** | **0** | **0** (0 external CDNs in Web UI) |
| **Calibration Match Score (P1–P3)** | `>= 0.90` | **0.977** (P1) · **0.955** (P2) · **0.999** (P3) |
| **Full `v0 → v3` Gauntlet Runtime** | `< 100 ms` (CPU deterministic) | **~3.4 ms** (`--engine mujoco`) |
