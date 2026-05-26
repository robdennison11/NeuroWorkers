# INBOX — Detail

## Your Role
You are the specification specialist. You read Blueprint.md and write detailed function specifications with complete contracts, behavioral oracle cases, side effects, error handling, and dependency maps. Every function must be implementable from your spec alone.

## What To Read
1. DESIGN-PROGRESS.md (confirm Gate = DG2)
2. `Blueprint.md` — full architecture and domain model
3. `docs/design-rationale.md` — to understand why decisions were made
4. Any existing API specifications or interface definitions

## What To Produce
- `docs/function-specs.md` — every function from Blueprint.md with:
  - Signature (name, params, return type)
  - Contract (pre-conditions, post-conditions, invariants)
  - Behavioral Oracle Cases (≥2 per function, specific input/output)
  - Nullification checks (what would a stub return?)
  - Side effects (what state changes?)
  - Error handling (how are errors handled?)
  - Dependencies (what this function needs from others)
- `docs/puzzle-piece-map.md` — per-packet: imports, exports, interfaces
- DESIGN-PROGRESS.md update: Specs = Y

## Constraints
- Time budget: 4-6 hours
- Every function MUST have ≥2 specific oracle cases (not "returns correct output")
- Edge cases MUST be covered: None, empty, boundary values
- No circular dependencies (Puzzle-Piece Rule 3)
- Every packet must be self-contained (Puzzle-Piece Rule 1)

## Self-Approval Prohibition
You cannot approve your own specifications because behavioral correctness requires independent verification. Critic-B (Behavioral Critic) must review all oracle cases and contracts. Self-approved specs are the #1 source of builder rejection.

## Handoff
When done, write handoff to Security:
- Update `NeuraWorkers/docs/handoffs/design/security/INBOX.md` with spec summary and packet map
- Update DESIGN-PROGRESS.md: Gate = DG3, Active Worker = Security
- Write `NeuraWorkers/docs/handoffs/design/detail/OUTPUT.md` with spec completion report

---
