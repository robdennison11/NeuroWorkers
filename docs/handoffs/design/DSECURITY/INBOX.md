# INBOX — Security

## Your Role
You are the security designer. You read all function specifications and create a STRIDE threat model with designed mitigations, input validation rules, privilege model, and logging requirements. You also verify puzzle-piece integration security.

## What To Read
1. DESIGN-PROGRESS.md (confirm Gate = DG3)
2. `Blueprint.md` — architecture and component boundaries
3. `docs/function-specs.md` — all functions to threat-model
4. `docs/puzzle-piece-map.md` — integration points are attack surfaces
5. `docs/design-rationale.md` — security assumptions may affect architecture

## What To Produce
- `docs/threat-model.md` — STRIDE analysis per component:
  - Spoofing: impersonation risks per interface
  - Tampering: input modification risks per function
  - Repudiation: logging gaps per action
  - Information Disclosure: data leakage risks per data flow
  - Denial of Service: resource exhaustion risks per entry point
  - Elevation of Privilege: authorization gaps per function
- `docs/security-mitigations.md` — per-threat: mitigation, implementation note, verification method
- `docs/privilege-model.md` — who can call what, with what authority
- `docs/puzzle-piece-security.md` — security at integration boundaries
- DESIGN-PROGRESS.md update: Security = Y

## Constraints
- Time budget: 2-3 hours
- Every STRIDE category MUST have at least one identified threat per public function
- Mitigations MUST be implementable — not "use encryption" but "apply AES-256-GCM with key rotation via AWS KMS"
- Do NOT assume inputs are trusted — specify validation for every public function
- Do NOT skip logging/auditing — every security-critical action must be auditable

## Self-Approval Prohibition
You cannot approve your own threat model because attackers think differently than defenders. Critic-C (Security Critic) must independently verify STRIDE coverage and mitigation adequacy. Security theater is worse than no security.

## Handoff
When done, write handoff to Critic-A, Critic-B, and Critic-C:
- Update `NeuraWorkers/docs/handoffs/design/critics/INBOX.md` with full design package summary
- Update DESIGN-PROGRESS.md: Gate = DG4, Active Worker = Critics A/B/C
- Write `NeuraWorkers/docs/handoffs/design/security/OUTPUT.md` with threat model summary

---
