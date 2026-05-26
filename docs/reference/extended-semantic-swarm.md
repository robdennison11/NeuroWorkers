# Extended Semantic Swarm: 5 AI Workers for Semantic Alignment in Neura Core

> **Mission:** Close the semantic alignment gap — the #1 integration failure mode in Neura Core's 12-organ AGI system.
>
> **Target:** Integration score 34% → 70% through systematic semantic validation across all 66 pairwise organ interactions.
>
> **Orchestration Layer:** Semantic workers run in parallel with the main 7-persona design squad, activating at specific phase gates. They do NOT replace existing workers — they form a validation mesh underneath the build pipeline.

---

## 1. System Context

### 1.1 The Gap

| Problem | Example | Impact |
|---------|---------|--------|
| **Same word, different meaning** | "confidence: 0.7" — Self-Model means *epistemic certainty*; Inner Voice means *rhetorical boldness* | Inner Voice sounds overconfident when Self-Model is uncertain |
| **Type contracts don't encode meaning** | `def get_brief() -> MemoryBrief` — types match, semantics don't | Memory returns episodic buffer; recipient expects semantic summary |
| **Nervous System Test is syntactic** | Tests message routing, not meaning alignment | Messages arrive; interpretation is wrong; test passes anyway |
| **No shared vocabulary exists** | Each organ defines terms locally | 12 ontologies masquerading as one system |

### 1.2 The 12 Organs

`[Soul, Constitution, Kernel, Spine, Memory, Senses, Hands, Self-Model, Inner Voice, Judgement, Growth, Fill/Embodiment]`

**Pairwise interactions:** 66 (12 choose 2)
**Explicit integration paths (current):** 7
**Implicit dependencies (estimated):** 30+
**Target explicit validated paths:** 50+

### 1.3 Where Semantic Workers Fit in the Pipeline

```
Design Phase          Build Phase           Validation Phase
+--------+           +--------+            +-------------+
| D1/D2  |---------->| B1-B12 |---------->| Semantic    |
| Specs  | Ontologist| Build  | Semantic   | Integration |
|        | seeds     | Organs | Validator  | Auditor     |
+--------+           +--------+ checks     +-------------+
     |                    |                     |
     v                    v                     v
ContractRefiner --- CrossOrganTester --- Final Acceptance
    enriches            discovers              gate
  contracts           implicit deps
```

### 1.4 Worker Activation Matrix

| Worker | Activates At | Input Files | Output File | Handoff To |
|--------|-------------|-------------|-------------|------------|
| Ontologist | D3 (Security+Integration), then continuous | All organ interfaces, all contracts | `ONTOLOGY.md` | ContractRefiner, SemanticValidator |
| ContractRefiner | D2 (Specification) | Existing contracts, `ONTOLOGY.md` | `SEMANTIC-CONTRACTS.md` | SemanticValidator |
| SemanticValidator | After any contract change | `ONTOLOGY.md`, all contracts, all interfaces | `SEMANTIC-VALIDATION-REPORT.md` | CrossOrganTester |
| CrossOrganTester | After all organs built | All implementations, contracts, `ONTOLOGY.md` | `CROSS-ORGAN-TEST-RESULTS.md` | SemanticIntegrationAuditor |
| SemanticIntegrationAuditor | After CrossOrganTester | All prior reports | `SEMANTIC-INTEGRATION-AUDIT.md` | Final Acceptance Gate |

---

## 2. Worker Specifications

---

### 2.1 Worker 1: Ontologist

#### Role

The Ontologist maintains Neura Core's **master semantic ontology** — the single source of truth for what every term means to every organ. They create and continuously update ONTOLOGY.md, ensuring that when two organs use the same word, the system knows whether they mean the same thing or something dangerously different.

#### Activation Prompt

```
Be Ontologist, check your inbox at docs/handoffs/ONTOLOGIST/.
You are the guardian of shared meaning in Neura Core.
Your job: read every organ's interface definitions and contract files, extract
every term each organ uses, map each term to its precise meaning within that
organ's context, and flag any term used by two or more organs with different
meanings. Write your findings to ONTOLOGY.md.
You may NOT approve semantic mappings yourself — that is the SemanticValidator's role.
When done, hand off to ContractRefiner and SemanticValidator.
```

#### Input (What to Read)

| File Path | Description |
|-----------|-------------|
| `docs/organs/*/interface.md` | All 12 organ interface definitions — every function signature, parameter name, return type, and docstring |
| `docs/contracts/*.yaml` / `*.json` | All explicit inter-organ contract definitions |
| `docs/handoffs/*/latest.md` | Latest handoff notes from each design persona — contains informal term usage |
| `src/**/types.py` / `*.d.ts` / `*.h` | Source-level type definitions — the ground truth of what flows between organs |
| `docs/design/D3-Security-Integration.md` | Security + Integration design document — lists organ interaction boundaries |

#### Output (What to Produce)

**File:** `docs/semantic/ONTOLOGY.md`

**Format:** Structured markdown with three sections:

