# Portable transplant guide

## What this package is

**Functional worker system only** — not Neura Core packet state, gap matrices, or project-specific validation artifacts.

Includes:
- **Design lane** (15 workers): BRAINSTORMER → EVOLVER×15 → CONFIGURATOR → … → HANDOFF
- **Build lane** (42 workers): ATHENA-coordinated rings + extended swarm
- **Setup**: `setup_neura.py`, `bootstrap_full_system.py`, `install.sh`
- **Protocols**, **templates**, **reference library**, **portable scripts**

## Install into a project

1. Copy or clone this folder to `<project>/NeuroWorkers` (or `NeuraWorkers`).
2. Run `./NeuroWorkers/install.sh` from project root.
3. Optional Cursor: `./NeuroWorkers/cursor/install.sh`
4. Point doctrine: edit `HUMAN-DIRECTION.md` at project root.

## Folder name

`setup_neura.py` recognizes `NeuroWorkers` and `NeuraWorkers`. Symlink if tools expect `NeuraWorkers`.

## What you must provide

| Artifact | Purpose |
|----------|---------|
| `HUMAN-DIRECTION.md` | Owner north star |
| `<doctrine>/` | Architecture source of truth (your paths) |
| `packets/` or handoff packages | Per-unit build scope (optional) |

## Genesis (brainstorm)

See `docs/design/IDEA-GENESIS-PIPELINE.md`. Temp files under `docs/design/temp/` only until CONFIGURATOR promotes.

## GitHub

Clone: `git clone <your-repo-url> NeuroWorkers`
