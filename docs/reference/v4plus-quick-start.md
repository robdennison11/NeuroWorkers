# Neura Core v4+ — Quick Start

> "Drop these files into your project. Done."

---

## Step 1: Copy the .cursorrules block (1 minute)

Open `CURSORRULES-BLOCK.md`. Copy everything between the fences. Paste it into your existing `.cursorrules` file. Save.

That's it. Cursor now knows about all 13 workers, 7 protocols, 10 innovations, hard blocks, and evidence standards.

## Step 2: Drop in the scripts (30 seconds)

Copy the 3 Python files from `scripts/` into your project's `/scripts/` folder:

```bash
cp scripts/*.py /your-project/scripts/
```

Run them any time:
```bash
python scripts/check_shallow.py    # Catches empty bodies, constant returns, TODOs
python scripts/check_behavior.py   # Catches pass-through functions, flat code
python scripts/check_vision.py     # Catches vision drift, unenforced invariants
```

These are **optional accelerators** — the system works without them. They catch what workers might miss.

## Step 3: Read the spec (20 minutes, optional)

`00-MASTER-SPEC-v4-PLUS.md` is the full specification. Read:
- **Section 1** (Executive Summary) — 2 minutes
- **Section 5** (The 13 Workers) — 5 minutes
- **Section 7** (The 7-Stage Packet Lifecycle) — 5 minutes
- **Appendix A** (Quick Reference Cards) — 2 minutes

That's all you need to operate the system. The rest is reference.

## Step 4: Bootstrap (Day 1)

Follow the bootstrap in **Section 26** of the spec (page 1 of the spec file):

| Day | What You Do | Output |
|-----|-------------|--------|
| 1 | Create `/docs/` structure, copy spec, copy scripts | Directory structure |
| 2 | Create 9 Ring 1 worker identity files | `/docs/workers/*.md` |
| 3 | Create 4 Ring 2+3 worker identity files | `/docs/workers/*.md` |
| 4 | Create 19 template files | `/docs/templates/*.md` |
| 5-6 | Run a test packet through all 7 stages | 19 artifact files |
| 7 | Run first STRIKE exercise | `GATE-HARDNESS-REPORT.md` |

**Total bootstrap time: 1 week.**

## The 7-Stage Lifecycle (One Line Per Stage)

```
Stage 0: Urania checks vision alignment → VISION-PARITY-AUDIT.md
Stage 1: Hephaestus writes pre-mortem + oracle cases → PRE-MORTEM-OBITUARY.md
Stage 2: Hephaestus builds + SDC declarations → code + tests + SDC
Stage 3: 7 challenge rounds (R3=SIC, R7=FSP) → GC-CHALLENGE-RESULTS.md
Stage 4: Argus verifies (SDC+ARF+A7+AFS+SIC+A4) → MPV-VERDICT.md [HARD BLOCK]
Stage 5: Harmonia runs BW + CSP → SHOCK-VERDICT.md
Stage 6: Urania final vision check → VISION-FINAL-CHECK.md
Stage 7: Owner accepts + Nothing-Lacking Audit → PACKET-ACCEPTANCE.md
```

**3 human gates:** Stage 0 (vision), Stage 4 (mature power), Stage 7 (final acceptance).

**Time per packet:** ~3-5 hours of worker time, ~30-45 minutes of your time.

## The 10 Innovations (What v4+ Adds)

| Innovation | Catches | Stage |
|------------|---------|-------|
| ARF (Adversarial Replay 4V) | Constant-return stubs | 4 |
| FSP (Forced Scenario + Predicted Trace) | Builder faking understanding | 3 R7 |
| SDC (State Delta Chain) | Phantom integration | 2+4 |
| A7 (Behavioral Oracle) | Wrong outputs | 1+4 |
| AFS (Anti-Flattening Score) | Flat implementations | 4 |
| SIC (Semantic Invariant Check) | "Mentioned but not enforced" | 3+4 |
| A4 (Mature Power Nullification) | Unverified mature powers | 4 |
| A1 (Pass-Through Injection) | Fake tests | Monthly |
| BW (Body Walkthrough) | Phantom organs | 5 |
| CSP (Cross-Organ State Propagation) | State pooling | 5 |

## Hard Blocks (Never Overridable)

```
X Argus Mature Power: FAIL
X Argus ARF: STUB >50% elements
X Argus AFS: FLAT on critical function
X Argus A7: Critical oracle wrong
X Argus SIC: NONE on critical invariant
X Apate A4: >50% UNVERIFIED
X Aegis Security: CRITICAL
X Urania Vision: BLOCK
X Sophia Shrinkage: BLACK
```

If you hit one of these, you STOP and fix the issue. No override possible.

## Need Help?

- **Full spec:** `00-MASTER-SPEC-v4-PLUS.md` — everything is in there
- **Authority matrix:** `governance/WORKER-AUTHORITY-MANIFEST.md`
- **Worker schematics:** `workers/DEEP-SCHEMATIC-*.md`
- **Protocol details:** `governance/*-PROTOCOL.md`

---

*"The best system is not the one with the most checks, but the one where no single failure can allow shallow implementation to pass." — v4+*
