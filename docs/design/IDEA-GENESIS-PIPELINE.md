# Idea genesis pipeline — BRAINSTORMER → EVOLVER → integration team

**Owner directive (2026-05-19):** **BRAINSTORMER** and **EVOLVER** run for **both** net-new ideas **and** improvements to existing design/doctrine — then the full integration team applies the result.

---

## Why this exists

The integration roster **implements and hardens**. It does not reliably **invent** or **re-imagine** fixes. Phase A always produces a temp artifact; Phase B writes canonical docs.

---

## Two genesis modes (both use EVOLVER × 15)

| Mode | Command | Temp file | BRAINSTORMER job |
|------|---------|-----------|------------------|
| **new** | `open genesis` | `temp/IDEA-<id>.md` | Revolutionary new body system |
| **improve** | `open improve` | `temp/IMPROVE-<id>.md` | Read **target artifact**; propose how to make it **smarter / more revolutionary / more honest** |

**Rule:** Temp files are **not canonical**. Nothing in `docs/neura-core/**` until Phase B integration.

---

## Phase A — Genesis (temp only) — **always** for any design change

| Step | Worker | Job |
|------|--------|-----|
| 1 | **COORDINATOR** | Open `genesis_id`, `genesis_mode`, `target_artifact`; `evolver_pass: 0` |
| 2 | **BRAINSTORMER** | Create temp (IDEA or IMPROVE template) |
| 3–17 | **EVOLVER** | **One pass per turn** — passes 1–15 on the same temp file |
| 18 | **CONFIGURATOR** | Promote temp → scoped requirements for integration |

### BRAINSTORMER mandate (both modes)

- **new:** Revolutionary-but-buildable body systems — not safe paraphrase.
- **improve:** Must read the **existing** file/section first; output **concrete deltas** (what to add, cut, reframe) — not “looks fine.”
- Both: primary organ owner, falsifier, anti prompt-tricks / fake AGI / new sovereign agents.
- Read whole-picture + `MECHANISTIC-SCHEMATICS.md` before writing.

### EVOLVER mandate (15 passes)

Each turn = **exactly one pass** (`evolver_pass` increments 1→15).

**Every pass, same job:**

1. Read the **full** temp file end-to-end.
2. Ask: **“How can I make this better?”**
3. Make it better **in this turn** — one focused edit sweep (add, cut, sharpen, fix contradictions).
4. Log **what you actually improved** in Pass log — not a pre-planned “next pass theme.”
5. `Next route: EVOLVER` until pass 15, then `Next route: CONFIGURATOR`.

**Intensity curve (organic):** early passes = big structural wins; middle = proof, ownership, security; **late passes = nitty-gritty** (ids, yaml, duplicates, loose words). The doc should get **pickier**, not **longer**, by pass 15.

**Forbidden:** collapsing 15 passes into one turn; mechanical theme rotation without reading what the doc needs; deferring obvious fixes to “a later pass.”

---

## Phase B — Integration (canonical docs)

After CONFIGURATOR promotes scope, run the **integration rotation** (existing law):

```text
DESIGNER → DETAIL → DSECURITY → CRITIC-A → CRITIC-B → CRITIC-C
  → FORMATTER → VALIDATOR → HANDOFF → ARCHIVIST → COORDINATOR
```

CONFIGURATOR already ran in Phase A step 18 — do **not** repeat unless scope changed materially.

This is where the team **figures out how it actually works**: mechanistic schematics, threat model, critics, validator sign-off.

---

## MOMUS / four-pass pipeline

| Old | New |
|-----|-----|
| MOMUS pass-2 brainstorm | **BRAINSTORMER** for design-lane genesis (deeper, temp artifact) |
| MOMUS | Still available in **build ring 3** / optional adjunct — not a substitute for EVOLVER×15 |

---

## Tracking (`DESIGN-PROGRESS.md`)

```yaml
genesis_id: GEN-20260519-001
temp_artifact: NeuraWorkers/docs/design/temp/IDEA-GEN-20260519-001.md
phase: genesis | integration
evolver_pass: 7   # 0 before BRAINSTORMER; 1-15 during EVOLVER; 16 = done
active_worker: EVOLVER
next_worker: EVOLVER   # or CONFIGURATOR when pass == 15 complete
```

---

## Owner commands

| Command | Action |
|---------|--------|
| `open genesis` / `new idea` | COORDINATOR opens Phase A |
| `continue genesis` | Resume at `evolver_pass` + 1 |
| `promote genesis` | Force CONFIGURATOR after pass 15 |

**Next route:** COORDINATOR
