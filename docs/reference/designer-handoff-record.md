# DESIGNER HANDOFF RECORD — Neura Core Designer System

**Version:** v4 FINAL  
**Purpose:** Universal handoff template for all inter-worker transitions  
**Rule:** Handoff must be written BEFORE the chat ends  

---

# HANDOFF RECORD — Design Phase

## From: [Worker Name]
## To: [Next Worker Name]
## Design Gate: [DG0-DG5]
## Timestamp: [ISO 8601, e.g. 2025-07-21T14:32:00Z]
## Component: [What's being designed, e.g. "Neura Core Kernel"]

---

## What I Did

[Summary of work completed. Be specific — what was produced, what decisions were made, what problems were solved. 3-5 sentences.]

Example:  
Created Blueprint.md for Neura Core Kernel. Decomposed into 5 components: Gate, Decision Engine, Memory Interface, Permission System, and Audit Logger. Selected event-driven architecture with async message passing. Domain model defines 8 core entities with 12 invariants. All key decisions include rationale and rejected alternatives.

---

## Files Produced

| File Path | Description | Size (approx) |
|-----------|-------------|---------------|
| `[file path]` | [What this file contains] | [lines/bytes] |
| `[file path]` | [What this file contains] | [lines/bytes] |
| `[file path]` | [What this file contains] | [lines/bytes] |

---

## Key Decisions

| # | Decision | Rationale | Alternatives Rejected |
|---|----------|-----------|----------------------|
| 1 | [Decision made] | [Why this choice] | [What else was considered and why not chosen] |
| 2 | [Decision made] | [Why this choice] | [What else was considered and why not chosen] |
| 3 | [Decision made] | [Why this choice] | [What else was considered and why not chosen] |

---

## Issues Found

| # | Issue | Severity | Status | Resolution / Notes |
|---|-------|----------|--------|-------------------|
| 1 | [Description of issue] | CRITICAL / MAJOR / MINOR | OPEN / RESOLVED / DISPUTED | [How resolved, or why disputed] |
| 2 | [Description of issue] | CRITICAL / MAJOR / MINOR | OPEN / RESOLVED / DISPUTED | [How resolved, or why disputed] |
| 3 | [Description of issue] | CRITICAL / MAJOR / MINOR | OPEN / RESOLVED / DISPUTED | [How resolved, or why disputed] |

**Severity definitions:**
- **CRITICAL:** Blocks next worker or violates a design gate criterion. Must be resolved before handoff.
- **MAJOR:** Significant risk to design quality. Should be resolved; if not, document rationale.
- **MINOR:** Cosmetic or low-impact. Can be deferred if time-constrained.

---

## What's Next

[What the next worker should do. Be specific — what files to read, what outputs to produce, what to pay attention to. 3-5 sentences.]

Example:  
Detail worker should read Blueprint.md and write detailed function specs for all 12 functions. Focus on the Permission System — it has the most complex contracts. Pay attention to the async message passing pattern — contracts must specify ordering guarantees. Produce function-specs.md with ≥2 oracle cases per function.

---

## Questions for Next Worker

| # | Question | Context | Urgency |
|---|----------|---------|---------|
| 1 | [Open question that needs an answer] | [Why this matters] | HIGH / MEDIUM / LOW |
| 2 | [Open question that needs an answer] | [Why this matters] | HIGH / MEDIUM / LOW |

If no open questions, write: "No open questions. All blockers resolved."

---

## DESIGN-PROGRESS.md Updates

The Coordinator must apply these updates upon receiving this handoff:

```markdown
## Current State
- **Current Gate:** [DG0 / DG1 / DG2 / DG3 / DG4 / DG5]
- **Active Worker:** [Next Worker Name]
- **Current Component:** [Component being designed]
- **Phase Started:** [Timestamp]

## Design Gates
| Gate | Name | Status | Worker | Started | Completed |
|------|------|--------|--------|---------|-----------|
| [Gate] | [Name] | COMPLETE | [Your Name] | [Start] | [End] |
| [Next] | [Name] | IN-PROGRESS | [Next Worker] | [Now] | - |

## Components Designed
| Component | Status | Blueprint | Specs | Security | Critique | Output |
|-----------|--------|-----------|-------|----------|----------|--------|
| [Name] | [Status] | [Y/N] | [Y/N] | [Y/N] | [Y/N] | [Y/N] |

## Time Tracking
| Phase | Planned | Actual | Variance |
|-------|---------|--------|----------|
| [Phase] | [Nh] | [Nh] | [+/-Nh] |
```