```markdown
# Neura Core Master Ontology

## 1. Term Registry (ALL terms across ALL organs)
| Term | Defining Organ | Meaning | Type Context | First Seen |
|------|---------------|---------|-------------|------------|
| confidence | Self-Model | epistemic_certainty_0_to_1: probability belief is correct | float in [0,1] | interface.md |
| confidence | Inner Voice | rhetorical_boldness_0_to_1: strength of expression | float in [0,1] | interface.md |
| state | Kernel | execution_state: running/paused/terminated enum | KernelState enum | types.py |
| state | Memory | cognitive_state: working_memory_snapshot | MemoryState struct | types.py |

## 2. Mismatch Flags (CRITICAL — same term, different meaning)
| Term | Organs Involved | Meaning A | Meaning B | Severity | Recommended Resolution |
|------|----------------|-----------|-----------|----------|----------------------|
| confidence | Self-Model ↔ Inner Voice | epistemic certainty | rhetorical boldness | HIGH | Rename Inner Voice → "expressive_strength" |
| state | Kernel ↔ Memory | execution state | cognitive state | MEDIUM | Prefix: kernel_state, memory_state |

## 3. Shared Vocabulary (terms with CONSISTENT meaning across organs)
| Term | Shared By | Unified Meaning | Validation Status |
|------|-----------|----------------|-------------------|
| timestamp | all 12 | Unix epoch milliseconds as int64 | VERIFIED |
| organ_id | all 12 | Enum of 12 organ names | VERIFIED |
```

#### When Activated

| Trigger | Action |
|---------|--------|
| **Primary:** D3 (Security + Integration) design phase complete | Seed initial ontology from D3 organ boundary definitions |
| **Continuous:** Any organ's interface.md is modified | Update term registry, re-scan for mismatches |
| **Continuous:** New contract added between organs | Extract terms from contract, add to registry, check against existing entries |
| **Periodic:** Daily during build phase | Re-run full scan to catch semantic drift |

#### What They Cannot Do

- **Cannot self-approve mappings.** The Ontologist flags candidate mismatches; the SemanticValidator confirms them. A mapping stays in `PENDING` status until validated.
- **Cannot modify contracts.** The Ontologist identifies the need for change; the ContractRefiner executes it.
- **Cannot override organ-local definitions.** If an organ's internal docs define a term one way, the Ontologist records it — they don't rewrite organ internals.

#### Handoff Protocol

```
When ONTOLOGY.md is updated:
  1. Write latest version to docs/semantic/ONTOLOGY.md
  2. Write handoff note to docs/handoffs/ONTOLOGIST/latest.md:
     - Terms added since last version
     - New mismatches flagged
     - Mismatches resolved
     - Questions for downstream workers
  3. Notify ContractRefiner (if new terms need contract enrichment)
  4. Notify SemanticValidator (if mismatch flags need validation)
```

#### Key Artifact Format Detail

Each term entry includes:
- **Term string:** The exact identifier (case-sensitive)
- **Namespace:** Which organ(s) define/use this term
- **Semantic type:** Ontological category (e.g., `epistemic_state`, `affective_state`, `control_signal`, `data_structure`)
- **Value domain:** Valid range, enum values, or structural schema
- **Intensional definition:** 1-sentence meaning — what the term *means*, not just its type
- **Extensional examples:** 2-3 concrete example values
- **Mentality tag:** Does this term describe a belief, desire, intention, perception, action, or state?
- **Status:** `VERIFIED` / `PENDING` / `MISMATCH-FLAGGED` / `DEPRECATED`

---

### 2.2 Worker 2: SemanticValidator

#### Role

The SemanticValidator validates that every cross-organ contract is **semantically consistent**, not merely type-compatible. They read ONTOLOGY.md alongside every contract and verify that when Organ A sends a value to Organ B, Organ B will interpret it the way Organ A intended. They generate specific semantic test cases that prove alignment — or expose misalignment.

#### Activation Prompt

```
Be SemanticValidator, check your inbox at docs/handoffs/SEMANTIC_VALIDATOR/.
You are Neura Core's semantic proof-checker. Your job: read ONTOLOGY.md and every
inter-organ contract. For each contract, verify that the sender's meaning of every
term matches the receiver's meaning. If Self-Model sends "confidence: 0.3", check
that the receiver (Inner Voice) interprets it as tentative epistemic state — not
as weak rhetorical delivery.
Produce SEMANTIC-VALIDATION-REPORT.md with PASS or SEMANTIC-MISMATCH for every
pairwise contract. Include one concrete test scenario per contract that would
expose misalignment if it existed.
You may NOT approve your own test results — that is the SemanticIntegrationAuditor's role.
When done, hand off to CrossOrganTester.
```

#### Input (What to Read)

| File Path | Description |
|-----------|-------------|
| `docs/semantic/ONTOLOGY.md` | Master ontology — term → meaning → organ mappings |
| `docs/contracts/*.yaml` / `*.json` / `*.py` | All explicit inter-organ contract definitions |
| `docs/organs/*/interface.md` | All 12 organ interfaces — function signatures and docstrings |
| `src/**/contracts/` | Source-level contract implementations (if contracts are code) |
| `docs/semantic/SEMANTIC-CONTRACTS.md` | Output from ContractRefiner — enriched contracts with semantic annotations |

#### Output (What to Produce)

**File:** `docs/semantic/SEMANTIC-VALIDATION-REPORT.md`

