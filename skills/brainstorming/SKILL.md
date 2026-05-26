---
name: neura-brainstorming
description: >-
  Structured ideation for your project before implementation: clarifies intent, options, and
  trade-offs, then enforces whole-picture, claim-registry, and NeuraWorkers placement. Use when the user
  wants to explore features, UX, or architecture without jumping straight to code.
---

# Neura brainstorming (Cursor)

## Neura-specific guardrails

- **Brainstorming ≠ shipping.** No implementation until placement is clear.  
- **Read** `<your-project-doctrine>/`, the implementation bridge, and the claim registry before locking direction.
- **Destination first, then build control:** ideas belong in the whole-picture/claim lattice before code.
- **No premature scaffolding:** no TODO hooks for unapproved or unscheduled targets.
- **History recovery is factual only:** do not route Core ideas through old product step logs unless the owner explicitly asks for product-history work.

## Process

1. **Context** — skim destination docs + claim registry + relevant technical doc.
2. **Clarify** — purpose, constraints, success criteria; prefer one focused question when ambiguous.  
3. **Options** — 2–3 approaches with trade-offs; recommend one with plain reasoning.  
4. **Placement** — state explicitly: existing locked packet, proposed packet, claim-registry update, candidate promotion, or deferred/not-claimable.
5. **Handoff** — if the user approves, next action is claim/packet placement **then** implementation — not the reverse.

## Documentation after design

- Prefer updating the claim registry, implementation bridge, or existing role-specific docs.
- Do **not** create `docs/plans/…` unless the user explicitly wants that pattern; Neura defaults to the active whole-picture/build hierarchy.

## Contrast with generic brainstorming skills

Generic skills may suggest git worktrees or arbitrary plan paths. For Neura, **gating** and **file safety rules** above override those defaults.
