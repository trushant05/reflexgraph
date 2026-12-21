# Changelog

## v0.1.0 — Dell Pro Precision × NVIDIA × Perplexity Hackathon Release

- **ReflexGraph IR (`graph_ir.py`):** Added versioned typed `PolicyGraph` DAG (`SkillNode`, `ReflexEdge`), Kahn cycle detection, workspace/force safety envelope checks, BART `graph-as-policy` export, and structural `diff_graphs`.
- **3×SFP + 3×SC Taskboard & Pluggable Physics (`taskboard.py`, `sim_engine.py`):** Modeled MSA SFF-8432 SFP (`13.9 × 9.2 mm`) and keyed SC (`9.4 × 9.4 mm`) bays across Nominal, Tight-Fit (`0.15 mm` + `μ=0.16`), and Crowded (`4 mm` pitch) regimes, plus `--engine mujoco|bart` adapters and live `nvidia-smi` 96 GB VRAM probe.
- **Online Residual Calibrator & Surgical Splicer (`residuals.py`, `splicer.py`, `regression.py`):** Implemented MAP failure residual calibration (`0.955–0.999` sim match), 4 typed reflex primitives, and adversarial zero-regression gating (**16.7% → 94.4%** perturbed pass rate, **0.0%** Bay 1 nominal regression).
- **Dual Drivers, Compact CLI & Offline Web Dashboard (`drivers/`, `cli.py`, `webapp.py`):** Added bundled ZED X Nano replay scene, guarded Seeed Studio reBot Arm ROS2 YAML deployment (`--confirm`), 10 `<450`-token JSON CLI subcommands, and a zero-CDN Obsidian DAG Diff dashboard (`:8081`).
- **Packaging & Agent Integration:** Added Pixi 0.63 workspace (`pixi.toml`), multi-target Pixi `docker/Dockerfile` (`runtime` + `docs`), `skills/reflexgraph/SKILL.md` for `PPLX 27B`, 16 unit tests, and 1-page hackathon brief.
