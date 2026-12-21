# Installation

## Prerequisites

- **Recommended Package Manager:** [Pixi](https://pixi.sh) `>= 0.63` (zero-sudo, reproducible environments on `linux-64`, `linux-aarch64`, `osx-arm64`, `win-64`) **or** Python `>= 3.10` (core `reflexgraph` uses pure Python stdlib with zero mandatory third-party runtime dependencies!).
- **Optional Container Runtime:** Docker + Docker Compose (`docker/Dockerfile` targets `runtime` and `docs`).
- **Optional Physical Cell (`--mode hardware`):**
  - Dell Pro Max T2 workstation with NVIDIA RTX PRO 6000 Blackwell (96 GB VRAM) running Perplexity Portable Computer (`PPLX 27B`) locally
  - Seeed Studio **reBot Arm** (`rebotArm_ctrl` / ROS2 bridge on LAN)
  - **NVIDIA Jetson Orin AGX + Stereolabs ZED X Nano** over LAN
  - 3D-printed `180 × 120 × 28 mm` 3×SFP + 3×SC Datacenter Optics Taskboard

:::{admonition} Synced Platform Selector
:class: tip

Picking **Linux**, **macOS**, or **Windows** on any tab below persists in your browser and updates every command block across the entire documentation site.
:::

## Option A: Pixi Workspace Setup (Recommended)

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
git clone https://github.com/trushant05/reflexgraph.git
cd reflexgraph
pixi install -e default
pixi run smoke-test
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
git clone https://github.com/trushant05/reflexgraph.git
cd reflexgraph
pixi install -e default
pixi run smoke-test
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
git clone https://github.com/trushant05/reflexgraph.git
cd reflexgraph
pixi install -e default
pixi run test
pixi run gauntlet
```
:::

::::

## Option B: Standard Python Virtual Environment

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
git clone https://github.com/trushant05/reflexgraph.git
cd reflexgraph
bash scripts/install.sh
source .venv/bin/activate
bash scripts/smoke_test.sh
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
git clone https://github.com/trushant05/reflexgraph.git
cd reflexgraph
bash scripts/install.sh
source .venv/bin/activate
bash scripts/smoke_test.sh
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
git clone https://github.com/trushant05/reflexgraph.git
cd reflexgraph
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
reflexgraph run-gauntlet --out-dir outputs
```
:::

::::

## Option C: Multi-Target Docker Compose (App + Live Docs)

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
cd docker
docker compose up --build
# ReflexGraph Web Dashboard -> http://localhost:8081
# Sphinx Documentation      -> http://localhost:8000
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
cd docker
docker compose up --build
# ReflexGraph Web Dashboard -> http://localhost:8081
# Sphinx Documentation      -> http://localhost:8000
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
Set-Location docker
docker compose up --build
# ReflexGraph Web Dashboard -> http://localhost:8081
# Sphinx Documentation      -> http://localhost:8000
```
:::

::::

## Documentation Environment (Pixi `docs` Feature)

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
pixi run -e docs docs-build
pixi run -e docs docs-serve     # http://localhost:8000
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
pixi run -e docs docs-build
pixi run -e docs docs-serve     # http://localhost:8000
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
pixi run -e docs docs-build
pixi run -e docs docs-serve     # http://localhost:8000
```
:::

::::
