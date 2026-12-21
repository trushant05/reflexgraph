# AGENTS.md — ReflexGraph Complete Engineering & Agent Implementation Guide

**ReflexGraph** (Entry #1 — Dell Pro Precision × NVIDIA × Perplexity Portable Computer Hackathon) implements **online Real→Sim→Real failure residual calibration and surgical reflex splicing** on top of UC Berkeley + NVIDIA's **Berkeley Agentic Robotics Toolkit (BART)** for **3×SFP + 3×SC datacenter optics insertion**.

---

## 1. Mission, Hardware Target & Trilogy Context

| Dimension | Specification |
| :--- | :--- |
| **Target Dell Workstation** | **Dell Pro Max T2** · NVIDIA RTX PRO 6000 Blackwell (**96 GB ECC VRAM**) |
| **Local AI Harness (Mandatory)** | **Perplexity Portable Computer** running **`PPLX 27B`** 100% locally (**0 cloud credits**, **0 external APIs**) |
| **Physical Robotics Cell** | **Seeed Studio reBot Arm** (`rebotArm_ctrl` / ROS2 YAML) + **NVIDIA Jetson Orin AGX** (ZED Expansion Card) + **Stereolabs ZED X Nano** |
| **Target Physical Task** | Compact **AI-for-Industry** 3×SFP (`13.9 × 9.2 mm` MSA) + 3×SC (`9.4 × 9.4 mm` keyed) datacenter optics taskboard (`180 × 120 × 28 mm`) |
| **Connected Trilogy Role** | Standalone repo #1. Physically uses the 3×SFP + 3×SC taskboard designed & printed by [RapidPrototyper](https://github.com/trushant05/rapidprototyper); lab footage is edited into Reels/YouTube demos by [FrameCraft](https://github.com/trushant05/framecraft). **Must remain 100% runnable standalone without the other two repos.** |

### Why ReflexGraph Is Not a Wrapper Over BART
All 6 submodules of `BerkeleyAutomation/Berkeley-Agentic-Robotics-Toolkit` (`robosimstudio`, `graph-as-policy`, `open-robot-skills`, `agentic-self-learning`, `arise-harness`, `agentic-data-curation`) operate **offline pre-deployment**. ReflexGraph adds the missing **post-deployment physical adaptation loop**:
1. **Live Residual Observation:** Compares nominal expected post-skill pose vs. observed **ZED X Nano** 3D pose slip + arm joint torque / early Z-contact depth.
2. **MAP Real→Sim Residual Calibration (`residuals.py`):** Infers minimal physical perturbation $\hat{\theta} = (\mu, \Delta x, \Delta y, \Delta z, \Delta\text{yaw}, \Delta\text{key\_rot}, \mathcal{B}_{\text{neighbors}})$ so the local GPU sim reproduces the exact real failure (`95.5%–99.9%` telemetry match).
3. **Surgical Reflex Splicing (`splicer.py`):** Grafts minimal typed recovery branches (`ForceRampRegrasp`, `CompliantLeadInWiggle`, `KeyAlignRotateAndSeat`, `VerticalClearanceDropIn`) onto **only** the failing node while leaving all 6 nominal spine nodes (`n0_pregrasp → n5_release_verify`) intact.
4. **Zero-Regression Adversarial Gate (`regression.py`):** Verifies perturbed gauntlet pass rate climbs (`v0 16.7% → v3 94.4%`) while locking Bay 1 nominal pass rate at **`100.0%` (`0.0%` regression)**.

---

## 2. Repository Map & Implementation Contracts

```text
reflexgraph/
├── pixi.toml                             # Pixi 0.63 workspace (linux-64, linux-aarch64, osx-arm64, win-64; default/hardware/docs envs)
├── pyproject.toml                        # Console entrypoint `reflexgraph = "reflexgraph.cli:main"`
├── docker/{Dockerfile,docker-compose.yml} # Multi-target `ghcr.io/prefix-dev/pixi:latest` (`runtime` + `docs`)
├── skills/reflexgraph/SKILL.md           # Perplexity Portable Computer (`PPLX 27B`) playbook via `pixi run reflexgraph ...`
├── assets/sample_zed_taskboard_scene.json # Bundled ZED X Nano 3xSFP+3xSC scene + P1–P3 physical failure traces
├── src/reflexgraph/
│   ├── graph_ir.py                       # PolicyGraph DAG, SkillNode, ReflexEdge, Kahn cycle check, BART export, diff_graphs()
│   ├── taskboard.py                      # Exact 3xSFP + 3xSC taskboard geometry (Bay 1 Nominal 0.40mm, Bay 2 Tight 0.15mm/μ=0.16, Bay 3 Crowded 4.0mm)
│   ├── sim_engine.py                     # Pluggable `--engine mujoco|bart` physics solver + live `nvidia-smi` 96 GB VRAM probe
│   ├── residuals.py                      # MAP Real→Sim failure residual calibrator (including coupled P1 slip+wedge)
│   ├── splicer.py                        # Surgical reflex sub-graph splicer (guarantees `nominal_path_preserved=True`)
│   ├── regression.py                     # 48-trial gauntlet (12 Bay 1 nominal lock + 36 P1/P2/P3 perturbed trials)
│   ├── core.py                           # High-level orchestration & safety checks
│   ├── cli.py                            # 10 compact JSON subcommands (<450 tokens/call for PPLX 27B)
│   ├── webapp.py                         # Offline zero-CDN Obsidian DAG Diff dashboard (port 8081 — separate polish track)
│   └── drivers/
│       ├── sim.py                        # Default zero-hardware ZED replay & gauntlet driver
│       └── hardware.py                   # Guarded Seeed reBot Arm ROS2/YAML + Jetson Orin AGX / ZED X Nano LAN driver
├── tests/                                # 16 unit tests (IR, taskboard, residuals, splicer, regression, <450-token CLI, safety gate)
├── scripts/{install.sh,smoke_test.sh}    # 1-command install & 12-stage zero-hardware verification
├── brief/one_page_brief.{md,html}        # Contest 1-page brief (Markdown + print-ready Letter HTML)
└── docs/                                 # Pure-black Obsidian Sphinx Book Theme docs (shaded emerald `#52a65a`)
```

### Compact CLI Contract (`reflexgraph`)
Every command MUST emit strict JSON under `450` estimated tokens:
`status` · `scene-init` · `list-skills` · `validate-graph` · `eval-sim` · `calibrate-residual` · `splice-reflex` · `run-gauntlet` · `deploy` · `serve`.

---

## 3. Hardware Integration Details (For Separate On-Machine Sessions)

When implementing/testing against real physical hardware on the **Dell Pro Max T2 (RTX PRO 6000)** + **Seeed reBot Arm** + **Orin AGX / ZED X Nano**:

1. **Environment Variables (`.env`, never committed):**
   - `REBOT_CONFIG_YAML` — Path to Seeed Studio reBot Arm motor YAML (`B601-DM` Damiao or `B601-RS` RobStride MIT / POS_VEL gains).
   - `REBOT_ROS2_NAMESPACE` — Optional ROS2 controller namespace (`rebotarmcontroller`).
   - `ZED_ORIN_HOST` / `ZED_STREAM_PORT` — LAN endpoint on Jetson Orin AGX streaming ZED X Nano RGB-D + ArUco/AprilTag board pose (`pyzed.sl`).
   - `BART_ROOT` — Local checkout path of `Berkeley-Agentic-Robotics-Toolkit` (`robosimstudio/` + `graph-as-policy/` + `open-robot-skills/`) when invoking `--engine bart`.
2. **Hard Physical Safety Envelopes (DO NOT RELAX):**
   - `deploy --mode hardware` MUST block with exit code `2` and `"status": "blocked"` unless `--confirm` is explicitly passed.
   - Enforce `table_z_floor_mm >= 22.0`, `max_joint_torque_nm <= 2.2`, `max_axial_force_n <= 15.0`, and conservative joint velocity limits before actuating any physical motor.
3. **Live Capture Workflow for V2 Proof Artifacts:**
   - Run `reflexgraph scene-init --mode hardware --save` against the printed 3×SFP + 3×SC taskboard to save authentic ZED X Nano detections into `assets/`.
   - Capture `nvidia-smi` VRAM logs during simultaneous `PPLX 27B` + BART GPU sim rollouts on the RTX PRO 6000 (96 GB).
4. **Deferred Web UI Polish Track (`src/reflexgraph/webapp.py`):**
   - Web app implementation/refinement is tracked separately. Known minor visual items to address when revisiting `webapp.py`: replace SVG attribute `height="auto"` with numeric `height` + CSS `height: auto`, widen spacing on bottom-right spliced DAG labels, and pad the right margin of the `v3` chart axis label.

---

## 4. Theme, Docs, Verification & Git Rules

1. **Accent Color Lock:** Preserve the refined **shaded NVIDIA emerald** (`--brand-accent: #52a65a`, hover `#72c47a`) in `docs/source/_static/css/custom.css` and `docs/source/_static/images/logo.svg` — **never** revert to bright neon `#76b900`.
2. **Sphinx Book Hygiene:**
   - Use `:::{card-footer}` (never deprecated `+++`/`^^^` separators).
   - Quote Mermaid edge labels containing hyphens/flags (e.g., `GATE -->|"--mode hardware --confirm"| ARM`).
   - Use `:sync-group: platform` (`linux` / `macos` / `windows`) on all OS-specific instruction blocks.
   - Keep `docs/source/_static/js/responsive-nav.js` registered in `docs/conf.py`.
3. **Git Conventions:** Use present-tense commit prefixes (`Add`, `Update`, `Fix`, `Remove`), organize changes into logical multi-commit history, never commit `.env`/`outputs/`/`.pixi/`/`docs/_build/`, and never push unprompted.
4. **Mandatory Verification Before Every Commit:**

```bash
# 1. 12-stage end-to-end zero-hardware smoke test (v0->v3 gauntlet, diff, --confirm gate)
bash scripts/smoke_test.sh

# 2. Full unit test suite (16 tests including <450-token CLI budget check)
PYTHONPATH=src python3 -m unittest discover -s tests -v

# 3. Strict zero-warning Sphinx HTML build
sphinx-build -b html -E -a -W --keep-going docs docs/_build/html
```