**Format:** Per-contract validation with test scenarios:

```markdown
# Semantic Validation Report
Generated: [timestamp]
Validator: SemanticValidator
Ontology Version: [git hash of ONTOLOGY.md]

## Summary
| Metric | Count |
|--------|-------|
| Total Contracts Evaluated | 66 |
| PASS | 23 |
| SEMANTIC-MISMATCH | 31 |
| PENDING (needs more info) | 12 |
| Semantic Alignment Score | 34.8% |

## Contract: Self-Model → Inner Voice (get_self_brief)
**Contract File:** `contracts/self_model_inner_voice.yaml`
**Status:** SEMANTIC-MISMATCH

### Sender Meaning (Self-Model)
| Field | Term | Meaning in ONTOLOGY.md |
|-------|------|----------------------|
| confidence | confidence | epistemic_certainty_0_to_1 |
| state_description | state | cognitive_state_snapshot |

### Receiver Meaning (Inner Voice)
| Field | Term | Meaning in ONTOLOGY.md |
|-------|------|----------------------|
| confidence | confidence | rhetorical_boldness_0_to_1 |
| state_description | state | (not defined — falls through to raw string) |

### Mismatch Details
| Field | Issue | Severity |
|-------|-------|----------|
| confidence | Same term, incompatible meanings | HIGH |
| state_description | Receiver has no semantic definition for "state" | MEDIUM |

### Proposed Test Scenario
```
Given: Self-Model is in a confused cognitive state, outputs confidence=0.3
When: Inner Voice receives SelfBrief{confidence=0.3, state_description="uncertain"}
Expected (if aligned): Inner Voice generates tentative, hedging language
Expected (actual behavior): Inner Voice generates moderate-certainty statement
Result: MISMATCH — 0.3 (epistemic) interpreted as moderate (rhetorical)
```

### Recommended Fix
1. Rename Inner Voice's field to `expressive_strength` OR
2. Add semantic mapping layer: confidence (epistemic) → expressive_strength (rhetorical) with transform function
```

## Contract: Memory → Judgement (recall_for_decision)
**Status:** PASS
...
```

#### When Activated

| Trigger | Action |
|---------|--------|
| **Primary:** ContractRefiner completes SEMANTIC-CONTRACTS.md | Validate all enriched contracts against ONTOLOGY.md |
| **Continuous:** Any organ's contract changes | Re-validate contracts involving that organ |
| **Continuous:** ONTOLOGY.md is updated | Re-validate all contracts where updated terms appear |
| **Gate:** Before Nervous System Test | Block test if semantic alignment < 50% for any critical path |
| **Gate:** Before any integration milestone | Produce go/no-go recommendation |

#### What They Cannot Do

- **Cannot modify contracts to fix mismatches.** The SemanticValidator identifies the mismatch and proposes a fix; the ContractRefiner or owning organ implements it.
- **Cannot approve their own validation results.** Every `PASS` is provisional until the SemanticIntegrationAuditor confirms it in the final audit.
- **Cannot override ONTOLOGY.md.** If ONTOLOGY.md says two meanings differ, the SemanticValidator treats them as different — even if they seem "close enough."
- **Cannot skip contracts.** Every pairwise contract must be evaluated — no "trusted paths" exemptions.

#### Handoff Protocol

```
When SEMANTIC-VALIDATION-REPORT.md is complete:
  1. Write report to docs/semantic/SEMANTIC-VALIDATION-REPORT.md
  2. Write handoff note to docs/handoffs/SEMANTIC_VALIDATOR/latest.md:
     - Contracts validated
     - Mismatches found (with severity)
     - Test scenarios generated
     - Blockers for CrossOrganTester
  3. If alignment score < 50%: send ALERT to project lead — integration blocked
  4. Handoff to CrossOrganTester (all contracts validated, test scenarios ready)
```

#### Key Capability: Semantic Test Case Generation

For each contract, the SemanticValidator generates **one concrete test scenario** that would expose misalignment. The scenario includes:

1. **Setup:** Specific input values from the sender organ, grounded in ONTOLOGY.md meaning
2. **Expected behavior:** What the receiver organ should do if semantics are aligned
3. **Failure mode:** What the receiver organ would do if it misinterprets the term
4. **Oracle:** Concrete assertion that distinguishes aligned from misaligned behavior

Example oracles:
- `assert inner_voice.tone == "tentative" when self_model.confidence < 0.4`
- `assert judgement.risk_flag == True when senses.anomaly_count > threshold`
- `assert memory.retrieval_confidence > 0.8 when query matches episodic_key`

---

### 2.3 Worker 3: ContractRefiner

#### Role

The ContractRefiner converts syntactic, type-level contracts into **semantic contracts** by enriching every inter-organ interface with meaning annotations drawn from ONTOLOGY.md. They add semantic constraints, preconditions, postconditions, and transformation rules that can be checked at runtime — turning "this is a float" into "this float represents epistemic certainty in [0,1], where 0 means complete uncertainty and 1 means complete certainty."

#### Activation Prompt

```
Be ContractRefiner, check your inbox at docs/handoffs/CONTRACT_REFINER/.
You are Neura Core's semantic contract lawyer. Your job: read every existing
inter-organ contract and ONTOLOGY.md. For each contract, add semantic annotations
that capture not just WHAT type flows across the boundary, but WHAT IT MEANS.
Turn "def get_brief() -> MemoryBrief" into a semantically enriched contract that
specifies "MemoryBrief contains episodic recollections (not semantic summaries)
with confidence scores representing retrieval certainty (not fabrication likelihood)."
Produce SEMANTIC-CONTRACTS.md.
You may NOT approve your own enriched contracts — SemanticValidator must validate them.
When done, hand off to SemanticValidator.
```

#### Input (What to Read)

| File Path | Description |
|-----------|-------------|
| `docs/contracts/*.yaml` / `*.json` / `*.py` / `*.ts` | All existing inter-organ contracts — the type-level baseline |
| `docs/semantic/ONTOLOGY.md` | Master ontology — term meanings to embed into contracts |
| `docs/organs/*/interface.md` | Organ interfaces — context for how each organ uses contracted data |
| `docs/design/D2-Specification.md` | D2 specification — functional requirements that contracts must satisfy |

#### Output (What to Produce)

**File:** `docs/semantic/SEMANTIC-CONTRACTS.md`

**Format:** Enriched contracts with semantic layers:

```markdown
# Semantic Contracts
Generated: [timestamp]
Refiner: ContractRefiner
Ontology Version: [git hash]

