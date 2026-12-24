# AGENTS.md: ReflexGraph Complete Dell Pro Max T2 Build & Agent Guide

**ReflexGraph** (Entry #1, Dell Pro Precision x NVIDIA x Perplexity Portable Computer Hackathon) implements **online Real-to-Sim-to-Real failure residual calibration and surgical reflex splicing** on top of UC Berkeley + NVIDIA's **Berkeley Agentic Robotics Toolkit (BART)** for **3xSFP + 3xSC datacenter optics insertion** on a **Dell Pro Max T2 (NVIDIA RTX PRO 6000 Blackwell, 96 GB ECC VRAM)**.

Any Gemini / Antigravity agent starting on the **Dell Pro Max T2** workstation should read this file end-to-end before modifying code. It contains the exact hackathon rules, judging rubric, current working v0.1 baseline, cross-repo taskboard mechanical contract with `rapidprototyper`, physical robot & ZED vision protocols, safety limits, and the phased 7-milestone production build roadmap.

---

## 1. Hackathon Rules, Judging Rubric & Submission Contract

| Field | Exact Requirement |
| :--- | :--- |
| **Contest** | Dell Pro Precision Ambassador Hackathon: Build with Perplexity (Individual entries only) |
| **Mandatory Harness** | **Perplexity Portable Computer**, running locally on the Dell workstation (**0 cloud credits**) |
| **Target System Branding** | **Dell Pro Max T2, RTX PRO 6000 Blackwell (96 GB ECC VRAM)**. Always use official Dell Pro Max T2 branding in docs and briefs. |
| **Supported Local Model** | **`PPLX 27B`** (RTX PRO systems run `PPLX 27B` only; only one local model runs at a time). |
| **Final Deadline** | **Fri, Jan 15, 2027, 5:00 PM CST** (public GitHub repo must stay public through **Fri, Jan 29, 2027, 5:00 PM CST**) |
| **Submission Email** | Send from Perplexity seat email to BOTH `logan.lawler@dell.com` and `dppambassadors@gmail.com` with subject `Contest Entry`, public GitHub URL, and 1-page PDF brief (`brief/one_page_brief.html` -> Print to PDF) |
| **License & Repo Rules** | Apache 2.0 (`LICENSE`), all demo code in repo, working install/run instructions in `README.md`, zero proprietary/confidential data, zero security risks |
| **Connected Trilogy Role** | Standalone Entry #1. Manipulates the physical **3xSFP + 3xSC AI-for-Industry Datacenter Optics Taskboard** designed & 3D-printed by Entry #2 [RapidPrototyper](https://github.com/trushant05/rapidprototyper); lab footage is edited into Reels/YouTube demos by Entry #3 [FrameCraft](https://github.com/trushant05/framecraft). **Must remain 100% runnable standalone without the other two repos.** |

### Judging Criteria (5 x 20% = 100%)

1. **Creativity (20%):** Goes beyond offline BART by introducing post-deployment online Real-to-Sim-to-Real failure residual calibration and surgical DAG reflex splicing on a real datacenter optics insertion taskboard.
2. **Technical Execution (20%):** Clean install from `README.md` (`pixi install` / `docker compose` / `venv`), 100% reproducible zero-hardware `--mode sim` verification for judges, plus real MuJoCo/BART physics and physical Seeed reBot Arm + ZED X Nano execution in `--mode hardware`.
3. **Use of Local Inference (20%):** Exploits the **96 GB ECC VRAM** of the Dell Pro Max T2 RTX PRO 6000 by running **Perplexity Portable Computer (`PPLX 27B`, ~18.4 GB)** co-resident with local GPU physics simulation (MuJoCo / BART RoboSimStudio) and ZED 3D perception (**0 cloud credits, 0 external APIs, 0 external web CDNs**).
4. **Real-World Usefulness (20%):** Solves real industrial/datacenter manipulation failures (slippery tight-fit SFP cages, keyed SC alignment stalls, crowded 4 mm inter-optic corridors) without breaking already-working nominal behaviors (`0.0%` Bay 1 regression).
5. **Quality of Brief (20%):** Crisp 1-page PDF (`brief/one_page_brief.md` + `brief/one_page_brief.html`) with verified metrics, real `nvidia-smi` co-residency data, clear BART differentiation, and hardware safety proof.

### Why ReflexGraph Is Not a Wrapper Over BART
All 6 submodules of `BerkeleyAutomation/Berkeley-Agentic-Robotics-Toolkit` (`robosimstudio`, `graph-as-policy`, `open-robot-skills`, `agentic-self-learning`, `arise-harness`, `agentic-data-curation`) operate **offline pre-deployment**. ReflexGraph adds the missing **post-deployment physical adaptation loop**:
1. **Live Residual Observation:** Compares expected post-skill pose vs. observed **ZED X Nano** 3D pose slip + reBot Arm joint torque / early Z-contact depth.
2. **MAP Real-to-Sim Residual Calibration (`residuals.py`):** Infers minimal physical perturbation `(friction_mu, pose_offset_mm, yaw_err_deg, key_rot_deg, occupied_neighbor_bboxes)` so local sim reproduces the real failure (`95.5%-99.9%` telemetry match).
3. **Surgical Reflex Splicing (`splicer.py`):** Grafts minimal typed recovery branches (`ForceRampRegrasp`, `CompliantLeadInWiggle`, `KeyAlignRotateAndSeat`, `VerticalClearanceDropIn`) onto **only** the failing node while leaving all 6 nominal spine nodes (`n0_pregrasp -> n5_release_verify`) untouched.
4. **Zero-Regression Adversarial Gate (`regression.py`):** Verifies perturbed gauntlet pass rate climbs (`v0 16.7% -> v3 94.4%`) while locking Bay 1 nominal pass rate at **`100.0%` (`0.0%` regression)**.

---

## 2. Current Repository Map & Working v0.1 Baseline

```text
reflexgraph/
├── pixi.toml                              # Pixi 0.63 workspace (linux-64, linux-aarch64, osx-arm64, win-64; default/hardware/docs envs)
├── pyproject.toml                         # Console entrypoint `reflexgraph = "reflexgraph.cli:main"`
├── .env.example                           # reBot Arm, Jetson Orin ZED, BART, MuJoCo, and safety env template (never commit `.env`)
├── docker/{Dockerfile,docker-compose.yml} # Multi-target `ghcr.io/prefix-dev/pixi:latest` (`runtime` :8081 + `docs` :8000)
├── skills/reflexgraph/SKILL.md            # Perplexity Portable Computer (`PPLX 27B`) playbook via `pixi run reflexgraph ...`
├── assets/sample_zed_taskboard_scene.json # Bundled ZED X Nano 3xSFP+3xSC scene + P1-P3 physical failure traces
├── src/reflexgraph/
│   ├── graph_ir.py                        # PolicyGraph DAG, SkillNode, ReflexEdge, Kahn cycle check, BART export, diff_graphs()
│   ├── taskboard.py                       # Exact 3xSFP + 3xSC taskboard geometry (Bay 1 Nominal, Bay 2 Tight, Bay 3 Crowded)
│   ├── sim_engine.py                      # Analytical contact mechanics solver + `--engine mujoco|bart` hooks + live `nvidia-smi` probe
│   ├── residuals.py                       # MAP Real-to-Sim failure residual calibrator (including coupled P1 slip+wedge)
│   ├── splicer.py                         # Surgical reflex sub-graph splicer (`nominal_path_preserved=True`)
│   ├── regression.py                      # 48-trial gauntlet (12 Bay 1 nominal lock + 36 P1/P2/P3 perturbed trials)
│   ├── core.py                            # High-level orchestration & safety checks
│   ├── cli.py                             # 10 compact JSON subcommands (<450 tokens/call for PPLX 27B)
│   ├── webapp.py                          # Zero-CDN Obsidian DAG Diff & Heatmap dashboard (`0.0.0.0:8081` prototype)
│   └── drivers/
│       ├── sim.py                         # Default zero-hardware ZED replay & gauntlet driver
│       └── hardware.py                    # Guarded Seeed reBot Arm YAML compiler + Orin ZED HTTP client (`--confirm` mandatory)
├── tests/                                 # 16 unit tests (IR, taskboard, residuals, splicer, regression, <450-token CLI, safety gate)
├── scripts/{install.sh,smoke_test.sh}     # 1-command install & 12-stage zero-hardware verification
├── brief/one_page_brief.{md,html}         # Contest 1-page brief (Markdown + print-ready Letter HTML)
└── docs/                                  # Pure-black Obsidian Sphinx Book Theme docs (shaded emerald `#52a65a`, interactive Mermaid)
```

### What Already Works in v0.1 vs What Needs Production Build on Dell Pro Max T2

| Subsystem | Current v0.1 Baseline | Production Upgrade Needed on Dell Pro Max T2 |
| :--- | :--- | :--- |
| **Core IR, Splicer & CLI** | Working (10 subcommands, `75-293` tokens JSON, 16 unit tests, 12/12 smoke checks) | Preserve 100% backward compatibility, `nominal_path_preserved=True`, and `<450`-token JSON budget |
| **Physics Engine (`sim_engine.py`)** | Pure-Python analytical contact/friction/corridor model (`--engine bart` only probes env presence) | Real **MuJoCo MJCF 3xSFP + 3xSC + Seeed reBot Arm** contact scene (`assets/mjcf/`) with convex decomposition, real force/torque sensors, GPU/batch rollouts co-resident with `PPLX 27B` in 96 GB VRAM, PLUS live upstream **BART** (`robosimstudio` + `graph-as-policy`) dispatch when `BART_HOME` / `ROBOSIMSTUDIO_URL` is configured |
| **Edge Vision (`edge/orin_zed_server.py`)** | `drivers/hardware.py` calls `GET $ORIN_ZED_URL/api/taskboard/scene`, but server script does not exist yet | Build companion **Jetson Orin AGX (or Jetson Thor) + ZED X Nano** LAN capture service (`edge/orin_zed_server.py`) using `pyzed.sl` + AprilTag/ChArUco 4-corner board registration, neighbor optic bbox detection, live post-grasp slip tracking, and MJPEG snapshot endpoint |
| **Physical Robot (`drivers/hardware.py`)** | Compiles `deploy_rebot_<ver>_<bay>.yaml` and checks TCP port reachability (does not actuate motors) | Build live **Seeed Studio reBot Arm** ROS2 / CAN bridge (`drivers/rebot_ros2.py`) supporting `B601-DM` (Damiao) and `B601-RS` (RobStride) MIT/POS_VEL modes, 50 Hz watchdog, joint torque & axial force telemetry streaming, drop-proof home/park teardown, and slow-speed `--speed-scale 0.25` dry-run mode |
| **Live Calibration (`residuals.py`)** | Calibrates bundled `p1`/`p2`/`p3` traces analytically | Support live ZED + reBot Arm failure trace capture (`--trace <live.json>`) calibrated directly against real MuJoCo contact rollouts + real `nvidia-smi` VRAM logs |
| **Obsidian Web UI (`webapp.py`)** | Zero-CDN static SVG DAG diff + heatmap prototype (has 3 minor SVG layout blemishes) | Fix SVG `height` / label spacing / `v3` chart margin; add interactive pan/zoom DAG node inspector, live Orin ZED X Nano camera overlay + bay bboxes, live reBot torque/Z-depth chart, live `nvidia-smi` 96 GB VRAM meter, two-step `--confirm` modal, and E-Stop / Park control |

---

## 3. Exact Mechanical & Physical Cell Contract

The physical taskboard fabricated by Entry #2 (`rapidprototyper`) matches `src/reflexgraph/taskboard.py` to the sub-millimeter:

| Feature | Exact Mechanical Spec | Calibration & Robotics Role |
| :--- | :--- | :--- |
| **Board Envelope** | `180.0 x 120.0 x 28.0 mm` | Rigidly clamped to workbench via 4 corner M4 (`4.4 mm`) tabs |
| **MSA SFF-8432 SFP/SFP+ Cages (x3)** | `13.9 x 9.2 mm` aperture, insert depth `14.5 mm`, latch depth `14.0 mm`, bevel `0.60 mm`, nominal force `3.4 N`, mass `32 g` | Targets for `bay1_sfp`, `bay2_sfp`, `bay3_sfp` along `Y=+26 mm` |
| **IEC 61754-4 Keyed SC Bulkheads (x3)** | `9.4 x 9.4 mm` aperture + `2.4 x 1.6 mm` top keyway, insert depth `11.0 mm`, latch depth `10.6 mm`, bevel `0.45 mm`, nominal force `2.9 N`, mass `18 g` | Targets for `bay1_sc`, `bay2_sc`, `bay3_sc` along `Y=-26 mm` |
| **3 Progressive Difficulty Bays** | **Bay 1 Nominal** (`X=-55 mm`, `0.40 mm` clr, `mu=0.42`, open), **Bay 2 Tight-Fit** (`X=0 mm`, `0.15 mm` clr, `mu=0.16`, low-friction), **Bay 3 Crowded** (`X=+55 mm`, `0.25 mm` clr, `4.0 mm` neighbor corridor + twin `22 mm` tall adjacent dummy optic boots) | Locks Bay 1 at `100.0%` (`0.0%` regression) while driving P1/P2/P3 failures on Bays 2 and 3 |
| **4 Corner Optical Fiducials** | `13.0 x 13.0 mm` AprilTag / ChArUco pads at all 4 board corners | Sub-millimeter 6-DoF taskboard registration from ZED X Nano on Jetson Orin AGX |
| **6-Slot Pickup Staging Rail** | 6 recessed pockets staging 3 SFP transceivers + 3 SC plugs | Repeatable pick pose for Seeed Studio reBot Arm |

### Physical Hardware Cell Topology
- **Primary Compute:** **Dell Pro Max T2** (RTX PRO 6000 Blackwell, 96 GB ECC VRAM) running Perplexity Portable Computer (`PPLX 27B`) + MuJoCo/BART physics sim + `reflexgraph` CLI & Web Studio (`:8081`).
- **Edge Vision Host:** **NVIDIA Jetson Orin AGX** with ZED Expansion Card + **Stereolabs ZED X Nano** (or **NVIDIA Jetson Thor** as optional high-throughput edge drop-in) streaming board poses, neighbor bboxes, and failure slip traces over LAN (`ORIN_ZED_URL`).
- **Manipulation Arm:** **Seeed Studio reBot Arm** (`rebotArm_ctrl` / ROS2 YAML + Damiao `B601-DM` or RobStride `B601-RS` motors) with custom 3D-printed serrated gripper fingers (`rebot_gripper_finger` from `rapidprototyper`).

---

## 4. Phased 7-Milestone Build Plan for Dell Pro Max T2

Execute these milestones sequentially on the **Dell Pro Max T2**, validating each stage before proceeding:

### Milestone 1: Dell Pro Max T2 Bring-Up & Perplexity Portable Computer (`PPLX 27B`)
1. Verify GPU, Pixi, and zero-hardware baseline:
   ```bash
   nvidia-smi
   pixi install && pixi install -e hardware && pixi install -e docs
   pixi run smoke-test && pixi run test
   ```
2. Install **Perplexity Portable Computer** (official Dell/NVIDIA/Perplexity setup):
   - **Linux:**
     ```bash
     sudo curl -fsSL https://packages.perplexity.ai/perplexity.gpg -o /usr/share/keyrings/perplexity.gpg
     echo "deb [signed-by=/usr/share/keyrings/perplexity.gpg] https://packages.perplexity.ai/deb stable main" | sudo tee /etc/apt/sources.list.d/perplexity.list
     sudo apt-get update && sudo apt-get install -y perplexity
     ```
   - **Windows:** Install the Perplexity app for Windows (`perplexity.ai/hub/products/computer-for-windows`) and enable **`PPLX 27B`** under Settings.
3. Download **`PPLX 27B`**, point Perplexity Portable Computer at `skills/reflexgraph/SKILL.md`, verify `pixi run reflexgraph status --mode sim` logs live `nvidia-smi` 96 GB VRAM telemetry with **0 cloud credits**, and run an end-to-end 27B tool-calling transcript (`scene-init -> eval-sim -> calibrate-residual -> splice-reflex -> run-gauntlet`).

### Milestone 2: Real MuJoCo MJCF 3xSFP + 3xSC Cell & Upstream BART Bridge (`sim_engine.py`)
1. Author physics-calibrated MuJoCo MJCF assets under `assets/mjcf/`:
   - `taskboard_3sfp_3sc.xml`: imports real STL/OBJ geometry from `rapidprototyper` (or procedural fallback boxes) with convex collision decomposition (`CoACD` or box-decomposed cages/keyways so SFP/SC pockets are truly hollow, never convex-hull filled!), `condim="4"`, tuned `solref`/`solimp`, and 3 progressive bay tolerances + removable `22 mm` neighbor optic boots.
   - `rebot_cell.xml`: 6-DoF Seeed Studio reBot Arm + parallel gripper fingers + SFP transceiver & keyed SC plug free-bodies + wrist force/torque sensors (`touch`, `force`, `torque`).
2. Add a real MuJoCo rollout backend inside `src/reflexgraph/sim_engine.py` (`--engine mujoco-mj` or auto-activated when `mujoco` + MJCF exist while keeping deterministic `mujoco` analytical fallback green for zero-dependency CI/judge machines!) with `mujoco.rollout` batch evaluation and `.mcap`/JSON telemetry logging.
3. Wire live upstream **BART** dispatch in `--engine bart` when `BART_HOME` (local checkout of `BerkeleyAutomation/Berkeley-Agentic-Robotics-Toolkit`) or `ROBOSIMSTUDIO_URL` is configured: export `PolicyGraph.to_bart_graph()` into `graph-as-policy` / `robosimstudio`, execute rollouts on the RTX PRO 6000 co-resident with `PPLX 27B`, and record real `nvidia-smi` VRAM logs proving `< 40 / 96 GB` co-residency.

### Milestone 3: Jetson Orin AGX + ZED X Nano Edge Vision Service (`edge/orin_zed_server.py`)
1. Create a lightweight zero-cloud edge capture service `edge/orin_zed_server.py` to run on the **Jetson Orin AGX** (with ZED Expansion Card + **ZED X Nano**, or Jetson Thor):
   - Initializes `pyzed.sl` stereo depth + RGB (`NEURAL` depth mode, metric millimeters) with optional `.svo2` offline replay (`ZED_SVO2_PATH`).
   - Detects the 4 corner `13 x 13 mm` AprilTag/ChArUco fiducials on the printed `180 x 120 x 28 mm` taskboard to compute the exact board-to-camera transform `T_cam_board`.
   - Computes live 3D bay poses, detects occupied adjacent ports (`occupied_neighbor_bboxes` height `~22 mm`), tracks grasped SFP/SC slip relative to gripper jaws (`zed_pose_slip_mm`, `zed_xy_residual_mm`, `zed_yaw_residual_deg`), and serves:
     - `GET /api/taskboard/scene` (exact schema matching `assets/sample_zed_taskboard_scene.json`)
     - `GET /api/trace/latest` (live `ObservedFailureTrace` JSON for `calibrate-residual --trace`)
     - `GET /api/camera/frame.jpg` (annotated RGB frame with board axes & bay bboxes for the Web UI)
2. Test `reflexgraph scene-init --mode hardware --save` from the Dell Pro Max T2 over LAN against the printed taskboard and commit an authentic captured board calibration snapshot (no secrets/IPs!).

### Milestone 4: Seeed Studio reBot Arm Live ROS2 / CAN Controller (`drivers/hardware.py` & `drivers/rebot_ros2.py`)
1. Implement real execution behind `deploy_policy(..., confirm=True)` in `src/reflexgraph/drivers/rebot_ros2.py`:
   - Loads `REBOT_CONFIG_YAML` (`B601-DM` Damiao or `B601-RS` RobStride MIT/POS_VEL parameters) and communicates via ROS2 (`rclpy` / `rosbridge_suite` WebSocket `:9090`) or local CAN bridge (`REBOT_CAN_INTERFACE`).
   - Compiles each `SkillNode` and `ReflexEdge` into a real state machine with live monitoring of ZED slip, joint torque (`<= 2.2 Nm`), axial contact force (`<= 15.0 N`), and table Z-floor (`>= 22.0 mm`).
   - Implements **mandatory drop-proof startup/teardown**: gentle joint-space home on init, `--speed-scale 0.25` slow dry-run validation mode, 50 Hz heartbeat watchdog, and safe park-before-torque-off on any exception or E-Stop.
   - Emits live `ObservedFailureTrace` JSON whenever a nominal spine node (`n1_grasp`, `n3_approach`, `n4_insert`) trips a fault threshold, feeding directly back into `reflexgraph calibrate-residual --trace`!

### Milestone 5: Live Closed-Loop Calibration & Zero-Regression Verification (`residuals.py` + `regression.py`)
1. Extend `residuals.py` to support multi-start bounded MAP optimization (SciPy Powell/Nelder-Mead or coordinate descent) directly over real MuJoCo / BART sim rollouts when calibrating a live physical trace (`--trace outputs/live_failure_trace.json`), logging before/after residual plots and sim-match scores (`>= 0.90`).
2. Extend `regression.py` to support **Paired Common Random Numbers (CRN)** comparison between `v_k` and `v_{k+1}` across locked Bay 1 nominal seeds + perturbed Bay 2/3 seeds, guaranteeing `nominal_regression_pct == 0.0` before any reflex splice is approved for hardware deployment.

### Milestone 6: Production Obsidian DAG Diff & Robotics Telemetry Studio (`webapp.py`)
1. Fix all 3 known prototype blemishes in `src/reflexgraph/webapp.py`:
   - Replace SVG `height="auto"` attribute with explicit numeric `height` + CSS `height: auto`.
   - Widen node spacing on bottom-right spliced reflex branches (`rx_sfp_leadin_wiggle`, `rx_sc_key_align`) so labels never crowd.
   - Pad the right margin of the `v0 -> v3` progression chart so the `v3` axis label never clips.
2. Add live interactive robotics studio panels (strictly **zero external CDNs**):
   - Interactive pan/zoom DAG canvas with click-a-node inspector showing exact parameter diffs & reflex fault trigger conditions.
   - Live **Orin AGX / ZED X Nano annotated camera snapshot** + **Seeed reBot Arm joint torque / Z-depth telemetry strip chart** (SSE `/api/events`).
   - Live **`nvidia-smi` 96 GB VRAM co-residency bar** (`PPLX 27B` vs MuJoCo/BART sim vs perception headroom).
   - Two-step hardware **`--confirm` Deploy modal** + prominent **E-Stop / Safe Park** button.

### Milestone 7: End-to-End Physical Proof, Docs Refresh & Hackathon Submission Pack
1. Execute the real physical closed-loop demo on the printed **3xSFP + 3xSC taskboard**:
   - Run baseline `v0` on Bay 1 (passes) -> run `v0` on Bay 2 tight-fit/low-friction (fails safely & captures live ZED + torque residual) -> `PPLX 27B` calibrates residual in local sim -> splices surgical reflex -> passes zero-regression gate -> re-runs Bay 2 + Bay 1 (`0%` regression)!
2. Save real lab photos, `nvidia-smi` co-residency screenshot, and DAG Diff Web Studio screenshots into `docs/source/_static/images/`.
3. Update `README.md`, `docs/`, and `brief/one_page_brief.{md,html}` with real physical trial numbers and export `brief/one_page_brief.pdf`.

---

## 5. Non-Negotiable Safety, Theme & Hygiene Rules

1. **Physical Robot Safety Envelopes (DO NOT RELAX):**
   - `deploy --mode hardware` MUST block with exit code `2` and `"status": "blocked"` unless `--confirm` is explicitly passed.
   - Hard-enforce `table_z_floor_mm >= 22.0`, `max_joint_vel_deg_s <= 35.0`, `max_cartesian_speed_mm_s <= 80.0`, `max_insert_speed_mm_s <= 20.0`, `max_joint_torque_nm <= 2.2`, `max_axial_force_n <= 15.0`, `max_grip_force_n <= 18.0`, and `50 Hz` watchdog.
   - Always test trajectories at `--speed-scale 0.25` in air / dry-run before physical contact insertion.
2. **Zero Cloud & 27B Token Budget:**
   - **0 cloud credits**, **0 external APIs**, **0 external CDNs** in `webapp.py`.
   - Every `reflexgraph` CLI subcommand MUST stay under `450` estimated tokens (`len(raw) // 4 < 450`).
3. **Accent Color Lock:** Preserve the refined **shaded NVIDIA emerald** (`--brand-accent: #52a65a`, hover `#72c47a`) in `docs/source/_static/css/custom.css` and `docs/source/_static/images/logo.svg`. **Never** revert to bright neon `#76b900`.
4. **Sphinx Docs Hygiene:**
   - **Zero em-dashes** (`—` or `&mdash;`) anywhere inside `docs/`.
   - Use `:::{card-footer}`, quote Mermaid edge labels containing `--`, keep `:sync-group: platform` (`linux`/`macos`/`windows`) tabs, and keep `js/mermaid-interactive.js` + `js/responsive-nav.js` registered in `docs/conf.py`.
5. **Git Conventions:** Present-tense commit messages (`Add`, `Update`, `Fix`, `Remove`), logical multi-commit history, never commit `.env`, `.certs/`, `models/`, `recordings/`, `outputs/`, `.pixi/`, `*.mcap`, `*.svo2`, or `docs/_build/`, and never push unprompted.

---

## 6. Mandatory Verification Commands (Run Before Every Commit)

```bash
# 1. 12-stage zero-hardware end-to-end smoke test (v0->v3 gauntlet, diff, --confirm gate)
bash scripts/smoke_test.sh

# 2. Full unit test suite (16+ tests including <450-token CLI budget check)
PYTHONPATH=src python3 -m unittest discover -s tests -v

# 3. Strict zero-warning Sphinx HTML build
pixi run -e docs docs-build
# (or: sphinx-build -b html -E -a -W --keep-going docs docs/_build/html)
```
