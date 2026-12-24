# Implementation Blueprint & Dell Pro Max T2 Build Plan

This page captures the complete engineering specification, BART differentiation, cross-repo mechanical contract, hardware safety matrix, and 7-milestone production build roadmap for **ReflexGraph** on a **Dell Pro Max T2 (NVIDIA RTX PRO 6000 Blackwell, 96 GB ECC VRAM)** (mirrored for coding agents in root `AGENTS.md`).

## Connected Hackathon Trilogy (100% Standalone Repos)

| Entry | Repository | Dell Workstation & Local Model | Role in Closed-Loop Story |
| :--- | :--- | :--- | :--- |
| **1 (This Repo)** | [ReflexGraph](https://github.com/trushant05/reflexgraph) | **Dell Pro Max T2** · RTX PRO 6000 (96 GB) · `PPLX 27B` | Solves 3×SFP + 3×SC datacenter optics insertion via online Real→Sim→Real residual calibration & surgical reflex splicing. |
| **2** | [RapidPrototyper](https://github.com/trushant05/rapidprototyper) | **Dell Pro Precision with GB10** (128 GB Unified) · `Qwen 3.8 27B` | Voice-designs, DFM-repairs, slices, and 3D-prints the compact 3×SFP + 3×SC taskboard on Bambu Lab P2S over LAN. |
| **3** | [FrameCraft](https://github.com/trushant05/framecraft) | **Dell Pro Max Mobile** · RTX PRO 5000 (24 GB) · `PPLX 27B` | Edits raw lab & print footage into `16:9` YouTube and `9:16` Instagram Reels demos locally via Adobe CC or Remotion/NVENC. |

:::{admonition} Standalone & Judging Compliance
:class: note

Although the three projects connect physically, **ReflexGraph** ships its own 3×SFP + 3×SC geometry (`taskboard.py`), captured ZED X Nano sample scene (`assets/sample_zed_taskboard_scene.json`), and zero-hardware physics solver so reviewers can verify the complete `v0 → v3` gauntlet without installing the other repositories. On the **Dell Pro Max T2**, **Perplexity Portable Computer (`PPLX 27B`)** runs co-resident with local GPU physics inside **96 GB ECC VRAM** (**0 cloud credits**).
:::

## How ReflexGraph Extends BART's 6 Offline Tools

| BART Submodule | Offline Capability | ReflexGraph Online Extension |
| :--- | :--- | :--- |
| `robosimstudio/` | Offline Real2Sim from recorded video | `residuals.py` injects live ZED X Nano slip, early Z-contact, and neighbor bbox residuals into local sim |
| `graph-as-policy/` | Offline task-to-DAG compilation | `graph_ir.py` + `splicer.py` perform structural DAG diffing and surgical per-node reflex grafting |
| `open-robot-skills/` | Static atomic skill library | Extends skills with typed recovery nodes (`ForceRampRegrasp`, `CompliantLeadInWiggle`, `KeyAlignRotateAndSeat`, `VerticalClearanceDropIn`) |
| `agentic-self-learning/` | Offline sim-only rewrites | `regression.py` gates every live patch against 12 locked Bay 1 nominal trials (`0.0%` regression) |
| `arise-harness/` & `agentic-data-curation/` | Pre-deployment benchmark rehearsal & dataset curation | Co-resident 96 GB VRAM online execution with `<450`-token `PPLX 27B` CLI loops |

## Cross-Repo Mechanical Contract: 3×SFP + 3×SC Optics Taskboard

The physical taskboard fabricated by Entry #2 (`rapidprototyper`) matches `src/reflexgraph/taskboard.py` directly:

| Feature | Exact Mechanical Specification | Purpose in Manipulation Gauntlet |
| :--- | :--- | :--- |
| **Board Envelope** | `180.0 × 120.0 × 28.0 mm` | Clamped rigidly to robot table via 4 M4 (`4.4 mm`) tabs |
| **MSA SFF-8432 SFP/SFP+ Cages (×3)** | `13.9 × 9.2 mm` aperture, depth `14.5 mm`, latch `14.0 mm`, bevel `0.60 mm`, nominal force `3.4 N`, mass `32 g` | `bay1_sfp`, `bay2_sfp`, `bay3_sfp` along `Y=+26 mm` |
| **IEC 61754-4 Keyed SC Bulkheads (×3)** | `9.4 × 9.4 mm` aperture + `2.4 × 1.6 mm` top keyway, depth `11.0 mm`, bevel `0.45 mm`, nominal force `2.9 N`, mass `18 g` | `bay1_sc`, `bay2_sc`, `bay3_sc` along `Y=-26 mm` |
| **Progressive 3-Bay Difficulty** | **Bay 1 Nominal** (`X=-55 mm`, `0.40 mm` clr, `μ=0.42`), **Bay 2 Tight-Fit** (`X=0 mm`, `0.15 mm` clr, `μ=0.16`), **Bay 3 Crowded** (`X=+55 mm`, `0.25 mm` clr, `4.0 mm` neighbor corridor + twin `22 mm` dummy boots) | Locks Bay 1 at `100.0%` (`0.0%` regression) while driving P1/P2/P3 physical faults |
| **Optical Fiducials & Staging** | 4 corner `13 × 13 mm` AprilTag / ChArUco pads + 6-slot transceiver pickup rail | Sub-millimeter ZED X Nano 6-DoF registration + repeatable pickup |

## Physical Hardware Cell & Safety Matrix

| Subsystem | Interface / Env Vars | Safety & Engineering Invariant |
| :--- | :--- | :--- |
| **Seeed Studio reBot Arm** | `REBOT_ARM_HOST`, `REBOT_ARM_PORT`, `REBOT_CONFIG_YAML` (`B601-DM` / `B601-RS`), `REBOT_ROS2_NAMESPACE`, `REBOT_CAN_INTERFACE` | Mandatory `--confirm` on `deploy --mode hardware`, `table_z_floor_mm >= 22.0`, `max_joint_vel_deg_s <= 35.0`, `max_joint_torque_nm <= 2.2`, `max_axial_force_n <= 15.0`, `50 Hz` watchdog, slow dry-run `REBOT_SPEED_SCALE=0.25`. |
| **Jetson Orin AGX (or Thor) + ZED X Nano** | `ORIN_ZED_URL` (`edge/orin_zed_server.py`), `ZED_CAMERA_SERIAL`, `ZED_SVO2_PATH` | `pyzed.sl` metric RGB-D + 4-corner AprilTag board pose + occupied neighbor bbox detection + post-grasp slip tracking (`GET /api/taskboard/scene`, `/api/trace/latest`, `/api/camera/frame.jpg`). |
| **Local Physics & Upstream BART** | `BART_HOME`, `ROBOSIMSTUDIO_URL`, `MUJOCO_GL=egl`, `REFLEXGRAPH_TASKBOARD_STL` | Real hollow-pocket MuJoCo MJCF (`CoACD` / box-decomposed cages) + upstream BART `graph-as-policy` / `robosimstudio` bridge co-resident with `PPLX 27B` inside 96 GB VRAM. |

## 7-Milestone Dell Pro Max T2 Build Roadmap

1. **Dell Pro Max T2 Bring-Up & Perplexity Portable Computer:** Verify `nvidia-smi` (96 GB ECC VRAM), Pixi (`default`, `hardware`, `docs`), install Perplexity Portable Computer (`PPLX 27B`), and test `skills/reflexgraph/SKILL.md` live tool calls.
2. **Real MuJoCo MJCF Cell + Upstream BART Bridge:** Author `assets/mjcf/{taskboard_3sfp_3sc,rebot_cell}.xml` with convex collision decomposition and force/torque sensors, integrate `mujoco.rollout` batch evaluation, and wire live `--engine bart` dispatch to local `BART_HOME` / `ROBOSIMSTUDIO_URL`.
3. **Jetson Orin AGX + ZED X Nano Edge Service (`edge/orin_zed_server.py`):** Implement `pyzed.sl` + AprilTag board registration, neighbor boot bbox detection, post-grasp slip tracking, and LAN HTTP/MJPEG endpoints.
4. **Seeed Studio reBot Arm ROS2 / CAN Controller (`drivers/rebot_ros2.py`):** Stream validated `PolicyGraph` plans over ROS2 / CAN (`B601-DM` / `B601-RS`) with 50 Hz watchdog, drop-proof park teardown, slow dry-run speed scaling, and live `ObservedFailureTrace` emission.
5. **Live Closed-Loop Calibration & Paired CRN Gate:** Fit real physical failure traces (`--trace <live.json>`) against live MuJoCo/BART rollouts and enforce paired Common Random Numbers (`0.0%` Bay 1 regression).
6. **Production Obsidian DAG Diff & Telemetry Studio (`webapp.py`):** Fix SVG `height` / spliced label spacing / `v3` chart margin, add interactive pan/zoom node diff inspector, live Orin ZED camera feed, reBot torque/Z-depth strip chart, live `nvidia-smi` 96 GB VRAM meter, two-step `--confirm` modal, and E-Stop / Park button (zero CDNs).
7. **Physical Proof, Docs & Submission Pack:** Execute the real physical `v0` fail -> online calibrate -> surgical splice -> zero-regression re-run on the printed 3×SFP + 3×SC taskboard, capture real photos & VRAM logs into `docs/`, and export `brief/one_page_brief.pdf`.