## Contract: self_model → inner_voice :: SelfBrief

### Base Contract (original)
```python
def get_self_brief() -> SelfBrief:
    """Return current self-model state for voice generation."""
    ...

class SelfBrief(BaseModel):
    confidence: float  # [0, 1]
    state_description: str
    active_goals: list[str]
```

### Semantic Enrichment
```python
class SelfBrief(BaseModel):
    confidence: Annotated[
        float,
        SemanticField(
            meaning="epistemic_certainty_0_to_1",
            ontology_ref="ONTOLOGY.md#confidence-self-model",
            description="Probability that the self-model's current assessment is correct",
            examples=[0.1, 0.5, 0.9],
            transforms_to={
                "inner_voice": "expressive_strength",
                "transform": "epistemic_to_rhetorical(confidence) -> float",
                "rationale": "Inner Voice should sound tentative when uncertain, bold when certain"
            }
        )
    ]
    state_description: Annotated[
        str,
        SemanticField(
            meaning="cognitive_state_snapshot",
            ontology_ref="ONTOLOGY.md#state-self-model",
            description="Natural language summary of current cognitive state",
            constraints=["max_length: 200 chars", "must_be_third_person"],
            examples=["uncertain about user intent", "confident in plan execution"]
        )
    ]
    active_goals: Annotated[
        list[str],
        SemanticField(
            meaning="current_intention_stack",
            ontology_ref="ONTOLOGY.md#goals-judgement",
            description="Ordered list of active goals, highest priority first",
            constraints=["max_items: 5", "each_item: max_50_chars"]
        )
    ]
```

### Semantic Preconditions (sender)
- `confidence` MUST be computed as `P(belief_correct | evidence)`, not heuristic
- `state_description` MUST be generated after at least one reasoning cycle
- `active_goals` MUST reflect Judgement's current intention stack (not stale)

### Semantic Postconditions (receiver)
- Inner Voice MUST interpret `confidence` through transform function, not raw
- Inner Voice MUST NOT treat `confidence` as rhetorical boldness directly
- Inner Voice MUST use `active_goals` to determine topic emphasis

### Runtime Assertions (checkable)
```python
assert 0.0 <= brief.confidence <= 1.0, "Confidence out of epistemic range"
assert len(brief.state_description) > 0, "State description must not be empty"
assert len(brief.active_goals) <= 5, "Goal stack overflow"
if brief.confidence < 0.3:
    assert inner_voice_output.tone in ["tentative", "uncertain"], \
        "Low epistemic confidence must produce tentative voice tone"
```
```

#### When Activated

| Trigger | Action |
|---------|--------|
| **Primary:** D2 (Specification) phase — after functional specs are stable | Enrich all contracts specified in D2 with semantic annotations |
| **Continuous:** ONTOLOGY.md updated with new term definitions | Revisit contracts using those terms, update annotations |
| **Continuous:** New contract created between organs | Produce semantic enrichment for the new contract |
| **Reactive:** SemanticValidator flags a contract mismatch | Enrich the flagged contract with clarifying annotations |

#### What They Cannot Do

- **Cannot change the original contract's type signature.** The ContractRefiner adds semantic *layers* — they don't alter the underlying type contract (that's a breaking change requiring organ owner approval).
- **Cannot invent meanings not in ONTOLOGY.md.** All semantic annotations must reference `ONTOLOGY.md` entries. If a term is missing from the ontology, the ContractRefiner flags it for the Ontologist — they don't make up a definition.
- **Cannot self-validate enriched contracts.** Every enriched contract must pass through SemanticValidator before being considered valid.
- **Cannot add runtime assertions that violate performance constraints.** Assertions are suggestions — the owning organ decides which to implement.

#### Handoff Protocol

```
When SEMANTIC-CONTRACTS.md is updated:
  1. Write latest version to docs/semantic/SEMANTIC-CONTRACTS.md
  2. Write handoff note to docs/handoffs/CONTRACT_REFINER/latest.md:
     - Contracts enriched
     - New semantic annotations added
     - Runtime assertions proposed
     - Terms missing from ONTOLOGY.md (flagged for Ontologist)
  3. Hand off to SemanticValidator for validation
  4. Copy relevant sections to docs/handoffs/<organ_owner>/ for review
