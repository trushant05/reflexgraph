# ReflexGraph — One-Page Hackathon Brief

- **Repository:** https://github.com/trushant05/reflexgraph
- **Documentation:** https://trushant05.github.io/reflexgraph/
- **Target Workstation:** Dell Pro Max T2 — **NVIDIA RTX PRO 6000 Blackwell (96 GB ECC VRAM)**
- **Local AI Harness:** **Perplexity Portable Computer (`PPLX 27B`)** running 100% locally (`skills/reflexgraph/SKILL.md`)
- **Physical Robotics Cell:** **Seeed Studio reBot Arm** + **NVIDIA Jetson Orin AGX with ZED X Nano** + 3D-printed `180 × 120 × 28 mm` **3×SFP + 3×SC Datacenter Optics Taskboard**
- **Off-Device Execution:** None (**100% local · 0 cloud credits · 0 external CDNs**)

---

## 1. What It Does

**ReflexGraph** is an online **Real→Sim→Real policy-repair engine** that watches optical transceiver insertion failures on a compact **3×SFP (`13.9 × 9.2 mm`) + 3×SC (`9.4 × 9.4 mm` keyed)** datacenter taskboard, infers the minimal physical simulation perturbation reproducing each real failure, and **surgically splices** typed recovery reflex branches onto ONLY the failing node of a versioned policy DAG—proving **+77.7 pp** perturbed gauntlet improvement (**16.7% → 94.4%**) with **0.0% nominal Bay 1 regression** before compiling a safety-gated `rebotArm_ctrl` ROS2 YAML plan for the Seeed Studio reBot Arm.

---

## 2. The Problem It Solves & Who It's For

- **Target Users:** AI datacenter automation engineers, optical hardware test-bench technicians, and manipulation researchers deploying robotic arms on tight-tolerance switch faceplates.
- **Pain Point:** Offline agentic toolkits such as UC Berkeley + NVIDIA's **BART** (`Berkeley-Agentic-Robotics-Toolkit`) produce clean nominal skill graphs that succeed in open nominal bays (`0.40 mm` clearance), yet fail catastrophically when tolerances tighten (`0.15 mm` Bay 2 SFP bevel wedges), smooth anodized modules slip (`μ = 0.16`), keyed SC connectors drift `±5–8°`, or adjacent `4 mm` pitch bays hold live protruding fiber boots. Blindly regenerating an entire policy script with an LLM causes regressions on working bays.
- **Why 100% Local on Dell RTX PRO 6000 Matters:** Datacenter rack layouts, hardware CAD, and live switch-port telemetry are strictly air-gapped. With **96 GB ECC VRAM** on the Dell Pro Max T2, `PPLX 27B` (18.4 GB), physics simulation (11.2 GB), and ZED X Nano perception (3.1 GB) run co-resident with **63.3 GB headroom** and zero cloud round-trip latency or data egress.

---

## 3. Technical Overview

1. **Versioned ReflexGraph IR (`graph_ir.py`):** Strictly acyclic typed `PolicyGraph` DAG (`SkillNode`, `ReflexEdge`), Kahn cycle rejection, workspace/force/Z-floor envelope verification, upstream BART `graph-as-policy` export, and structural `diff_graphs(before, after)`.
2. **3×SFP + 3×SC Taskboard & Pluggable Physics (`taskboard.py`, `sim_engine.py`):** Exact MSA SFF-8432 SFP and IEC 61754-4 keyed SC contact mechanics with `--engine mujoco` (deterministic, zero CUDA compile errors on any judge laptop) and `--engine bart` (upstream BART/RoboSimStudio bridge) plus live `nvidia-smi` 96 GB VRAM telemetry.
3. **MAP Residual Calibrator (`residuals.py`):** Minimizes weighted discrepancy between simulated and observed ZED X Nano 3D slip + reBot Arm axial/lateral force + early Z-contact depth to recover minimal `(friction_mu, pose_offset_mm, yaw_err_deg, key_rot_deg, occupied_neighbor_bboxes)` with **95.5%–99.9%** sim match—including masked coupled faults (P1 slip + bevel wedge).
4. **Surgical Reflex Splicer & Zero-Regression Gate (`splicer.py`, `regression.py`):** Grafts 4 typed reflexes (`ForceRampRegrasp`, `CompliantLeadInWiggle`, `KeyAlignRotateAndSeat`, `VerticalClearanceDropIn`) onto failing nodes only while enforcing `nominal_path_preserved = True` and `0.0%` Bay 1 regression.
5. **Agent-Ready CLI, Guarded Hardware Driver & Offline Web UI (`cli.py`, `drivers/`, `webapp.py`):** 10 CLI subcommands returning `<450`-token JSON (`75–293` tokens measured), mandatory `--confirm` + `22 mm` Z-floor / `2.2 N·m` torque envelope on `rebotArm_ctrl`, and a zero-CDN Obsidian DAG Diff SVG & Bay Heatmap dashboard on `:8081`.

---

## 4. Measured Results

| Metric | Baseline (`v0` Rigid) | ReflexGraph (`v3` Spliced) | Notes |
| :--- | :---: | :---: | :--- |
| **Perturbed 3-Bay Gauntlet (36 trials)** | **16.7%** (6/36) | **94.4%** (34/36) | `v0 16.7% → v1 41.7% → v2 66.7% → v3 94.4%` (`+77.7 pp`) |
| **Bay 1 Nominal Lock (12 trials)** | **100.0%** (12/12) | **100.0%** (12/12) | **0.0% nominal regression** (`0` nominal nodes modified) |
| **Residual Calibration Match (P1 / P2 / P3)** | — | **97.7% / 95.5% / 99.9%** | MAP solver reproduces real failure traces in sim |
| **Co-Resident RTX PRO 6000 VRAM** | — | **32.7 / 96.0 GB** | `PPLX 27B` 18.4 GB + Sim 11.2 GB + ZED 3.1 GB (**63.3 GB free**) |
| **CLI Payload Footprint / Gauntlet Time** | — | **75–293 tokens / 3.4 ms** | Strictly `<450` tokens per call; 16/16 unit tests passing |
| **Cloud Credits / External APIs / CDNs** | — | **0 / 0 / 0** | Reproducible anywhere via `pixi run smoke-test` |
