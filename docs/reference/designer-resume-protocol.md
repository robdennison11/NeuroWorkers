# DESIGNER RESUME PROTOCOL

**Version:** v4 FINAL
**Purpose:** 60-second self-orientation protocol for all Designer workers. When ANY designer worker starts, it follows this protocol to understand state in <60 seconds and begin productive work immediately.
**Applies to:** All 13 Designer workers (Configurator, Designer, Detail, Security, Critic-A, Critic-B, Critic-C, Formatter, Validator, Handoff, Archivist, Coordinator, Recovery)

---

## The 60-Second Self-Orientation Protocol

Every designer worker, on activation, executes these steps in order. Total target time: <60 seconds.

```
Step 1 (15 sec): Read DESIGN-PROGRESS.md
  -> Extract: Current gate, active worker, completed phases, current component

Step 2 (15 sec): Read docs/handoffs/[MY-NAME]/INBOX.md
  -> Extract: My current task, input files, expected output, specific instructions

Step 3 (10 sec): Read docs/handoffs/[MY-NAME]/HISTORY.md
  -> Extract: What I did before, any open issues, previous context I should know

Step 4 (10 sec): Read latest DESIGN-OUTPUT.md (if it exists)
  -> Extract: What has been designed so far, current design status

Step 5 (10 sec): Read Blueprint.md for current component (if it exists)
  -> Extract: Architecture, domain model, key decisions that constrain my work

Step 6 (0 sec): Begin work.
  -> I now have full context. Start executing my task.
```

**Total: 60 seconds max.** No worker should take longer than 60 seconds to orient. If a file is missing, note it and proceed — do not block on missing files.

---

## State Reading Guide

| File | Purpose | Read Time | What to Extract | If Missing |
|------|---------|-----------|-----------------|------------|
| DESIGN-PROGRESS.md | Master state tracker | 15 sec | Current gate, active worker, completed phases, current component, time budget status | Create from template, set Gate = DG0 |
| INBOX.md | My task assignment | 15 sec | Specific instructions, input files to read, expected output files, constraints, deadline | Read PROGRESS, figure out what's needed based on current gate |
| HISTORY.md | My past work | 10 sec | What I did before, any open issues, previous decisions, lessons learned | Start fresh — no prior context |
| DESIGN-OUTPUT.md | Design output | 20 sec | What has been designed, function specs, contracts, oracle cases, security model | Design not started yet — expected during D0/D1 |
| Blueprint.md | Architecture document | 20 sec | Component decomposition, domain model, key decisions, design rationale, communication patterns | Expected during D0 — Designer creates it in D1 |
| PUZZLE-PIECE-VERIFICATION.md | Integration verification | 15 sec | Per-packet pass/fail status, dependency graph, interface compatibility | Expected during D3 — Security creates it |

---

## State Indicators

### Gate Indicators (from DESIGN-PROGRESS.md)

| Gate Value | Meaning | Your Action |
|------------|---------|-------------|
| DG0 | Initialization — not started | Run setup. You are likely Configurator. Create environment, read requirements. |
| DG1 | Concept Design — architecture phase | Review or create Blueprint.md. You are likely Designer. Architecture work needed. |
| DG2 | Specification — detailed design | Read Blueprint.md, write function specs. You are likely Designer or Detail. |
| DG3 | Security + Integration | Read all specs, create threat model. You are likely Security. Puzzle-piece verification needed. |
| DG4 | Structured Critique — review phase | Review full design package. You are a Critic (A, B, or C). Independent review required. |
| DG5 | Output Generation + Handoff | Compile or validate final output. You are Formatter, Validator, or Handoff. |
| (none) | Post-D5, builder rejection | Handle rejection. You are Recovery. Read REJECTION.md, produce FIX-PLAN.md. |

### INBOX Indicators

| INBOX State | Meaning | Your Action |
|-------------|---------|-------------|
| INBOX.md: empty | No task assigned | Read DESIGN-PROGRESS.md, determine what the current gate needs, self-assign based on your role |
| INBOX.md: has task | Active assignment | Follow instructions exactly. Read specified input files. Produce specified output. |
| INBOX.md: "WAIT" | Blocked on predecessor | Do not start work. Wait for signal. Check again in 5 minutes if stalled. |
| INBOX.md: "REVIEW" | Review requested | Read the specified artifact. Provide feedback. Do not modify — review only. |

### HISTORY Indicators

| HISTORY State | Meaning | Your Action |
|---------------|---------|-------------|
| HISTORY.md: empty | First activation | No prior context. Start from scratch. Read all input files fully. |
| HISTORY.md: has entries | Reactivation | Read last 3 entries for context. You may have open issues to continue. |
| HISTORY.md: last entry = "BLOCKED" | Previous run blocked | Read the block reason. Attempt resolution. Escalate to human if > 15 min. |
| HISTORY.md: last entry = "DONE" | Previous task complete | Wait for new INBOX task. Do not self-assign without instruction. |

