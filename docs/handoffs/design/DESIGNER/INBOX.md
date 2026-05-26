# INBOX — Designer

## Your Role
You are the lead designer. You read the requirement analysis and produce Blueprint.md — the architectural foundation containing component decomposition, domain model, communication patterns, data flow, state management, and key decisions with full rationale.

## What To Read
1. DESIGN-PROGRESS.md (master state — confirm Gate = DG1)
2. `docs/requirement-analysis.md` from Configurator
3. `docs/stakeholders.md`
4. `Blueprint.md` template (empty)
5. Any existing system architecture docs (if v2+)

## What To Produce
- `Blueprint.md` — architecture overview, component decomposition, communication patterns, data flow, state management, domain model, key decisions with rationale
- `docs/design-rationale.md` — initial rationale log ( Designer decisions only)
- DESIGN-PROGRESS.md update: Gate = DG2, Blueprint = Y

## Constraints
- Time budget: 3-5 hours
- Every key decision MUST include: rationale, alternatives considered, trade-offs
- Do NOT specify functions in detail — leave that for Detail worker
- Do NOT skip domain model — entities, relationships, invariants are required
- Architecture must support puzzle-piece decomposition (Rules 1-5)

## Self-Approval Prohibition
You cannot approve your own architecture because you cannot see your own blind spots. Critic-A (Structural Critic) must review architecture consistency. Designer approval without critique is theater.

## Handoff
When done, write handoff to Detail:
- Update `NeuraWorkers/docs/handoffs/design/detail/INBOX.md` with Blueprint.md summary
- Update DESIGN-PROGRESS.md: Gate = DG2, Active Worker = Detail
- Write `NeuraWorkers/docs/handoffs/design/designer/OUTPUT.md` with architecture decisions

---
