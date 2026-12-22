# Implementation Blueprint & Trilogy Context

This page captures the complete implementation specification, hardware integration roadmap, and cross-project synergy so engineers (and AI coding agents reading `AGENTS.md`) can extend **ReflexGraph** cleanly on dedicated hardware.

## Connected Hackathon Trilogy (100% Standalone Repos)

| Entry | Repository | Dell Workstation & Model | Role in Closed-Loop Story |
| :--- | :--- | :--- | :--- |
| **1 (This Repo)** | [ReflexGraph](https://github.com/trushant05/reflexgraph) | **Dell Pro Max T2** · RTX PRO 6000 (96 GB) · `PPLX 27B` | Solves 3×SFP + 3×SC datacenter optics insertion via online Real→Sim→Real residual calibration & surgical reflex splicing. |
| **2** | [RapidPrototyper](https://github.com/trushant05/rapidprototyper) | **Dell Pro Precision GB10** (128 GB Unified) · `Qwen 3.8 27B` | Voice-designs, DFM-repairs, slices, and 3D-prints the compact 3×SFP + 3×SC taskboard on Bambu Lab P2S over LAN. |
| **3** | [FrameCraft](https://github.com/trushant05/framecraft) | **Dell Pro Max Mobile** · RTX PRO 5000 (24 GB) · `PPLX 27B` | Edits raw lab & print footage into `16:9` YouTube and `9:16` Instagram Reels demos locally via Adobe CC or Remotion/NVENC. |

:::{admonition} Standalone Guarantee
:class: note

Although the three projects connect physically, **ReflexGraph** ships its own 3×SFP + 3×SC geometry (`taskboard.py`), captured ZED X Nano sample scene (`assets/sample_zed_taskboard_scene.json`), and zero-hardware physics solver so reviewers can verify the complete `v0 → v3` gauntlet without installing the other repositories.
:::

## How ReflexGraph Extends BART's 6 Offline Tools

| BART Submodule | Offline Capability | ReflexGraph Online Extension |
| :--- | :--- | :--- |
| `robosimstudio/` | Offline Real2Sim from recorded video | `residuals.py` injects live ZED X Nano slip, early Z-contact, and neighbor bbox residuals into local sim |
| `graph-as-policy/` | Offline task-to-DAG compilation | `graph_ir.py` + `splicer.py` perform structural DAG diffing and surgical per-node reflex grafting |
| `open-robot-skills/` | Static atomic skill library | Extends skills with typed recovery nodes (`ForceRampRegrasp`, `CompliantLeadInWiggle`, `KeyAlignRotateAndSeat`, `VerticalClearanceDropIn`) |
| `agentic-self-learning/` | Offline sim-only rewrites | `regression.py` gates every live patch against 12 locked Bay 1 nominal trials (`0.0%` regression) |
| `arise-harness/` & `agentic-data-curation/` | Pre-deployment benchmark rehearsal & dataset curation | Co-resident 96 GB VRAM online execution with `<450`-token `PPLX 27B` CLI loops |

## Physical Hardware Integration Specification

1. **Seeed Studio reBot Arm (`src/reflexgraph/drivers/hardware.py`):**
   - Configure `REBOT_CONFIG_YAML` (`B601-DM` Damiao or `B601-RS` RobStride) and optional `REBOT_ROS2_NAMESPACE` in `.env`.
   - Enforced safety limits: `table_z_floor_mm >= 22.0`, `max_joint_torque_nm <= 2.2`, `max_axial_force_n <= 15.0`, and mandatory `--confirm` on `deploy --mode hardware`.
2. **Jetson Orin AGX + ZED X Nano Capture:**
   - Configure `ZED_ORIN_HOST` and `ZED_STREAM_PORT` in `.env` to stream metric 3D SFP/SC poses and neighbor bounding boxes over LAN (`pyzed.sl`).
3. **Upstream BART GPU Physics (`--engine bart`):**
   - Point `BART_ROOT` in `.env` at a local checkout of `Berkeley-Agentic-Robotics-Toolkit` on the RTX PRO 6000 (96 GB) so `PPLX 27B` (~18.4 GB) and GPU sim (~14.3 GB) execute co-resident with ~63 GB headroom.

## Self-Contained Pixi & Docker Architecture

- **`pixi.toml`** pins cross-platform environments (`linux-64`, `linux-aarch64`, `osx-arm64`, `win-64`) with isolated `default`, `hardware`, and `docs` features and tasks (`smoke-test`, `test`, `gauntlet`, `serve`, `docs-build`, `docs-serve`).
- **`docker/Dockerfile`** builds multi-target `runtime` and `docs` containers from `ghcr.io/prefix-dev/pixi:latest`; `docker/docker-compose.yml` enables optional NVIDIA GPU passthrough.
- **Agent Handoff:** See root `AGENTS.md` for full architectural invariants, deferred Web UI polish notes, and mandatory pre-commit verification commands.