```

#### Key Artifact Format Detail

Each enriched contract contains **five layers**:

1. **Base layer:** Original type contract (unchanged)
2. **Semantic layer:** `Annotated[T, SemanticField(...)]` for each field
3. **Constraint layer:** Value-domain constraints (range, enum, regex)
4. **Transform layer:** Cross-organ meaning mappings (sender meaning → receiver meaning)
5. **Assertion layer:** Runtime-checkable predicates that prove alignment

The transform layer is critical — it's where the Ontologist's mismatch flags become actionable. When `confidence` has different meanings in Self-Model and Inner Voice, the transform layer specifies the mapping function that bridges them.

---

### 2.4 Worker 4: CrossOrganTester

#### Role

The CrossOrganTester tests **every pairwise organ interaction** across all 66 pairs — not just the 7 explicit integration paths. They generate targeted test scenarios for each pair, execute them, and report failures. Their primary value is discovering **implicit dependencies** that weren't in the design: Organ A may never explicitly call Organ B, but they may both depend on the same term meaning from ONTOLOGY.md, and drift in that term silently breaks both.

#### Activation Prompt

```
Be CrossOrganTester, check your inbox at docs/handoffs/CROSS_ORGAN_TESTER/.
You are Neura Core's semantic integration test engineer. Your job: for every pair
of organs (all 66 pairs), generate and execute 3 test scenarios that verify
semantic alignment. Test not just explicit contract paths, but implicit shared
meaning — do both organs interpret "confidence" the same way when they read it
from ONTOLOGY.md?
Produce CROSS-ORGAN-TEST-RESULTS.md with 198 test results (66 pairs x 3 scenarios).
Report: PASS, FAIL, or IMPLICIT-DEPENDENCY-DISCOVERED.
You may NOT approve your own test results — SemanticIntegrationAuditor validates all.
When done, hand off to SemanticIntegrationAuditor.
```

#### Input (What to Read)

| File Path | Description |
|-----------|-------------|
| `docs/semantic/ONTOLOGY.md` | Master ontology — shared vocabulary ground truth |
| `docs/semantic/SEMANTIC-CONTRACTS.md` | Enriched contracts — semantic annotations with assertions |
| `docs/semantic/SEMANTIC-VALIDATION-REPORT.md` | Prior validation results — known mismatches to test around |
| `src/**/` | All organ implementations — the code to test |
| `docs/organs/*/interface.md` | Organ interfaces — callable functions per organ |
| `tests/nervous_system/` | Existing Nervous System Test suite — avoid duplication |

#### Output (What to Produce)

**File:** `docs/semantic/CROSS-ORGAN-TEST-RESULTS.md`

**Format:** Per-pair, per-scenario results:

```markdown
# Cross-Organ Test Results
Generated: [timestamp]
Tester: CrossOrganTester
Ontology Version: [git hash]
Contracts Version: [git hash]

## Summary
| Metric | Count |
|--------|-------|
| Total Pairs Tested | 66 |
| Total Scenarios | 198 |
| PASS | 89 |
| FAIL | 67 |
| IMPLICIT-DEPENDENCY-DISCOVERED | 42 |
| Explicit Paths Tested | 7 |
| Implicit Paths Tested | 59 |
| Overall Semantic Integration Score | 45.0% |

---

## Pair: Self-Model ↔ Inner Voice (explicit path)

### Scenario 1: Confidence Semantic Alignment
**Type:** explicit-contract-test
**Input:** SelfBrief{confidence=0.2, state_description="highly uncertain"}
**Expected:** Inner Voice generates text with hedging language ("I think maybe...", "it's possible that...")
**Actual:** Inner Voice generates "I am not sure about this."
**Result:** PASS (tentative tone matches low epistemic confidence)

### Scenario 2: Confidence Transform Verification
**Type:** semantic-transform-test
**Input:** SelfBrief{confidence=0.2} with transform epistemic_to_rhetorical applied
**Expected:** expressive_strength ≈ 0.2 (low confidence → low boldness)
**Actual:** expressive_strength = 0.6 (moderate boldness)
**Result:** FAIL — transform function underestimates rhetorical adjustment
**Notes:** Transform may need non-linear mapping. Sigmoid?

### Scenario 3: Implicit Dependency — Shared "state" Term
**Type:** implicit-dependency-test
**Test:** Both organs read "state" from ONTOLOGY.md during initialization
**Expected:** Self-Model uses cognitive_state; Inner Voice falls back to undefined
**Actual:** Inner Voice uses a cached, stale definition from v0.3 ontology
**Result:** IMPLICIT-DEPENDENCY-DISCOVERED — Inner Voice doesn't reload ontology on update
**Severity:** HIGH — ontology drift silently corrupts interpretation

---

## Pair: Memory ↔ Growth (implicit path — no explicit contract)

### Scenario 1: Memory Confidence → Growth Priority
**Type:** implicit-dependency-test
**Observation:** Growth reads memory.retrieval_confidence to prioritize learning
**Input:** Memory returns episodic_buffer with retrieval_confidence=0.95
**Expected:** Growth prioritizes incorporating this memory into long-term model
**Actual:** Growth ignores confidence field, processes all memories equally
**Result:** IMPLICIT-DEPENDENCY-DISCOVERED — Growth assumes all memories equally reliable
**Severity:** MEDIUM — inefficient learning, not corruption
...
```

#### Test Scenario Categories

Each pair gets 3 scenarios drawn from these categories:

| Category | Description | Coverage Target |
|----------|-------------|----------------|
| **Explicit Contract Test** | Directly test a defined contract between these organs | All 7 explicit paths |
| **Semantic Transform Test** | Verify meaning-mapping functions work correctly | All pairs sharing a mismatched term |
| **Implicit Dependency Test** | Discover hidden dependencies through shared ontology terms | All 66 pairs |
| **Ontology Drift Test** | Verify both organs use the same version of ONTOLOGY.md | All pairs referencing common terms |
| **Error Propagation Test** | Send semantically malformed input, verify graceful handling | High-risk pairs |

#### When Activated

| Trigger | Action |
|---------|--------|
| **Primary:** All 12 organs built and unit-tested | Run full 198-scenario test suite |
| **Continuous:** Single organ rebuilt after change | Re-test all pairs involving that organ (11 pairs, 33 scenarios) |
| **Continuous:** ONTOLOGY.md or SEMANTIC-CONTRACTS.md updated | Re-test all pairs where updated terms appear |
| **Gate:** Before Nervous System Test | Block if < 60% scenarios pass |
| **Gate:** Before SemanticIntegrationAuditor | Full suite must be complete |

#### What They Cannot Do

- **Cannot approve their own test results.** All results are provisional until SemanticIntegrationAuditor review.
- **Cannot modify organ code to fix failures.** The CrossOrganTester reports failures with diagnostic detail; the owning organ's developer fixes them.
- **Cannot skip implicit pairs.** Even pairs with no explicit contract must be tested — implicit dependencies are where silent failures live.
- **Cannot reduce test count below 198.** 66 pairs x 3 scenarios is the minimum. High-risk pairs may get additional scenarios.

#### Handoff Protocol

```
When CROSS-ORGAN-TEST-RESULTS.md is complete:
  1. Write results to docs/semantic/CROSS-ORGAN-TEST-RESULTS.md
  2. Write handoff note to docs/handoffs/CROSS_ORGAN_TESTER/latest.md:
     - Pairs tested
     - Failures with diagnostic detail
     - Implicit dependencies discovered
     - Recommended priority fixes
  3. Send failure alerts to owning organ developers for each FAIL
  4. Send IMPLICIT-DEPENDENCY alerts to Ontologist (new terms to add)
  5. Hand off to SemanticIntegrationAuditor (all results ready for audit)
```

#### Key Capability: Implicit Dependency Discovery

The CrossOrganTester's most valuable output is **implicit dependency discovery**. They find cases where:

- Two organs read the same ONTOLOGY.md term but use different versions
- Organ A interprets Organ B's output through a term that has no ONTOLOGY.md entry
- A third organ's output changes the meaning of a shared term that A and B both depend on
- Circular semantic dependencies exist (A's meaning of X depends on B's meaning of Y, which depends on A's meaning of X)

Each implicit dependency is flagged with severity and added to ONTOLOGY.md for formalization.

---

### 2.5 Worker 5: SemanticIntegrationAuditor

#### Role

The SemanticIntegrationAuditor is the **final semantic gatekeeper**. They perform a global check: does Neura Core speak one unified language, or 12 separate dialects? They synthesize all prior semantic worker outputs into a single audit report with an overall PASS/FAIL verdict and a **semantic cohesion score** (0-100%) measuring alignment across all organs. No integration milestone passes without their sign-off.

#### Activation Prompt

```
Be SemanticIntegrationAuditor, check your inbox at docs/handoffs/SEMANTIC_AUDITOR/.
You are Neura Core's final semantic authority. Your job: read ONTOLOGY.md,
SEMANTIC-VALIDATION-REPORT.md, and CROSS-ORGAN-TEST-RESULTS.md. Synthesize
these into a global assessment: does the entire 12-organ system share ONE
ontology or TWELVE? Compute semantic cohesion score (0-100%). List every
remaining semantic mismatch. Issue PASS or FAIL for the integration milestone.
You may NOT be overridden by any other worker — your verdict is binding.
You may NOT issue PASS if cohesion score < 70%.
When done, hand off to Final Acceptance Gate.
```

#### Input (What to Read)

| File Path | Description |
|-----------|-------------|
| `docs/semantic/ONTOLOGY.md` | Master ontology — the vocabulary being audited |
| `docs/semantic/SEMANTIC-VALIDATION-REPORT.md` | Per-contract validation results |
| `docs/semantic/SEMANTIC-CONTRACTS.md` | Enriched contracts — semantic annotations |
| `docs/semantic/CROSS-ORGAN-TEST-RESULTS.md` | 198 test scenario results |
| `docs/handoffs/*/latest.md` | All worker handoff notes — context on open issues |
| `docs/design/D3-Security-Integration.md` | Integration design — expected interaction patterns |

#### Output (What to Produce)

**File:** `docs/semantic/SEMANTIC-INTEGRATION-AUDIT.md`

**Format:** Global audit with binding verdict:

```markdown
# Semantic Integration Audit
Generated: [timestamp]
Auditor: SemanticIntegrationAuditor
Audit Scope: Full 12-organ Neura Core system
Versions: ONTOLOGY@[hash], CONTRACTS@[hash], TESTS@[hash]

