---
name: reflexgraph
description: Online Real-to-Sim-to-Real failure residual calibration and surgical reflex splicing for 3xSFP + 3xSC datacenter optics insertion on Dell RTX PRO 6000.
---

# ReflexGraph — Agent Skill

## Goal
Run the **ReflexGraph** workflow locally with compact, deterministic CLI calls and explicit safety checks before touching physical hardware.

## Local CLI Commands

1. Check readiness (read-only):
   ```bash
   reflexgraph status --mode sim
   ```
2. Run zero-hardware verification:
   ```bash
   reflexgraph run --mode sim
   ```
3. Run against physical hardware (**requires explicit user confirmation**):
   ```bash
   reflexgraph run --mode hardware --confirm
   ```

## Safety Rules
- Always verify in `--mode sim` before proposing a `--mode hardware` run.
- Never pass `--confirm` without showing the dry-run plan to the user first.
- Keep all telemetry, CAD, and logs local.