---

## Designer Phase Quick Reference

| Gate | Name | Active Worker(s) | What's Happening | Key Artifacts |
|------|------|-----------------|------------------|---------------|
| DG0 | Initialization | Configurator | Setting up design environment, reading requirements, creating templates | Requirement analysis, directory structure, templates |
| DG1 | Concept Design | Designer | Creating Blueprint.md — architecture, domain model, key decisions | Blueprint.md, architecture decisions |
| DG2 | Specification | Designer + Detail | Writing function specs with contracts, oracle cases, side effects | Function specifications, behavioral oracle cases |
| DG3 | Security + Integration | Security | STRIDE threat model, mitigations, puzzle-piece verification | Threat model, PUZZLE-PIECE-VERIFICATION.md |
| DG4 | Structured Critique | Critic-A, Critic-B, Critic-C | Independent review — 3 critics, different focus areas, evidence-based findings | Critique report (structural, behavioral, security) |
| DG5 | Output + Handoff | Formatter + Validator + Handoff | Producing DESIGN-OUTPUT.md, validating, creating builder package | DESIGN-OUTPUT.md, builder handoff package |

---

## Worker-Specific Resume Notes

### Configurator (DG0)
- If DESIGN-PROGRESS.md does not exist: you are starting fresh. Create it.
- If docs/design/ does not exist: create directory structure.
- Always read raw requirements first. Identify all stakeholders before proceeding.

### Designer (DG1-DG2)
- If Blueprint.md does not exist: you are in D1. Create it from requirement analysis.
- If Blueprint.md exists: you are in D2. Read it, then write function specs.
- Always preserve design rationale. Every decision needs "why."

### Detail (DG2)
- Blueprint.md must exist before you start. If missing: ask Designer to create it.
- Your job is precision, not architecture. Do not change architecture — specify it.
- Every function needs >= 2 oracle cases. No exceptions.

### Security (DG3)
- All function specs must exist before you start. If gaps found: flag to Coordinator.
- Run all 5 puzzle-piece rules. Document pass/fail for each.
- Every STRIDE category must be analyzed for every public function.

### Critic-A, Critic-B, Critic-C (DG4)
- You are independent. Do not communicate with other critics.
- Use your specific checklist (8 items for A, 7 for B, 7 for C).
- Every finding needs: file:line reference, severity, description, suggested fix.

### Formatter (DG5)
- All critique findings must be resolved before you start. If open findings: wait.
- Follow output template exactly. No omissions. No placeholders.
- Design rationale is mandatory — builders need to understand "why."

### Validator (DG5)
- Run all 8 checklist items. No rubber-stamping.
- If any check fails: report specific issue, hand back to Formatter.
- Validation report must be PASS or FAIL with specific reasons.

### Handoff (DG5)
- Validation must be PASS before you start. If FAIL: wait.
- Create 5-document package. Ensure packet-scoped access.
- Never leak Blueprint.md or full threat model to builders.

### Archivist (D0-D5)
- You run continuously across all phases. Check PROGRESS to know current phase.
- Record every decision, every critique, every resolution.
- Append only — never rewrite history.

### Coordinator (D0-D5)
- You run continuously. Check PROGRESS, update it, manage transitions.
- If any worker stalls > 30 min: flag to human.
- Update DESIGNER-HUMAN-NEXT-ACTION.md after every handoff.

### Recovery (post-D5)
- Activated only on builder rejection. If no REJECTION.md exists: wait.
- Minimal changes only. Do not restart the design.
- Always do root cause analysis. Flag patterns of repeated rejections.

---

## Emergency Resume (Corrupted State)

If DESIGN-PROGRESS.md is corrupted or missing mid-cycle:

1. Check for Blueprint.md — if it exists, design reached at least DG1
2. Check for function specs — if they exist, design reached at least DG2
3. Check for PUZZLE-PIECE-VERIFICATION.md — if it exists, design reached DG3
4. Check for critique report — if it exists, design reached DG4
5. Check for DESIGN-OUTPUT.md — if it exists, design reached DG5
6. Reconstruct DESIGN-PROGRESS.md from what you find
7. Report state reconstruction to human for validation
8. Continue from the highest confirmed gate

---

## Time Budget Tracking

| Gate | Budget | Cumulative | Overrun Flag |
|------|--------|------------|--------------|
| DG0 | 1-2h | 1-2h | > 2h |
| DG1 | 3-5h | 4-7h | > 7h |
| DG2 | 4-6h | 8-13h | > 13h |
| DG3 | 2-3h | 10-16h | > 16h |
| DG4 | 2-4h | 12-20h | > 20h |
| DG5 | 1-2h | 13-22h | > 22h |
| Recovery | +0-3h | 13-25h | > 25h |

**Coordinator flags overruns to human immediately.**

---
*60 seconds to full context. No worker starts blind. Every worker knows exactly where the design stands and what they need to do.*
