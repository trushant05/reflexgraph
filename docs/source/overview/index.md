# Overview

> Online Real-to-Sim-to-Real failure residual calibration and surgical reflex splicing for 3xSFP + 3xSC datacenter optics insertion on Dell RTX PRO 6000.

```{margin} Template Tip
Replace the placeholder copy on this page after running `scripts/init_project.py`. See **Usage → UI Components** for copy-ready tabs, dropdowns, admonitions, margin notes, and Mermaid blocks.
```

## Problem Statement

Replace this placeholder with the real-world engineering problem **ReflexGraph** addresses, who experiences it, and why existing solutions fall short.

## Design Goals

- **Local-First & Reproducible:** Runs deterministically out of the box via `--mode sim` with zero external API keys required.
- **Clean Driver Abstraction:** Separates core domain logic (`reflexgraph.core`) from simulation (`drivers.sim`) and physical hardware (`drivers.hardware`).
- **Agent-Friendly CLI:** Compact, bounded JSON output engineered for both human operators and local AI harnesses.

:::{admonition} Dual Execution Modes
:class: tip

Always verify changes with `bash scripts/smoke_test.sh` (`--mode sim`) before enabling `--mode hardware --confirm`.
:::

## Target Environment & Benchmarks

| Metric | Target / Baseline | Measured Result |
| :--- | :--- | :--- |
| Target Hardware | *Replace with target workstation / device* | — |
| Local Model / Runtime | *Replace if applicable (e.g. PPLX 27B / Qwen 3.8 27B)* | — |
| Cloud Credits / External APIs | **0** | **0** |
| End-to-End Runtime (`--mode sim`) | — | *TBD* |
