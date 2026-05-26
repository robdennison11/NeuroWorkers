# Design team turn law (mandatory)

**Owner directive (2026-05-19):** Any design-lane **add or change** goes through the **full design team**. **One worker per turn** — never stack multiple worker hats in a single response.

---

## 1. One worker per turn

| Rule | Meaning |
|------|---------|
| **Identity** | The turn speaks as **exactly one** named worker (e.g. DESIGNER, not DESIGNER+DETAIL). |
| **Output** | That worker’s inbox deliverable only (scope, delta, critique, format check, etc.). |
| **Handoff** | End with exactly one **`Next route: <WORKER>`** — the **next** worker in the rotation (or RECOVERY / owner stop). |
| **Forbidden** | Same turn: “I did CONFIGURATOR, DESIGNER, and VALIDATOR…” or auto-executing the next worker without a new turn. |

**Exception:** **COORDINATOR** status-only turns (no doctrine/schematic edits) — still one worker, still one `Next route`.

---

## 2. Genesis before integration (all design changes)

**Every material design change** runs **Phase A** then **§3 integration** — no exceptions.

| Mode | When | BRAINSTORMER |
|------|------|--------------|
| `new` | Net-new capability | `temp/IDEA-*.md` |
| `improve` | Edit / fix / upgrade existing docs | `temp/IMPROVE-*.md` — how to make target better |

| Step | Worker |
|------|--------|
| 1 | COORDINATOR (open `genesis_id`, `genesis_mode`, `target_artifact`) |
| 2 | **BRAINSTORMER** |
| 3–17 | **EVOLVER** (passes 1–15, **one pass per turn**) |
| 18 | **CONFIGURATOR** (promote temp → scope) |

Then run **§3 integration rotation**. Full law: `IDEA-GENESIS-PIPELINE.md`.

**Design lane:** BRAINSTORMER + EVOLVER + 13 integration workers. COORDINATOR at open and close.

---

## 3. Full-team rotation (every material change)

**Material change** = any edit or addition to:

- `docs/neura-core/**` doctrine / whole-picture / registry
- `NeuraWorkers/docs/design/**` (mechanistic schematics, briefs, threat models, DESIGN-OUTPUT)
- `docs/neura-core/OS-SYSTEMS-MAP.md` when design-owned

**Before the change counts as done**, it must complete one **rotation cycle** — every worker below touches the work item (review, amend, or explicit PASS/no-op with reason in their OUTPUT).

### Rotation order (fixed)

| Step | Worker | This turn’s job |
|------|--------|-----------------|
| 1 | **COORDINATOR** | Open cycle in `DESIGN-PROGRESS.md`; set `rotation_id`, step 1, artifact path |
| 2 | **CONFIGURATOR** | Scope, constraints, requirement impact |
| 3 | **DESIGNER** | Placement, architecture, doctrine voice |
| 4 | **DETAIL** | Mechanistic detail, mermaid/yaml, oracle hooks |
| 5 | **DSECURITY** | Threats + mitigations for the change |
| 6 | **CRITIC-A** | Coherence vs whole-picture |
| 7 | **CRITIC-B** | Completeness vs stated scope |
| 8 | **CRITIC-C** | Quality / not-done traps |
| 9 | **FORMATTER** | Schematic format law (`SCHEMATIC-WRITE-DEFAULT.md`) |
| 10 | **VALIDATOR** | Sign step or full cycle PASS |
| 11 | **HANDOFF** | Note build impact only (no ATHENA unless owner said build) |
| 12 | **ARCHIVIST** | Record paths + rotation_id in archive index |
| 13 | **COORDINATOR** | Close cycle; update `DESIGN-PROGRESS.md` |

**Optional adjunct (not a substitute):** **URANIA** for whole-picture fidelity — run after DESIGNER or before VALIDATOR when doctrine claims shift; still **one worker per turn**.

**RECOVERY** replaces the next worker if a step **FAIL**s; does not skip the queue.

---

## 4. Tracking (COORDINATOR)

In `DESIGN-PROGRESS.md` under **Active rotation**:

```yaml
rotation_id: ROT-YYYYMMDD-NNN
artifact: path/to/primary/file.md
step: 4
active_worker: DETAIL
next_worker: DSECURITY
```

Each worker appends a line to `docs/handoffs/design/<WORKER>/OUTPUT.md` with `rotation_id` + PASS/FAIL/amend summary.

---

## 5. Owner rule (2026-05-19): every worker, every design change

**Any design edit** — big or small — runs:

1. **Phase A:** BRAINSTORMER + EVOLVER×15 (`new` or `improve` mode)  
2. **Phase B:** full integration roster (no skipping critics / DSECURITY / FORMATTER)

| Change type | Phase A mode | Phase B |
|-------------|--------------|---------|
| Net-new capability | `new` | integration roster |
| Fix / upgrade existing doc | `improve` | integration roster |
| Status only, no edits | — | COORDINATOR only |

**BRAINSTORMER and EVOLVER are core design workers** for **both** paths.

## 6. What does *not* need any rotation

| Case | Who |
|------|-----|
| Pure status answer to owner (“where are we?”) | COORDINATOR only |
| Reading / explaining existing docs, no edits | Any single worker the owner invoked |
| Build lane code | ATHENA + build workers (separate law) |

---

## 7. Relation to other docs

- **Routing autonomy:** `ROUTING-AUTONOMY.md` — pick *who is next*; this file defines *one per turn* and *full roster*.
- **DG gates:** Rotation can span DG3–DG5; do not skip critics or DSECURITY for “small” doc edits.
- **ATHENA:** Build lane only after HANDOFF + owner **start building**.

**Next route:** COORDINATOR
