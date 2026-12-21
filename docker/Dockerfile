# syntax=docker/dockerfile:1
# Multi-target Pixi container for ReflexGraph (runtime + Sphinx docs)

FROM ghcr.io/prefix-dev/pixi:latest AS base

LABEL maintainer="Trushant Adeshara <trushant@umich.edu>"
LABEL org.opencontainers.image.title="ReflexGraph"
LABEL org.opencontainers.image.description="Online Real-to-Sim-to-Real failure residual calibration and surgical reflex splicing for 3xSFP + 3xSC datacenter optics insertion."

WORKDIR /app

COPY pixi.toml pyproject.toml README.md VERSION LICENSE ./
COPY assets ./assets
COPY src ./src
COPY scripts ./scripts
COPY skills ./skills
COPY tests ./tests

# ---------------------------------------------------------------------------
# Target 1: runtime — ReflexGraph CLI, physics gauntlet & Obsidian Web UI
# ---------------------------------------------------------------------------
FROM base AS runtime

RUN pixi install -e default

EXPOSE 8081

CMD ["pixi", "run", "serve"]

# ---------------------------------------------------------------------------
# Target 2: docs — Pure-black Sphinx Book Theme documentation server
# ---------------------------------------------------------------------------
FROM base AS docs

COPY docs ./docs
COPY brief ./brief

RUN pixi install -e docs

EXPOSE 8000

CMD ["pixi", "run", "-e", "docs", "docs-serve"]