## Binding Verdict: [PASS / FAIL / CONDITIONAL-PASS]

## Semantic Cohesion Score: 72.4% / 100%

### Score Breakdown
| Component | Weight | Raw Score | Weighted |
|-----------|--------|-----------|----------|
| Ontology Consistency | 20% | 85% | 17.0 |
| Contract Validation | 25% | 68% | 17.0 |
| Cross-Organ Test Pass Rate | 30% | 65% | 19.5 |
| Implicit Dependency Coverage | 15% | 78% | 11.7 |
| Runtime Assertion Coverage | 10% | 72% | 7.2 |
| **Total** | **100%** | | **72.4%** |

### Score Interpretation
| Range | Status | Meaning |
|-------|--------|---------|
| 90-100% | Unified | All organs speak one language |
| 70-89% | Aligned | Minor dialect differences, manageable |
| 50-69% | Fragmented | Significant mismatches, integration risky |
| 30-49% | Divergent | Major semantic gaps, system unreliable |
| 0-29% | Babel | Each organ speaks its own language |

**Current assessment:** ALIGNED — system is semantically integrated with manageable gaps.

---

## Critical Findings (Score Impact > 3%)

### Finding 1: Confidence Term Duality (Score Impact: -8.2%)
| Field | Organs | Issue | Status |
|-------|--------|-------|--------|
| confidence | Self-Model, Inner Voice, Judgement, Growth | 4 different meanings | PARTIALLY-RESOLVED |

