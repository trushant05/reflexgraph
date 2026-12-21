# Architecture

## System Dataflow

```{mermaid}
flowchart TD
    PPLX[Perplexity Portable Computer<br/>PPLX 27B Local] --> SKILL[skills/reflexgraph/SKILL.md]
    SKILL -->|"compact JSON <450 tok"| CLI[reflexgraph CLI<br/>src/reflexgraph/cli.py]
    CLI --> CORE[Core Orchestrator<br/>src/reflexgraph/core.py]

    CORE --> IR[ReflexGraph IR & Diff<br/>src/reflexgraph/graph_ir.py]
    CORE --> TB[3xSFP + 3xSC Taskboard<br/>src/reflexgraph/taskboard.py]
    CORE --> CAL[Residual Calibrator<br/>src/reflexgraph/residuals.py]
    CORE --> SPLICE[Surgical Reflex Splicer<br/>src/reflexgraph/splicer.py]
    CORE --> GATE[Zero-Regression Gate<br/>src/reflexgraph/regression.py]

    CAL --> ENG[Pluggable Physics Engine<br/>src/reflexgraph/sim_engine.py]
    GATE --> ENG
    ENG -->|"--engine mujoco"| MJ[Calibrated Contact Solver]
    ENG -->|"--engine bart"| BART[Upstream BART / RoboSim Bridge]

    CORE -->|"--mode sim"| SIM[ZED Replay Driver<br/>drivers/sim.py]
    CORE -->|"--mode hardware --confirm"| HW[reBot Arm + Orin ZED Driver<br/>drivers/hardware.py]
    CORE --> WEB[Obsidian DAG Diff Web UI<br/>src/reflexgraph/webapp.py :8081]
```

## Surgical Reflex Splicing Topology (`v0 → v3`)

All six nominal spine nodes (`n0_pregrasp → n5_release_verify`) remain untouched across every version. Fault edges branch ONLY on measured physical failure triggers and rejoin cleanly without introducing cycles:

```{mermaid}
flowchart LR
    N0[n0_pregrasp<br/>MoveToPregrasp] --> N1[n1_grasp<br/>CloseGripper]
    N1 --> N2[n2_lift<br/>LiftClear]
    N2 --> N3[n3_approach<br/>MoveAboveBay]
    N3 --> N4[n4_insert<br/>LinearInsert]
    N4 --> N5[n5_release_verify<br/>ReleaseAndVerify]

    N1 -->|"on_fault: low_friction_slip"| RX1[rx_force_ramp_regrasp<br/>ForceRampRegrasp]
    RX1 -->|"on_recovery_ok"| N2

    N3 -->|"on_fault: neighbor_corridor_collision"| RX4[rx_vertical_dropin<br/>VerticalClearanceDropIn]
    RX4 -->|"on_recovery_ok"| N4

    N4 -->|"on_fault: sfp_cage_lip_wedge"| RX2[rx_sfp_leadin_wiggle<br/>CompliantLeadInWiggle]
    RX2 -->|"on_recovery_ok"| N5

    N4 -->|"on_fault: sc_key_mismatch"| RX3[rx_sc_key_align<br/>KeyAlignRotateAndSeat]
    RX3 -->|"on_recovery_ok"| N5
```

## Module Responsibilities

| Component | Path | Responsibility |
| :--- | :--- | :--- |
| **ReflexGraph IR** | `src/reflexgraph/graph_ir.py` | Versioned typed `PolicyGraph` DAG, JSON/BART serialization, cycle & safety bounds validation, structural `diff_graphs`. |
| **Optics Taskboard** | `src/reflexgraph/taskboard.py` | Exact MSA SFP (`13.9 × 9.2 mm`) & keyed SC (`9.4 × 9.4 mm`) geometry across Bay 1 Nominal, Bay 2 Tight-Fit, Bay 3 Crowded (`4 mm` pitch). |
| **Physics Engine** | `src/reflexgraph/sim_engine.py` | Deterministic contact/slip/corridor/keyway solver (`--engine mujoco`), upstream BART adapter (`--engine bart`), and live `nvidia-smi` 96 GB VRAM probe. |
| **Residual Calibrator** | `src/reflexgraph/residuals.py` | MAP inverse solver estimating `(friction_mu, pose_offset_mm, yaw_err_deg, key_rot_deg, occupied_neighbor_bboxes)` from ZED + torque failure traces. |
| **Surgical Splicer** | `src/reflexgraph/splicer.py` | Grafts minimal reflex branches onto failing nodes while guaranteeing `nominal_path_preserved = True` and DAG acyclicity. |
| **Zero-Regression Gate** | `src/reflexgraph/regression.py` | 48-trial gauntlet (12 nominal Bay 1 lock + 36 perturbed P1/P2/P3 trials) verifying strict gain with `0.0%` nominal regression. |
| **Sim Driver** | `src/reflexgraph/drivers/sim.py` | Zero-hardware ZED X Nano replay driver backed by `assets/sample_zed_taskboard_scene.json`. |
| **Hardware Driver** | `src/reflexgraph/drivers/hardware.py` | Guarded Seeed Studio reBot Arm (`rebotArm_ctrl` / ROS2 YAML bridge with `22 mm` Z-floor & torque caps) + Jetson Orin AGX ZED LAN capture. |
| **Compact JSON CLI** | `src/reflexgraph/cli.py` | 10-command CLI emitting `<450`-token deterministic JSON payloads tuned for `PPLX 27B`. |
| **Obsidian Web UI** | `src/reflexgraph/webapp.py` | Zero-CDN stdlib HTTP dashboard (`:8081`) displaying interactive DAG Diff SVG, bay heatmap, VRAM gauge, and `v0 → v3` chart. |
| **Agent Skill** | `skills/reflexgraph/SKILL.md` | Idiomatic Perplexity Portable Computer instructions enforcing local execution and `--confirm` safety gating. |
