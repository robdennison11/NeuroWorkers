# INBOX — Critic-C

## Your Role
You are the security critic. You review the full design package for security design quality — STRIDE coverage completeness, mitigation adequacy, input validation specification, privilege model soundness, logging coverage, and security-critical function scrutiny. You are independent.

## What To Read
1. DESIGN-PROGRESS.md (confirm Gate = DG4)
2. `docs/threat-model.md` — STRIDE coverage check
3. `docs/security-mitigations.md` — mitigation adequacy check
4. `docs/privilege-model.md` — authorization soundness check
5. `docs/function-specs.md` — input validation per public function
6. `docs/puzzle-piece-security.md` — boundary security check

## What To Produce
- `docs/critique/Critique-C.md` with findings table:
  - Finding ID, Description, file:line reference, Severity (CRITICAL/MAJOR/MINOR), Suggested fix
- Checklist result (all checked/unchecked items with evidence)
- DESIGN-PROGRESS.md update: Critique-C findings logged

## Your Checklist
- [ ] All STRIDE threats have mitigations
- [ ] Input validation is specified for every public function
- [ ] No hardcoded secrets in design
- [ ] Privilege model is explicit (who can call what)
- [ ] Logging/auditing is specified for security-critical actions
- [ ] Security-critical functions have extra scrutiny

## Constraints
- Time budget: 2-4 hours (shared with Critics A and B)
- Every finding MUST have file:line reference
- Focus on security — leave architecture to Critic-A, behavioral specs to Critic-B
- CRITICAL severity for any unmitigated STRIDE threat on a public interface

## Self-Approval Prohibition
You cannot approve your own critique. Security requires independent verification. Critic-A and Critic-B must also complete. All CRITICAL findings must be resolved or disputed with documented rationale to pass DG4.

## Handoff
When done, write your findings to the shared critique handoff:
- Append findings to `NeuraWorkers/docs/handoffs/design/critics/INBOX.md`
- Update DESIGN-PROGRESS.md: Critique-C = COMPLETE, Gate = DG5 if all critical resolved
- Write `NeuraWorkers/docs/handoffs/design/critic-c/OUTPUT.md` with full critique report

---
