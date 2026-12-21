# Architecture

## System Diagram

```{mermaid}
flowchart TD
    USER[Operator or AI Agent Harness] --> SKILL[skills/reflexgraph/SKILL.md]
    SKILL --> CLI[reflexgraph<br/>src/reflexgraph/cli.py]
    CLI --> CORE[Core Orchestrator<br/>src/reflexgraph/core.py]
    CORE -->|"--mode sim"| SIM[Simulation Driver<br/>src/reflexgraph/drivers/sim.py]
    CORE -->|"--mode hardware --confirm"| HW[Hardware Driver<br/>src/reflexgraph/drivers/hardware.py]
    SIM --> RESULT[RunResult JSON + Artifacts]
    HW --> RESULT
```

## Module Responsibilities

| Component | Path | Responsibility |
| :--- | :--- | :--- |
| **CLI Layer** | `src/reflexgraph/cli.py` | Argument parsing, subcommands, and compact JSON emission. |
| **Core Workflow** | `src/reflexgraph/core.py` | Domain orchestration, validation, and `--confirm` safety gates. |
| **Sim Driver** | `src/reflexgraph/drivers/sim.py` | Zero-hardware digital twin or deterministic replay backend. |
| **Hardware Driver** | `src/reflexgraph/drivers/hardware.py` | Real device / SDK / LAN / sensor integration. |
| **Agent Skill** | `skills/reflexgraph/SKILL.md` | Optional instructions for local AI harnesses (e.g., Perplexity Portable Computer). |
