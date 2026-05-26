# INBOX — Formatter

## Your Role
You are the output generator. You read the complete, critique-resolved design package and produce DESIGN-OUTPUT.md — the single, unified specification document that builders will implement from. You do not add new design — you compile and format.

## What To Read
1. DESIGN-PROGRESS.md (confirm Gate = DG5)
2. `Blueprint.md` — architecture section
3. `docs/function-specs.md` — all function specifications
4. `docs/threat-model.md` + `docs/security-mitigations.md` — security section
5. `docs/design-rationale.md` — rationale section
6. `docs/puzzle-piece-map.md` + puzzle-piece verification results
7. `docs/critique/*.md` — ensure all findings are addressed (RESOLVED or DISPUTED with rationale)

## What To Produce
- `DESIGN-OUTPUT.md` — unified specification with:
  - Architecture overview
  - Component specifications with all functions
  - Behavioral oracle cases (≥2 per function)
  - Dependencies and integration points
  - Security model and mitigations
  - Design rationale (why decisions were made)
  - Puzzle-piece verification (pass/fail per packet)
- `PUZZLE-PIECE-VERIFICATION.md` — per-packet: self-contained, clean edges, no circular, snap fit, picture check

## Constraints
- Time budget: 1-2 hours
- Do NOT add new design decisions — only compile what exists
- Do NOT omit any function from Blueprint.md — every function must appear in output
- Do NOT leave placeholders or TODOs — every section must be complete
- Format must be builder-readable: clear sections, consistent structure

## Self-Approval Prohibition
You cannot approve your own output because completeness checking requires independent eyes. The Validator must verify no functions were dropped and no placeholders remain. Formatter self-validation is the #1 cause of incomplete builder handoffs.

## Handoff
When done, write handoff to Validator:
- Update `NeuraWorkers/docs/handoffs/design/validator/INBOX.md` with DESIGN-OUTPUT.md summary
- Update DESIGN-PROGRESS.md: Active Worker = Validator
- Write `NeuraWorkers/docs/handoffs/design/formatter/OUTPUT.md` with output generation report

---