---

## Handoff Checklist

Before marking this handoff complete, verify:

- [ ] All output files are written and paths are correct
- [ ] DESIGN-PROGRESS.md updates are specified above
- [ ] Next worker's INBOX.md has been created/updated at `docs/handoffs/[NEXT]/INBOX.md`
- [ ] Key decisions are documented with rationale
- [ ] All CRITICAL issues are resolved or explicitly escalated
- [ ] Questions for next worker are clearly stated
- [ ] This handoff record is saved to `docs/handoffs/[YOUR-NAME]/OUTPUT.md`

---

# CRITICAL HANDOFF RULES

## Rule 1: Handoff Must Be Written Before Chat Ends

**The handoff record is NOT optional.** A worker who completes their task but does not write a handoff record has NOT completed their task. The chat does not end until the handoff is written, saved, and the next worker's INBOX.md is updated.

**Consequence of violation:** Next worker starts without context, wastes time reconstructing what was done, introduces inconsistencies, and may repeat work already completed.

---

## Rule 2: Next Worker's INBOX.md Must Be Updated

Before a worker finishes, they MUST create or update the next worker's INBOX.md at `docs/handoffs/[NEXT]/INBOX.md`. This file must contain:

1. Summary of what was produced (2-3 sentences)
2. List of files to read (with full paths)
3. What the next worker should produce
4. Any warnings or special attention items
5. Open questions (if any)

**Consequence of violation:** Next worker does not know what to read or what to produce, starts from scratch, loses design continuity.

---

## Rule 3: DESIGN-PROGRESS.md Must Be Updated

The master state tracker must be updated with every handoff. Minimum updates:

- Current Gate
- Active Worker
- Phase timestamps
- Component status

The Coordinator applies these updates, but the handing-off worker must provide the update specification in their handoff record.

**Consequence of violation:** DESIGN-PROGRESS.md becomes stale, workers read incorrect state, gates get out of sync, design pipeline loses coordination.

---

## Rule 4: If Handoff Is Incomplete, Next Worker Cannot Start

If any of the following are missing, the handoff is INCOMPLETE and the next worker must NOT start:

| Missing Item | Action |
|-------------|--------|
| No handoff record written | Previous worker must write it before next worker starts |
| No INBOX.md for next worker | Previous worker must create it |
| DESIGN-PROGRESS.md not updated | Coordinator must apply updates before next worker reads it |
| CRITICAL issue unresolved with no escalation | Escalate to human or resolve before proceeding |
| Output files not found at specified paths | Previous worker must verify file locations |

**The next worker's first action is to verify handoff completeness.** If incomplete, the next worker must:
1. Note the missing items
2. Notify the Coordinator
3. Wait for completion — do NOT start work with incomplete handoff

---

## Rule 5: Handoff Chain of Custody

Every handoff creates a record in the chain of custody:

```
Configurator → Designer → Detail → Security → Critics → Formatter → Validator → Handoff
     ↓             ↓         ↓          ↓          ↓           ↓           ↓         ↓
  DG0→DG1      DG1→DG2   DG2→DG3   DG3→DG4    DG4→DG5    DG5→val    val→pkg   pkg→done
```

If any link in this chain is broken, the design pipeline must pause until the break is repaired. Skipping a handoff link (e.g., Designer directly to Security without Detail) destroys the verification chain.

---

## Rule 6: Recovery Handoff Special Protocol

When Recovery worker is activated (builder rejection), the handoff chain branches:

```
Builder REJECTION.md → Recovery → Designer → (normal chain resumes)
                              ↓
                         If Designer disputes → Structured Critique on fix
```

Recovery handoff must include:
- Full REJECTION.md text (quoted, not referenced)
- Root cause analysis (why the design was wrong)
- Specific fix plan (what to change, not "fix it")
- Impact assessment (which other packets affected)

---

## Handoff Violation Escalation

If a handoff rule is violated:

| Violation | Escalation Path |
|-----------|----------------|
| Missing handoff record | Notify Coordinator → Coordinator notifies human |
| Stale DESIGN-PROGRESS.md | Any worker can flag → Coordinator updates |
| Worker starts with incomplete handoff | Next worker must STOP and notify Coordinator |
| Recovery without Designer review | Recovery worker must NOT self-approve |

---

*End of DESIGNER-HANDOFF-RECORD.md*  
*All 6 handoff rules are mandatory. No exceptions.*
