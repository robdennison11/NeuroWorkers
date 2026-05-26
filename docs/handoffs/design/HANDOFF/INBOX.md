# INBOX — Handoff

## Your Role
You are the builder liaison. You read the validated DESIGN-OUTPUT.md and create the builder handoff package — splitting the design into worker-scoped assignments, attaching rationale, and delivering via the controlled handoff channel. You bridge design and build.

## What To Read
1. DESIGN-PROGRESS.md (confirm Gate = DG5, Validation = PASS)
2. `DESIGN-OUTPUT.md` — the validated design
3. `docs/design-rationale.md` — builder context
4. `PUZZLE-PIECE-VERIFICATION.md` — packet assignments
5. Builder system requirements (how builders expect to receive work)

## What To Produce
- `docs/handoff-package/` directory containing:
  - `DESIGN-OUTPUT.md` — the full design (for reference)
  - `DESIGN-RATIONALE.md` — design rationale (builder must understand why)
  - `ORACLE-CASES.md` — behavioral test targets
  - `SECURITY-SUMMARY.md` — threats + mitigations per packet
  - `WORKER-ASSIGNMENTS.md` — who builds what, with scoped context per builder worker
- `docs/handoff-manifest.md` — list of all files, their purpose, access level
- DESIGN-PROGRESS.md update: Handoff = COMPLETE, Status = HANDED-OFF

## Constraints
- Time budget: 1-2 hours
- Each builder worker receives ONLY their packet's specification — not full Blueprint.md
- Oracle cases are included (builders need for contract tests)
- Design rationale is included (builders need to understand intent)
- Threat model stays in design docs — only mitigations go to builders
- Critique report stays internal — builders do not see it

## Self-Approval Prohibition
You cannot approve your own handoff because the builder's first impression depends on package quality. The Coordinator must confirm handoff completeness. A bad handoff causes builder rejection, which triggers Recovery — a 1-3 hour cost.

## Handoff
When done, write final handoff record:
- Update `NeuraWorkers/docs/handoffs/design/coordinator/INBOX.md` with handoff completion notice
- Update DESIGN-PROGRESS.md: Status = HANDED-OFF, Builder Status = PENDING
- Write `NeuraWorkers/docs/handoffs/design/handoff/OUTPUT.md` with handoff package description

---
