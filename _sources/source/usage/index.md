# Usage & Examples

Complete command reference, compact `<450`-token JSON schemas, and worked Real→Sim→Real scenarios for **ReflexGraph**.

## CLI Reference (`reflexgraph`)

Every command emits bounded, deterministic JSON tuned for **Perplexity Portable Computer (`PPLX 27B`)**.

| Command | Key Flags | Behavior |
| :--- | :--- | :--- |
| `reflexgraph status` | `--mode sim\|hardware`, `--engine mujoco\|bart` | Read-only backend, engine, and 96 GB VRAM co-residency check. |
| `reflexgraph scene-init` | `--mode sim\|hardware`, `--out-dir PATH` | Loads captured ZED X Nano 3×SFP+3×SC scene (or live Orin ZED capture) and saves baseline `graph_v0.json`. |
| `reflexgraph list-skills` | *(none)* | Lists the 6 nominal manipulation skills and 4 typed surgical reflex recipes. |
| `reflexgraph validate-graph` | `--graph PATH` | Runs Kahn DAG cycle detection, reachability, skill catalog, and reBot workspace/force bounds checks. |
| `reflexgraph eval-sim` | `--graph PATH`, `--bay ALL\|bay*`, `--perturbation all\|nominal\|p1\|p2\|p3`, `--engine mujoco\|bart` | Evaluates a `PolicyGraph` across nominal and perturbed optics bays. |
| `reflexgraph calibrate-residual` | `--graph PATH`, `--perturbation p1\|p2\|p3` or `--trace PATH`, `--out PATH` | Solves the MAP inverse residual problem reproducing real failure telemetry in sim. |
| `reflexgraph splice-reflex` | `--graph PATH`, `--calibration PATH` or `--fault FAULT`, `--out PATH`, `--no-verify` | Grafts targeted reflex sub-graph onto ONLY the failing node and verifies 0% nominal regression. |
| `reflexgraph run-gauntlet` | `--engine mujoco\|bart`, `--out-dir PATH` | Runs the complete `v0 → v3` 3-perturbation Real→Sim→Real loop and saves graphs, diffs, and report. |
| `reflexgraph deploy` | `--graph PATH`, `--bay bay2_sfp`, `--mode sim\|hardware`, `--confirm` | Compiles guarded `rebotArm_ctrl` ROS2 YAML; **blocks `--mode hardware` without `--confirm`**. |
| `reflexgraph serve` | `--host 0.0.0.0`, `--port 8081`, `--state-dir PATH`, `--export-html PATH` | Launches the zero-CDN Obsidian DAG Diff & Taskboard Web UI (or exports standalone HTML). |

```{toctree}
:maxdepth: 2

examples
components
```
