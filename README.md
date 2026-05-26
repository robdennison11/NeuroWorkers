# NeuroWorkers — portable worker team

Drop-in **design + build + brainstorm** coordination for any codebase.

## Quick start

```bash
# From your project root (parent of this folder):
./NeuroWorkers/install.sh .

# Or copy/symlink as NeuraWorkers (recommended for compatibility):
ln -s NeuroWorkers NeuraWorkers
python3 NeuraWorkers/setup_neura.py --health-check
python3 NeuraWorkers/bootstrap_full_system.py
```

## Commands

| Goal | Say |
|------|-----|
| New idea | `open genesis` → `Be BRAINSTORMER, check your inbox` |
| Improve design | `open improve` → `Be BRAINSTORMER, check your inbox` |
| Refine (15 passes) | `Be EVOLVER, check your inbox` |
| Start design cycle | `Be CONFIGURATOR, check your inbox` |
| Coordinate build | `Be ATHENA, check your inbox` |

Read **`FULL-SYSTEM.md`** and **`PORTABLE.md`**.

## Layout

- `setup_neura.py` / `bootstrap_full_system.py` — install & scaffold
- `docs/handoffs/` — 42 build workers + 15 design workers (incl. BRAINSTORMER, EVOLVER)
- `docs/design/IDEA-GENESIS-PIPELINE.md` — brainstorm law
- `docs/reference/` — activation prompts & swarm maps
- `skills/brainstorming/` — Cursor skill (optional)
- `cursor/` — rule template for Cursor IDE