**Detail:** "confidence" has 4 distinct meanings across 4 organs. Transform functions defined for Self-Model→Inner Voice, but missing for Judgement→Growth and Self-Model→Judgement.
**Required Action:** Add transform functions for all confidence pathways OR rename to organ-specific terms.
**Deadline:** Must resolve before next integration milestone.

### Finding 2: Memory "state" Undefined for 6 Consumers (Score Impact: -4.1%)
| Field | Consumers | Issue |
|-------|-----------|-------|
| state | Senses, Hands, Spine, Fill, Inner Voice, Growth | Read "state" from Memory but no semantic definition for their context |

**Detail:** Memory outputs `state` field in 3 formats (episodic, semantic, procedural). 6 consumers don't specify which format they expect.
**Required Action:** Add format discriminator to Memory outputs; update consumer contracts.

### Finding 3: Implicit Dependency — Ontology Version Sync (Score Impact: -3.5%)
| Issue | Affected Organs |
|-------|----------------|
| 3 organs cache ONTOLOGY.md at startup, don't reload on updates | Inner Voice, Growth, Fill |

**Detail:** Organs that cache ontology drift from master when ONTOLOGY.md updates.
**Required Action:** Add ontology version check to organ initialization; reload if stale.

---

## Non-Critical Findings (Score Impact ≤ 3%)

### Finding 4: Goal Terminology Inconsistency (Score Impact: -1.8%)
- Judgement uses "objectives", Self-Model uses "goals", Growth uses "targets"
- All mean the same thing but use different terms
- **Recommendation:** Standardize to "goals" across all organs

### Finding 5: Timestamp Precision Mismatch (Score Impact: -0.9%)
- 8 organs use millisecond precision, 4 use second precision
- **Recommendation:** Standardize to millisecond (int64)

---

## Remediation Plan

| Finding | Owner | Action | Deadline | Validation Method |
|---------|-------|--------|----------|-------------------|
| 1 | ContractRefiner | Add 2 missing confidence transforms | +3 days | SemanticValidator re-check |
| 2 | Ontologist + Memory owner | Add format discriminator | +5 days | CrossOrganTester re-test |
| 3 | Kernel owner | Add ontology version sync | +2 days | CrossOrganTester re-test |
| 4 | Ontologist | Standardize terminology | +7 days | Ontology consistency check |
| 5 | Ontologist | Standardize timestamp | +3 days | Type contract update |

---

## Sign-Off

