# Four-pass idea pipeline (schematic improvement)

Use this when the goal is **better ideas**, not more implementation tickets.

| Pass | Worker | Job | Output location |
|------|--------|-----|-----------------|
| **1 — Scout** | **URANIA** (+ CLOTHO for organ coverage) | Read whole-picture + realization + `core/neura_os/`; propose how each organ could be *more itself* | `docs/design/rationale/PASS-1-IDEATION-*.md` |
| **2 — Brainstorm** | **BRAINSTORMER** → **EVOLVER×15** (design lane genesis) or legacy **MOMUS** + CRITIC-A/B | Temp idea refined 15 passes, then integration team | `docs/design/temp/IDEA-*.md` |
| **3 — Mechanist** | **DETAIL** + **PRAGMA** | Turn surviving ideas into mechanistic truth: states, queues, gates, data shapes, failure modes | `docs/design/rationale/PASS-3-MECHANISTIC-*.md` |
| **4 — Schematic writer** | **DESIGNER** + **FORMATTER** | Write Layer B (`MECHANISTIC-SCHEMATICS.md`) + Layer C (`DESIGN-OUTPUT-SCHEMATIC.md`); prose deltas optional | `docs/design/MECHANISTIC-SCHEMATICS.md`, `docs/output/` |

**Handoff chain:** URANIA → MOMUS → DETAIL → DESIGNER → VALIDATOR → HANDOFF → DESIGNER (merge doctrine) → [Hands wave 2 loop] → HANDOFF (build package).

**Autonomy:** See `ROUTING-AUTONOMY.md` — workers pick the next step and continue; no “your call” forks.

**Write format (mandatory):** `SCHEMATIC-WRITE-DEFAULT.md` — all new pass outputs use `mermaid`+`yaml`; never new `text`-only schematics.

**Build lane** receives HANDOFF package only; implementation still follows packets + proof bars.
