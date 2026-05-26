# Protocol: PUZZLE-PIECE-DESIGN

## Purpose
Design packets so they slot together like puzzle pieces — each one is self-contained, has clean edges, and fits perfectly with its neighbors. No rework needed during integration.

## Trigger
During the PACKETIZE protocol (Wave 3 of design), after packets are identified but before they're finalized

## Participants
- **Clotho** (Packet Weaver) — designs the puzzle pieces
- **Arachne** (Contract Weaver) — defines the edges (interfaces)
- **Epimetheus** (Feasibility) — checks that pieces actually fit
- **Metis** (Systems Architect) — verifies the overall picture

## The 5 Puzzle-Piece Rules

### Rule 1: Self-Contained Interior
Every packet's implementation must be COMPLETE within its own directory. No external references during the build phase.

```
✅ GOOD:
core/neura_os/kernel/gate.py       ← everything Kernel gate needs is here
core/neura_os/kernel/decision.py   ← everything Kernel decision needs is here

❌ BAD:
core/neura_os/kernel/gate.py       ← imports from ../memory/store.py
                                    ↑ NO — don't reach into other organs
```

### Rule 2: Clean Edges (Well-Defined Interfaces)
Every packet exposes EXACTLY what other packets need — nothing more, nothing less. The interface is a contract.

```python
# kernel/gate_interface.py — the ONLY file other organs import from Kernel
from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class Permission:
    action: str
    resource: str
    risk_level: int  # 1-10
    allowed: bool
    reason: str

def request_permission(
    action: str,
    resource: str,
    context: dict
) -> Permission:
    """
    Request permission for an action on a resource.
    
    This is the ONLY way other organs interact with the Kernel.
    No other imports. No direct access.
    """
    ...
```

### Rule 3: No Circular Dependencies
If Packet A depends on Packet B, Packet B must NOT depend on Packet A. The dependency graph must be a DAG.

```
✅ GOOD:
Kernel → Hands (Hands asks Kernel for permission)
         Memory → Kernel (Kernel checks Memory for context)
         
         DAG: Memory → Kernel → Hands

❌ BAD:
Kernel → Hands
Hands → Kernel  ← CIRCULAR! Forbidden.
```

### Rule 4: Snap Fit (Interface Compatibility)
When Packet A's output meets Packet B's input, they must match EXACTLY — type, format, semantics.

```python
# Memory outputs this:
@dataclass
class MemoryBrief:
    facts: List[Fact]
    contradictions: List[Contradiction]
    confidence: float

# Spine expects this:
@dataclass  
class WorkingMemoryInput:
    facts: List[Fact]
    conflicts: List[Contradiction]  ← DIFFERENT NAME = BROKEN
    confidence: float
```

The names must match. The types must match. The semantics must match. If they don't, the puzzle piece doesn't fit.

### Rule 5: The Picture Check (Integration Verification)
Before any packet is finalized, verify that it FITS with all packets already designed. The puzzle must be solvable as a whole.

```
Packet being designed: WP-005 (Memory Brief)
Already designed: WP-002 (Kernel Gate), WP-003 (Spine Carry)

Check: Does MemoryBrief's output match Spine's expected input? → YES/NO
Check: Does KernelGate's output match Memory's expected input? → YES/NO
Check: If NO → redesign the interface before the packet is finalized
```

## The Puzzle-Piece Design Process

### Step 1: Identify All Pieces (Organs)
Metis identifies the organs. Each organ = one puzzle piece.

### Step 2: Define the Edges (Interfaces)
Arachne defines, for each organ:
- What it PRODUCES (output contract)
- What it CONSUMES (input contract)
- The EXACT data types, names, semantics

### Step 3: Verify Fit (Dependency + Interface Check)
Epimetheus checks:
- No circular dependencies
- All interfaces are type-compatible
- All interfaces are name-compatible
- All interfaces are semantically compatible

### Step 4: Lock the Interfaces
Once verified, interfaces are LOCKED. No changes without:
1. Notifying all affected organs
2. Re-verifying fit
3. Updating all affected packets

## Artifact
`PUZZLE-PIECE-VERIFICATION.md`

For each packet:
- Directory: self-contained? YES/NO
- Interface: clean edges? YES/NO  
- Dependencies: circular? YES/NO
- Fit: type/name/semantic compatible? YES/NO
- Overall: puzzle piece passes? YES/NO

## What This Closes

The gap between "packets are individually good" and "packets integrate without rework." Before this, you could build a perfect Kernel and a perfect Memory, but discover at integration time that Memory's output format doesn't match Spine's expected input. After this, every packet is designed to fit BEFORE it's built. No rework. No surprises.

## Integration with Existing System

This protocol PLUGS INTO the existing PACKETIZE protocol:
- Before: Clotho grouped specs into packets
- After: Clotho groups specs into packets AND verifies they're puzzle pieces

The 5 rules are enforced during PACKETIZE, before the handoff to the Builder. If a packet fails the puzzle-piece check, it's sent back for interface redesign.
