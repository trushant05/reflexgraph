# Troubleshooting & FAQ

## `deploy --mode hardware` Returns `"status": "blocked"` (Exit Code 2)

This safety gate is intentional. Physical motion on the **Seeed Studio reBot Arm** is strictly blocked until you inspect the validated `PolicyGraph` diff and zero-regression gate verdict, then explicitly pass `--confirm`.

## `status` Shows `"vram_source": "simulated_rtx_pro_6000_profile"`

On laptops or CI containers without `nvidia-smi`, `probe_gpu_vram()` automatically falls back to a clearly labeled Dell Pro Max T2 RTX PRO 6000 (96 GB ECC) co-resident memory profile. On an NVIDIA Linux/Windows workstation with drivers installed, it reports live `nvidia-smi` memory and utilization readings automatically.

## Using Upstream UC Berkeley + NVIDIA BART (`--engine bart`)

Set `BART_HOME` (or `ROBOSIMSTUDIO_URL`) in `.env` on your Dell RTX PRO 6000 host and pass `--engine bart`. If BART is not installed on a judge's laptop, ReflexGraph exports the exact BART `graph-as-policy` JSON schema (`to_bart_graph_spec()`) and cleanly bridges execution to the deterministic local contact solver so evaluation never crashes.

## Documentation Still Displays Light Mode

`sphinx-book-theme` caches your prior mode toggle in browser `localStorage`. Clear it once in DevTools Console to pick up the default pure-black Obsidian theme:

```js
localStorage.removeItem("theme");
location.reload();
```

## Rebuilding Docs From Scratch

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
pixi run -e docs docs-build
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
pixi run -e docs docs-build
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
pixi run -e docs docs-build
```
:::

::::
