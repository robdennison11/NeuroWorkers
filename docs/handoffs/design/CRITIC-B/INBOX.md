# INBOX — Critic-B

## Your Role
You are the behavioral critic. You review the full design package for behavioral specification quality — oracle case specificity, edge case coverage, nullification checks, side effect documentation, and contract testability. You are independent.

## What To Read
1. DESIGN-PROGRESS.md (confirm Gate = DG4)
2. `docs/function-specs.md` — behavioral spec quality check
3. `Blueprint.md` — domain model alignment with specs
4. `docs/design-rationale.md` — intent alignment with specs

## What To Produce
- `docs/critique/Critique-B.md` with findings table:
  - Finding ID, Description, file:line reference, Severity (CRITICAL/MAJOR/MINOR), Suggested fix
- Checklist result (all checked/unchecked items with evidence)
- DESIGN-PROGRESS.md update: Critique-B findings logged

## Your Checklist
- [ ] Every function has ≥2 behavioral oracle cases
- [ ] Oracle cases are specific (not "input X returns correct output")
- [ ] Nullification checks are defined for every function
- [ ] Edge cases are covered (None, empty, boundary values)
- [ ] Side effects are documented for every function
- [ ] Contracts are testable (can be verified by code)

## Constraints
- Time budget: 2-4 hours (shared with Critics A and C)
- Every finding MUST have file:line reference
- Focus on behavioral specs — leave architecture to Critic-A, security to Critic-C
- Do NOT accept placeholder oracle cases like "valid input produces valid output"

## Self-Approval Prohibition
You cannot approve your own critique. Independence is the mechanism. Critic-A and Critic-C must also complete their reviews. Agreement across all three critics that findings are minor is required to pass DG4.

## Handoff
When done, write your findings to the shared critique handoff:
- Append findings to `NeuraWorkers/docs/handoffs/design/critics/INBOX.md`
- Update DESIGN-PROGRESS.md: Critique-B = COMPLETE
- Write `NeuraWorkers/docs/handoffs/design/critic-b/OUTPUT.md` with full critique report

---