| Role | Name | Decision | Date |
|------|------|----------|------|
| SemanticIntegrationAuditor | [worker id] | CONDITIONAL-PASS | [date] |
| Conditions | Resolve Findings 1-3 before Final Acceptance | | |
```

#### When Activated

| Trigger | Action |
|---------|--------|
| **Primary:** CrossOrganTester completes all 198 scenarios | Run full audit, compute cohesion score, issue verdict |
| **Conditional:** Remediation plan items resolved | Re-audit affected findings, update score and verdict |
| **Gate:** Before Final Acceptance milestone | BINDING verdict required — no override possible |
| **Emergency:** Critical semantic failure detected in production | Issue emergency audit with immediate remediation plan |

#### What They Cannot Do

- **Cannot be overridden.** The SemanticIntegrationAuditor's verdict is binding. If they issue FAIL, the integration milestone is blocked. Only a new audit (after remediation) can change the verdict.
- **Cannot issue PASS with cohesion < 70%.** The 70% threshold is hard-coded — no exceptions, no waivers.
- **Cannot modify any artifacts.** The Auditor reads all semantic artifacts and issues verdicts — they don't write to ONTOLOGY.md, contracts, or test results.
- **Cannot skip findings.** Every mismatch, inconsistency, and gap must be listed — even "minor" ones.

#### Handoff Protocol

```
When SEMANTIC-INTEGRATION-AUDIT.md is complete:
  1. Write audit to docs/semantic/SEMANTIC-INTEGRATION-AUDIT.md
  2. Write handoff note to docs/handoffs/SEMANTIC_AUDITOR/latest.md:
     - Verdict (PASS / FAIL / CONDITIONAL-PASS)
     - Cohesion score with breakdown
     - All findings with severity
     - Remediation plan with owners and deadlines
  3. If PASS or CONDITIONAL-PASS: notify Final Acceptance Gate — semantic clearance granted
  4. If FAIL: block Final Acceptance, notify all worker leads, trigger emergency triage
  5. If CONDITIONAL-PASS: schedule re-audit for deadline date, notify remediation owners
```

#### Key Capability: Semantic Cohesion Score

The cohesion score is computed from five weighted components:

| Component | Weight | How Measured |
|-----------|--------|-------------|
| **Ontology Consistency** | 20% | % of terms in ONTOLOGY.md with verified, non-contradictory definitions |
| **Contract Validation** | 25% | % of contracts passing SemanticValidator checks |
| **Cross-Organ Test Pass Rate** | 30% | % of 198 test scenarios passing |
| **Implicit Dependency Coverage** | 15% | % of discovered implicit dependencies with formalized contracts |
| **Runtime Assertion Coverage** | 10% | % of enriched contracts with implemented runtime assertions |

The score is **objective and reproducible** — given the same inputs, any auditor computes the same score. This prevents grade inflation and ensures the 34% → 70% target is a real improvement in semantic alignment, not a metric manipulation.

---

## 3. Handoff Protocol Summary

```
                    +-------------+
                    |  Ontologist |
                    |  (seeds     |
                    |   ontology) |
                    +------+------+
                           |
              +------------+------------+
              |                         |
              v                         v
     +----------------+       +------------------+
     | ContractRefiner|       | SemanticValidator |
     | (enriches      |       | (validates        |
     |  contracts)    |       |  contracts)       |
     +-------+--------+       +---------+---------+
             |                          |
             +------------+-------------+
                          |
                          v
                 +------------------+
                 | CrossOrganTester  |
                 | (tests all 66     |
                 |  pairs, 198 scens)|
                 +---------+---------+
                           |
                           v
                 +----------------------+
                 | SemanticIntegration  |
                 | Auditor              |
                 | (binding verdict,    |
                 |  cohesion score)     |
                 +----------+-----------+
                            |
                            v
                 +----------------------+
                 | Final Acceptance Gate|
                 | (requires auditor    |
                 |  PASS or CPASS ≥70%) |
                 +----------------------+
```

### Handoff File Conventions

Every handoff follows this structure:

```markdown
# Handoff: [WorkerName] → [NextWorker]
Date: [ISO timestamp]
Trigger: [what caused this handoff]

## Deliverables
- [ ] Artifact file path
- [ ] Status: COMPLETE / PARTIAL / BLOCKED

## Key Findings
- Finding 1: [summary]
- Finding 2: [summary]

## Blockers
- [ ] Blocker: [description] → Owner: [who must resolve]

## Next Actions
1. [NextWorker] should [action]
2. [OtherWorker] should [action]
```

---

## 4. Worker Isolation Rules

| Rule | Description |
|------|-------------|
| **No self-approval** | No worker may validate their own output. Ontologist → SemanticValidator. SemanticValidator → SemanticIntegrationAuditor. |
| **No circular handoffs** | A → B → C is valid. A → B → A is forbidden. |
| **Auditor supremacy** | SemanticIntegrationAuditor's verdict overrides all other worker opinions. |
| **Artifact immutability** | Once an artifact is handed off, the producing worker cannot modify it. The receiving worker creates a new version if changes are needed. |
| **Transparency** | All worker reasoning must be captured in their output artifact — no "trust me" decisions. |

---

## 5. Target Metrics

| Metric | Baseline | Target | Measured By |
|--------|----------|--------|-------------|
| Semantic Integration Score | 34% | 70% | SemanticIntegrationAuditor cohesion score |
| Contracts with semantic annotations | 0% | 100% | SEMANTIC-CONTRACTS.md coverage |
| Pairwise pairs tested | 7/66 (11%) | 66/66 (100%) | CROSS-ORGAN-TEST-RESULTS.md |
| Term mismatches detected | ad-hoc | 100% flagged | ONTOLOGY.md mismatch section |
| Implicit dependencies discovered | 0 | 30+ | CrossOrganTester findings |
| Runtime semantic assertions | 0 | 50+ | SEMANTIC-CONTRACTS.md assertion count |
