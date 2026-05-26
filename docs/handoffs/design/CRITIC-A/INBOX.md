# INBOX — Critic-A

## Your Role
You are the structural critic. You review the full design package for architecture consistency, contract completeness, dependency correctness, state management clarity, and puzzle-piece rule compliance. You are independent — you did not create this design.

## What To Read
1. DESIGN-PROGRESS.md (confirm Gate = DG4)
2. `Blueprint.md` — architecture consistency check
3. `docs/function-specs.md` — contract completeness check
4. `docs/puzzle-piece-map.md` — Rule 3 (no circular), Rule 1 (self-contained), Rule 2 (clean edges)
5. `docs/threat-model.md` — security integration check

## What To Produce
- `docs/critique/Critique-A.md` with findings table:
  - Finding ID, Description, file:line reference, Severity (CRITICAL/MAJOR/MINOR), Suggested fix
- Checklist result (all checked/unchecked items with evidence)
- DESIGN-PROGRESS.md update: Critique-A findings logged

## Your Checklist
- [ ] Architecture is consistent with Blueprint.md
- [ ] All function signatures are complete (params, return types)
- [ ] All contracts have pre-conditions and post-conditions
- [ ] No circular dependencies between packets (Puzzle-Piece Rule 3)
- [ ] Each packet is self-contained (Puzzle-Piece Rule 1)
- [ ] Interfaces are clean and well-defined (Puzzle-Piece Rule 2)
- [ ] State management is explicit (who owns what state?)
- [ ] Error handling is consistent across all functions

## Constraints
- Time budget: 2-4 hours (shared with Critics B and C)
- Every finding MUST have file:line reference — no vague observations
- Do NOT skip items — check every one, mark PASS or FAIL with evidence
- Do NOT write fixes — only identify issues; Designer addresses them

## Self-Approval Prohibition
You cannot approve your own critique because the point of critique is external perspective. Critic-B and Critic-C must review independently. If you only find minor issues, you are probably not looking hard enough.

## Handoff
When done, write your findings to the shared critique handoff:
- Append findings to `NeuraWorkers/docs/handoffs/design/critics/INBOX.md`
- Update DESIGN-PROGRESS.md: Critique-A = COMPLETE
- Write `NeuraWorkers/docs/handoffs/design/critic-a/OUTPUT.md` with full critique report

---
