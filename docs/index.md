# ReflexGraph

```{raw} html
<div class="portfolio-hero">
  <div class="hero-eyebrow">
    <span class="hero-dot"></span>
    Dell Pro Max T2 · NVIDIA RTX PRO 6000 (96 GB) · PPLX 27B Local · v0.1.0
  </div>
  <div class="hero-title">ReflexGraph</div>
  <p class="hero-subtitle">
    Online Real&rarr;Sim&rarr;Real failure residual calibration and surgical reflex splicing for
    3&times;SFP + 3&times;SC datacenter optics insertion &mdash; 100% local, zero cloud credits,
    zero nominal regression.
  </p>
  <div class="hero-actions">
    <a class="btn-modern-primary" href="source/getting_started/quickstart.html">60-Second Quickstart &rarr;</a>
    <a class="btn-modern-ghost" href="source/overview/architecture.html">Architecture &amp; DAG Diff</a>
    <a class="btn-modern-ghost" href="source/api/index.html">Python API</a>
  </div>
</div>
```

## Key Capabilities

:::::{grid} 1 1 3 3
:gutter: 3

::::{grid-item-card} Online Real→Sim Residual Calibration
:class-card: project-card

Ingests ZED X Nano 3D pose slip, early Z-contact depth, and reBot Arm joint torque residuals to infer the minimal physical perturbation (`friction_mu`, `pose_offset_mm`, `yaw_err_deg`, `key_rot_deg`, `occupied_neighbor_bboxes`) reproducing physical failure in simulation with **95.5%–99.9%** telemetry match.

:::{card-footer}
{bdg-primary}`MAP Inverse Solver` {bdg-success}`--engine mujoco|bart`
:::
::::

::::{grid-item-card} Surgical Reflex Splicing + Zero-Regression Gate
:class-card: project-card

Instead of rewriting a brittle monolithic script, **ReflexGraph** grafts typed recovery branches (`ForceRampRegrasp`, `CompliantLeadInWiggle`, `KeyAlignRotateAndSeat`, `VerticalClearanceDropIn`) onto ONLY the failing node—driving perturbed gauntlet pass rate from **16.7% → 94.4%** with **0.0% Bay 1 nominal regression**.

:::{card-footer}
{bdg-primary}`Typed DAG IR` {bdg-success}`0.0% Regression`
:::
::::

::::{grid-item-card} 100% Local Dell RTX PRO 6000 Stack
:class-card: project-card

Co-residents **Perplexity Portable Computer (`PPLX 27B`)**, physics simulation, ZED perception, `<450`-token JSON CLI, guarded Seeed Studio reBot Arm ROS2 YAML deployment (`--confirm`), and an offline Obsidian DAG Diff dashboard (`:8081`) inside **96 GB VRAM** with **0 cloud credits**.

:::{card-footer}
{bdg-primary}`0 Cloud Credits` {bdg-secondary}`Safety Gate`
:::
::::

:::::

## 60-Second Zero-Hardware Quickstart

Select your operating system once—every command block across the documentation updates automatically.

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
git clone https://github.com/trushant05/reflexgraph.git
cd reflexgraph
pixi run smoke-test            # or: bash scripts/smoke_test.sh
pixi run serve                 # Obsidian DAG Diff UI at http://localhost:8081
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
git clone https://github.com/trushant05/reflexgraph.git
cd reflexgraph
pixi run smoke-test            # or: bash scripts/smoke_test.sh
pixi run serve                 # Obsidian DAG Diff UI at http://localhost:8081
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
git clone https://github.com/trushant05/reflexgraph.git
cd reflexgraph
pixi run gauntlet
pixi run serve
```
:::

::::

## End-to-End Online Repair Loop

```{mermaid}
flowchart LR
    ZED[Orin AGX + ZED X Nano<br/>3xSFP + 3xSC Failure Trace] --> CAL[Residual Calibrator<br/>reflexgraph.residuals]
    PPLX[Perplexity Portable Computer<br/>PPLX 27B Local · SKILL.md] -->|"compact JSON <450 tok"| CLI[reflexgraph CLI]
    CLI --> CAL
    CAL -->|"minimal perturbation θ̂"| SIM[Pluggable Physics Engine<br/>mujoco / BART bridge]
    SIM --> SPLICE[Surgical Reflex Splicer<br/>reflexgraph.splicer]
    SPLICE -->|"structural DAG diff"| GATE[Zero-Regression Gate<br/>16.7% → 94.4% · 0% Reg]
    GATE -->|"--mode sim"| UI[Obsidian Web UI :8081<br/>DAG Diff + Bay Heatmap]
    GATE -->|"--mode hardware --confirm"| ARM[Seeed reBot Arm<br/>rebotArm_ctrl ROS2 YAML]
```

```{toctree}
:maxdepth: 2
:caption: Overview
:hidden:

source/overview/index
source/overview/architecture
source/overview/implementation
source/overview/changelog
```

```{toctree}
:maxdepth: 2
:caption: Getting Started
:hidden:

source/getting_started/index
```

```{toctree}
:maxdepth: 2
:caption: Usage & Examples
:hidden:

source/usage/index
```

```{toctree}
:maxdepth: 2
:caption: API & References
:hidden:

source/api/index
source/references/index
```
