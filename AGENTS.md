# AGENTS.md — ReflexGraph Engineering & Verification Guide

**ReflexGraph** (Entry #1 for the Dell Pro Precision × NVIDIA × Perplexity Portable Computer Hackathon) implements online Real→Sim→Real failure residual calibration and surgical reflex splicing for 3×SFP + 3×SC datacenter optics insertion.

## Architectural Invariants

1. **Preserve Shaded NVIDIA Emerald Palette (`#52a65a`):** Keep `--brand-accent: #52a65a` in `docs/source/_static/css/custom.css` and `src/reflexgraph/webapp.py`. Do not revert to bright neon green.
2. **100% Local & Zero External Runtime Dependencies:** Core `src/reflexgraph/` runs on pure Python 3.10+ stdlib with **0 cloud credits**, **0 external APIs**, and **0 external CDNs** in `webapp.py`.
3. **Strict DAG Acyclicity & Zero Nominal Regression:** Every spliced reflex branch must converge cleanly without introducing cycles (`validate_graph`) and keep Bay 1 nominal pass rate at `100.0%` (`0.0%` regression).
4. **Compact Agent JSON (`<450` tokens):** Every `reflexgraph` CLI subcommand must return concise JSON under 450 estimated tokens for local `PPLX 27B`.
5. **Mandatory Hardware `--confirm` Gate:** `deploy --mode hardware` MUST block (exit code `2`, `"status": "blocked"`) unless `--confirm` is explicitly passed and `rebotArm_ctrl` safety envelopes (`table_z_floor_mm = 22.0`, `max_joint_torque_nm = 2.2`, `max_axial_force_n = 15.0`) pass.

## Repository Map

- `src/reflexgraph/graph_ir.py` — Versioned typed `PolicyGraph` DAG, cycle/bounds validation, BART export, structural `diff_graphs`.
- `src/reflexgraph/taskboard.py` — 3×SFP (`13.9×9.2 mm`) + 3×SC (`9.4×9.4 mm` keyed) taskboard across Bays 1–3.
- `src/reflexgraph/sim_engine.py` — Pluggable `--engine mujoco|bart` contact physics + live `nvidia-smi` 96 GB VRAM telemetry probe.
- `src/reflexgraph/residuals.py` — MAP Real→Sim failure residual calibrator.
- `src/reflexgraph/splicer.py` — Minimal surgical reflex splicer (`ForceRampRegrasp`, `CompliantLeadInWiggle`, `KeyAlignRotateAndSeat`, `VerticalClearanceDropIn`).
- `src/reflexgraph/regression.py` — 48-trial gauntlet & zero-regression adversarial gate (`v0 → v3`).
- `src/reflexgraph/drivers/{sim,hardware}.py` — Zero-hardware ZED replay driver & guarded Seeed reBot Arm ROS2 YAML + Orin ZED driver.
- `src/reflexgraph/cli.py` — 10 compact JSON CLI subcommands.
- `src/reflexgraph/webapp.py` — Offline Obsidian DAG Diff SVG & Taskboard Heatmap dashboard (`:8081`).
- `assets/sample_zed_taskboard_scene.json` — Bundled captured ZED X Nano 3×SFP+3×SC scene and P1–P3 failure traces.
- `skills/reflexgraph/SKILL.md` — Perplexity Portable Computer (`PPLX 27B`) skill.
- `brief/one_page_brief.{md,html}` — 1-page hackathon brief (Markdown + print-ready Letter HTML).

## Mandatory Verification Commands

```bash
# 1. End-to-end zero-hardware smoke test (v0->v3 gauntlet, diff, --confirm gate, offline UI)
bash scripts/smoke_test.sh

# 2. Full unit test suite (16 tests including <450-token CLI check)
PYTHONPATH=src python3 -m unittest discover -s tests -v

# 3. Strict zero-warning Sphinx HTML build
sphinx-build -b html -E -a -W --keep-going docs docs/_build/html
```
