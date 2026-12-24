# ReflexGraph

> Online Real→Sim→Real failure residual calibration and surgical reflex splicing for 3×SFP + 3×SC datacenter optics insertion — 100% local on Dell Pro Max T2 (NVIDIA RTX PRO 6000 Blackwell, 96 GB VRAM) + Perplexity Portable Computer (`PPLX 27B`).

[![Docs](https://img.shields.io/badge/docs-Sphinx%20Book%20Dark-52a65a?style=flat-square)](https://trushant05.github.io/reflexgraph/)
[![Python](https://img.shields.io/badge/python-3.10%2B-e4e4e7?style=flat-square)](pyproject.toml)
[![Cloud Credits](https://img.shields.io/badge/cloud%20credits-0%20(100%25%20local)-52a65a?style=flat-square)](brief/one_page_brief.md)
[![License](https://img.shields.io/badge/license-Apache%202.0-52a65a?style=flat-square)](LICENSE)

---

## 60-Second Zero-Hardware Quickstart (Pixi or Docker)

Verify the complete `v0 → v3` 3-perturbation optics gauntlet, structural DAG diff, zero-regression lock, hardware `--confirm` safety gate, and live Obsidian web dashboard without connecting physical hardware:

### Option A: Pixi (Recommended — Linux, macOS, Windows)

```bash
git clone https://github.com/trushant05/reflexgraph.git
cd reflexgraph
pixi run smoke-test            # Full v0->v3 gauntlet + DAG diff + safety gate check
pixi run test                  # 16 unit tests (IR, calibrator, splicer, CLI, webapp)
pixi run serve                 # Live Obsidian DAG Diff & Taskboard UI -> http://localhost:8081
```

### Option B: Pure Python (Zero External Runtime Dependencies)

```bash
git clone https://github.com/trushant05/reflexgraph.git
cd reflexgraph
bash scripts/smoke_test.sh
PYTHONPATH=src python3 -m reflexgraph.cli serve --port 8081
```

### Option C: Multi-Target Docker Compose (Runtime + Docs)

```bash
cd docker
docker compose up --build
# ReflexGraph DAG Diff Dashboard -> http://localhost:8081
# Sphinx Book Documentation      -> http://localhost:8000
```

---

## Measured Results (`3×SFP + 3×SC` Datacenter Optics Gauntlet)

| Revision | Spliced Surgical Reflex(es) | Perturbed Gauntlet (36 trials) | Bay 1 Nominal (12 trials) | Nominal Regression |
| :--- | :--- | :---: | :---: | :---: |
| **`v0` Baseline** | None (6 rigid nominal nodes) | **16.7%** (6/36) | **100.0%** (12/12) | — |
| **`v1` (After P1)** | `+ForceRampRegrasp`, `+CompliantLeadInWiggle` | **41.7%** (15/36) | **100.0%** (12/12) | **0.0%** |
| **`v2` (After P2)** | `+KeyAlignRotateAndSeat` | **66.7%** (24/36) | **100.0%** (12/12) | **0.0%** |
| **`v3` (After P3)** | `+VerticalClearanceDropIn` | **94.4%** (34/36) | **100.0%** (12/12) | **0.0%** |

- **Residual Calibration Sim Match:** **97.7%** (P1 Bay 2 SFP wedge+slip), **95.5%** (P2 Bay 2 SC key mismatch), **99.9%** (P3 Bay 3 crowded `4 mm` pitch neighbor corridor).
- **Co-Resident 96 GB VRAM Footprint:** `PPLX 27B` (18.4 GB) + Physics Sim (11.2 GB) + ZED Perception (3.1 GB) = **32.7 / 96.0 GB** (**63.3 GB** free headroom), **0 cloud credits**.
- **CLI Token Budget:** Every subcommand stays between **75 and 293 tokens** (`<450`-token budget for local `PPLX 27B`).

---

## Architecture: Beyond Offline BART

Offline agentic robotics toolkits (e.g., UC Berkeley + NVIDIA **BART**) synthesize nominal flat policies offline but struggle when hardware tolerances tighten or neighbors crowd the port. **ReflexGraph** adds five verifiable online repair layers:

1. **Typed ReflexGraph IR (`src/reflexgraph/graph_ir.py`):** Versioned strictly acyclic `PolicyGraph` DAG, Kahn cycle detection, workspace/force bounds verification, BART `graph-as-policy` export, and structural `diff_graphs(before, after)`.
2. **3×SFP + 3×SC Taskboard & Pluggable Physics (`taskboard.py`, `sim_engine.py`):** Exact MSA SFP (`13.9 × 9.2 mm`) & keyed SC (`9.4 × 9.4 mm`) bays across Nominal (`0.40 mm`), Tight-Fit (`0.15 mm` + smooth `μ=0.16`), and Crowded (`4 mm` pitch, `22 mm` boots); supports `--engine mujoco` (deterministic zero-compile) and `--engine bart` (upstream BART/RoboSimStudio bridge) + live `nvidia-smi` 96 GB VRAM probe.
3. **Online Real→Sim→Real Residual Calibrator (`residuals.py`):** MAP inverse solver recovering minimal `(friction_mu, pose_offset_mm, yaw_err_deg, key_rot_deg, occupied_neighbor_bboxes)` from ZED X Nano 3D slip + reBot Arm force/torque/depth residuals.
4. **Surgical Reflex Splicer + Zero-Regression Gate (`splicer.py`, `regression.py`):** Grafts targeted reflex branches onto ONLY the failing node—leaving 100% of nominal spine nodes untouched—and gates deployment on `0.0%` nominal regression.
5. **Local Agent Skill, Guarded Hardware Driver & Obsidian Web UI (`cli.py`, `webapp.py`, `drivers/`, `skills/reflexgraph/SKILL.md`):**
   - `<450`-token JSON CLI + `SKILL.md` for Perplexity Portable Computer (`PPLX 27B`)
   - Guarded Seeed Studio **reBot Arm** (`rebotArm_ctrl` / ROS2 YAML with `22 mm` Z-floor & torque caps, strictly requiring `--confirm`) + **Jetson Orin AGX / ZED X Nano** LAN client
   - Zero-CDN Obsidian Graph Diff SVG & Taskboard Heatmap UI on `http://localhost:8081`

---

## Perplexity Portable Computer Setup (Dell Pro Max T2 · RTX PRO 6000)

Install **Perplexity Portable Computer** locally on your **Dell Pro Max T2 (NVIDIA RTX PRO 6000 Blackwell, 96 GB ECC VRAM)**, enable **`PPLX 27B`** (0 cloud credits), and point it at [skills/reflexgraph/SKILL.md](skills/reflexgraph/SKILL.md):

- **Linux (`PPLX 27B`):**
  ```bash
  sudo curl -fsSL https://packages.perplexity.ai/perplexity.gpg -o /usr/share/keyrings/perplexity.gpg
  echo "deb [signed-by=/usr/share/keyrings/perplexity.gpg] https://packages.perplexity.ai/deb stable main" \
    | sudo tee /etc/apt/sources.list.d/perplexity.list
  sudo apt-get update && sudo apt-get install -y perplexity
  ```
- **Windows:** Install the Perplexity app for Windows (`perplexity.ai/hub/products/computer-for-windows`) and enable **`PPLX 27B`** under Settings.

For the full Dell Pro Max T2 production engineering checklist, MuJoCo/BART bridge roadmap, Jetson Orin ZED edge service spec, and agent handoff guide, see [AGENTS.md](AGENTS.md).

---

## Connecting Physical Hardware (`--mode hardware`)

```bash
cp .env.example .env
# Populate REBOT_ARM_HOST, ORIN_ZED_URL (and optional BART_HOME / ROBOSIMSTUDIO_URL)

pixi run reflexgraph status --mode hardware
pixi run reflexgraph scene-init --mode hardware --out-dir outputs
pixi run reflexgraph deploy --graph outputs/graph_v3.json --bay bay2_sfp --mode hardware --confirm
```

> **Safety Gate:** Running `deploy --mode hardware` without `--confirm` intentionally exits with code `2` and `"status": "blocked"`.

---

## Documentation & 1-Page Hackathon Brief

- **Live Sphinx Docs:** [https://trushant05.github.io/reflexgraph/](https://trushant05.github.io/reflexgraph/) (or build locally with `pixi run -e docs docs-build`)
- **1-Page Contest Brief:** [brief/one_page_brief.md](brief/one_page_brief.md) · Print-ready Letter HTML: [brief/one_page_brief.html](brief/one_page_brief.html)
- **Perplexity Portable Computer Skill:** [skills/reflexgraph/SKILL.md](skills/reflexgraph/SKILL.md)

---

## License & Citation

Released under the [Apache License 2.0](LICENSE).

```bibtex
@misc{adeshara2026reflexgraph,
  author = {Trushant Adeshara},
  title  = {ReflexGraph: Online Real-to-Sim-to-Real Residual Calibration and Surgical Reflex Splicing},
  year   = {2026},
  url    = {https://github.com/trushant05/reflexgraph}
}
```
