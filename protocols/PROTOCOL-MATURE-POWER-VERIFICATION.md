# Protocol: MATURE-POWER-VERIFY

## Purpose
Verify that an implemented organ ACTUALLY HAS the mature power described in the spec — not just that the function exists, but that it WORKS.

## Trigger
Stage 4 of packet lifecycle (after code is written, before done)

## Participants
- **Argus** (Verification) — runs the scenarios, judges pass/fail
- **Primary worker** (e.g., Themis, Mnemosyne) — provides the implementation
- **Supporting workers** — observe and validate

## The 3-Step Mature Power Verification

### Step 1: Scenario Extraction
For every Mature Power element in the packet's DEEP-SCHEMATIC, extract ONE executable scenario:

```
Mature Power Element: "Detect contradiction without last-write-wins"
Scenario: Feed two contradictory facts. Verify contradiction is detected. Verify detection changes later behavior.
```

Every mature power element MUST have a scenario. If there's no scenario, the mature power is not verifiable → BLOCK.

### Step 2: Scenario Execution
Run the scenario AGAINST the actual code:
- The scenario is a Python test script
- It imports the organ's module
- It calls the relevant function
- It checks the output
- It checks SIDE EFFECTS (not just return value)

Example test script:
```python
# mature_power_test_memory_contradiction.py
from core.neura_os.memory import MemoryOrgan

def test_contradiction_detection():
    """Verify contradiction is detected AND changes later behavior."""
    mem = MemoryOrgan()
    
    # Store two contradictory facts
    mem.store("Paris is the capital of France", confidence=0.9)
    mem.store("Paris is the capital of Germany", confidence=0.9)
    
    # Verify contradiction is detected
    conflicts = mem.get_contradictions()
    assert len(conflicts) == 1, f"Expected 1 contradiction, got {len(conflicts)}"
    
    # Verify later behavior changes (not just detected, but acted upon)
    brief = mem.get_brief(query="What is the capital of France?")
    assert "conflict" in brief.lower() or "uncertain" in brief.lower(), \
        "Contradiction detection did not affect later behavior"
    
    print("PASS: Contradiction detected AND affected later behavior")
```

### Step 3: Behavioral Pass/Fail
Argus evaluates:
- **STRUCTURAL PASS** — function exists, compiles, has right signature
- **BEHAVIORAL PASS** — the scenario actually works, side effects are real
- **MATURE POWER PASS** — the behavior demonstrates the FULL power, not a stub

Only **MATURE POWER PASS** counts. Structural and behavioral are prerequisites, not enough.

## The Mature Power Score

For each packet:
- Count total mature power elements: N
- Count elements with scenarios: S
- Count elements passing scenario execution: P
- Mature Power Score = (P / S) × 100

**Thresholds:**
- **ALL scenarios must exist** (S = N) → if not, BLOCK
- **ALL scenarios must pass** (P = S) → if not, BLOCK
- **Mature Power Score = 100%** required to advance

## Artifact
`packets/WP-XXX/MATURE-POWER-VERIFICATION.md`

Contains:
- Every mature power element
- Its scenario (the test script)
- Execution result: PASS or FAIL
- Side effect verification
- Overall score

## Hard Block
If ANY mature power element fails its scenario → packet CANNOT advance.
No override. No "close enough." Must pass ALL scenarios.

## Durable Record
The scenario test script itself is the proof. It must be checked into the repo and be runnable by anyone.

## Integration with Existing System

This protocol PLUGS INTO the existing Stage 4 (Mature Power Verification):
- Before: Argus asked "does this code look like it has mature power?"
- After: Argus runs the scenario and says "show me it passing"

The existing PROSECUTE protocol (ARF, AFS, SIC) runs BEFORE this — they catch shallow work. This protocol catches "code exists but doesn't actually work."

## What This Closes

The gap between "code exists" and "code has the mature power." Before this, we could verify structure (function exists, tests pass) but not power (function actually does what the vision says). After this, every mature power element has an executable proof.
