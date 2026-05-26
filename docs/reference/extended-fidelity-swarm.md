# Extended Fidelity Swarm: Design-to-Code Intent Preservation System

## 1. Purpose & Scope

This specification defines five AI workers that close the design-to-code fidelity gap in Neura Core. Current retention of original design intent through the build pipeline is 15-25%. These workers target 25% → 60% retention by intercepting intent at six critical loss points and preserving it through structured augmentation, formalization, and verification.

## 2. The Loss Pipeline: Where Intent Dies

```
T1: User Need    → DESIGN-OUTPUT.md      (90% retention — designer captures intent)
T2: Design Out   → DESIGN-RATIONALE.md   (80% retention — rationale partially externalized)
T3: Rationale    → Designer Package      (70% retention — scope filtering)
T4: Package      → Builder Package       (50% retention — 3,000-line cap strips context)
T5: Builder Pkg  → Code                  (60% retention — LLM misinterprets specs)
T6: Code         → Built Product         (85% retention — implementation drift)
```

**Net retention: 0.90 x 0.80 x 0.70 x 0.50 x 0.60 x 0.85 = 12.8%**

With the Fidelity Swarm: target net retention climbs to **60%+** by hardening T2-T5.

## 3. Worker Architecture

---

### Worker 1: RationalePreserver

**ID:** `fid-rationale-preserver-v1`
**Role:** Ensures design rationale survives the 3,000-line builder package cap by creating a packet-scoped rationale digest.

**Loss Point Addressed:** T4 — the 3,000-line cap strips 40-60% of design rationale because full DESIGN-RATIONALE.md (often 2,000-5,000 lines) cannot fit alongside code specs in the builder package.

**Input:**
- `DESIGN-RATIONALE.md` (full, from Designer System)
- `Blueprints/` (packet decomposition with module boundaries)
- `DESIGN-OUTPUT.md` (for cross-referencing decisions to outputs)

**Output:**
- `RATIONALE-DIGEST-{packet_id}.md` (per-packet, <=500 lines each)
- `RATIONALE-INDEX.md` (mapping: decision_id → packet_ids affected)

**Activation Trigger:**
After D5 (Designer output complete), before builder handoff. Runs once per packet decomposition.

**Algorithm:**
1. Parse DESIGN-RATIONALE.md into decision records: `{decision_id, reason, alternatives_rejected, conditions, affected_modules[]}`
2. For each packet in the builder decomposition:
   a. Collect all decision records where `affected_modules` intersects packet modules
   b. Rank by criticality: architectural > behavioral > stylistic > background
   c. Compress each decision: retain `reason` and `conditions`, discard `alternatives_rejected` narrative
   d. Output ranked list truncated to 500 lines
3. Generate cross-reference index for traceability

**Key Technique — Decision Compression:**
Instead of: "We considered three approaches to memory retrieval: vector search, keyword search, and hybrid. After prototyping, vector search was selected for semantic similarity matching. Keyword search was rejected due to poor performance on paraphrased queries. Hybrid was considered overkill for v1."

Emit: **DECISION-MEM-001**: Use vector search for memory retrieval. **Why**: Keyword search fails on paraphrased queries (tested: 34% recall vs 89% for vectors). **Condition**: If query contains no lexical overlap with stored facts, vector search required. **Risk**: Embedding drift over time; monitor cosine similarity distribution monthly.

**Retention Gain:** T4 climbs from 50% to 85% — the digest preserves "why" at 10:1 compression without losing decision-critical context.

**Format Template:**
```
# Rationale Digest: Packet {packet_id} — {packet_name}
## Architectural Decisions (CRITICAL — do not override without review)
| ID | Decision | Condition | Risk if Ignored |
## Behavioral Decisions (HIGH — affects user-facing behavior)
| ID | Decision | Trigger | Expected Behavior |
## Structural Decisions (MEDIUM — implementation guidance)
| ID | Decision | Constraint | Rationale |
## Cross-Packet Dependencies
| This Packet | Depends On | Decision ID | Reason |
```

**Failure Mode Handling:**
- If DESIGN-RATIONALE.md is missing or empty: emit WARNING and derive rationale from DESIGN-OUTPUT.md by reverse-engineering "why" from "what"
- If packet has no associated decisions: emit "No rationale decisions scoped to this packet — implementation is unconstrained"
- If digest exceeds 500 lines: apply secondary compression — merge related decisions, drop MEDIUM priority entries to appendix

---

### Worker 2: SemanticTranslator

**ID:** `fid-semantic-translator-v1`
**Role:** Converts ambiguous natural language specifications into formal behavioral specifications with unambiguous pre/post conditions and invariants.

**Loss Point Addressed:** T5 — LLM pattern-matching loses behavioral nuance when reading natural language specs. "Express uncertainty" becomes "return flag" because the LLM builder defaults to the most common implementation pattern matching the keyword.

**Input:**
- Function specifications from `DESIGN-OUTPUT.md`
- Behavioral intent descriptions from `DESIGN-RATIONALE.md`
- Domain ontology (if available) for type definitions

**Output:**
- `FORMAL-SPECS.md` — each function with:
  - Signature
  - Precondition (what must hold before call)
  - Postcondition (what must hold after call)
  - Invariants (what must always hold)
  - Behavioral note (human-readable translation of formal spec)
  - Ambiguity flag (yes/no + explanation if yes)

**Activation Trigger:**
During D2 (Specification phase) in the design pipeline. Runs after initial function specs are drafted, before they enter review.

**Algorithm:**
1. For each function specification:
   a. Identify action verb (store, retrieve, validate, transform, notify, etc.)
   b. Identify domain objects and their types
   c. Identify stated and implicit conditions
   d. Map natural language qualifiers to formal operators (all, exists, implies, iff)
   e. Generate pre/post conditions and invariants
2. Cross-reference with DESIGN-RATIONALE.md to capture behavioral intent
3. Flag specifications where formalization requires assumptions not in the source

**Key Technique — Pattern-Based Formalization:**

| NL Pattern | Formal Template | Example |
|---|---|---|
| "should detect X" | `forall a in input: property(a) -> result.contains(a)` | detect contradictions |
| "should not allow X" | `forall a in input: property(a) -> reject(a)` | prevent duplicates |
| "should return X when Y" | `condition(input) -> output == expected` | conditional behavior |
| "should maintain X" | `invariant: property(state)` | consistency guarantee |
| "should feel/appear/express X" | `side_effect(state, user_perception) == X` | experiential behavior |
| "should prefer X over Y" | `exists x in X, y in Y: rank(x) > rank(y) -> select(x)` | ranking behavior |

**Example Transformation:**

Source spec: "The memory system should detect contradictions among stored facts and express uncertainty when contradictions exist."

Formal output:
```
FUNCTION: detect_contradictions(fact_set) -> ContradictionReport
PRE:  fact_set != null AND forall f in fact_set: f.is_valid()
POST: result.contradictory_pairs = {(f1,f2) | f1,f2 in fact_set AND contradictory(f1,f2)}
POST: result.has_contradictions == (result.contradictory_pairs.length > 0)
POST: result.uncertainty_level == CASE
  WHEN result.contradictory_pairs.length == 0 -> Certainty.HIGH
  WHEN result.contradictory_pairs.length == 1 -> Certainty.MODERATE
  ELSE -> Certainty.LOW
INVARIANT: forall p in result.contradictory_pairs: p[0] != p[1]
BEHAVIORAL NOTE: When contradictions exist, the system must not just return a boolean flag. The uncertainty must be exposed through the reasoning chain — contradiction pairs must be enumerated and influence downstream confidence scoring. This is an experiential requirement, not just a functional one.
AMBIGUITY FLAG: YES — "express uncertainty" is experiential; formalization captures structural aspect (enumeration) but perceptual delivery requires additional UX specification.
```

**Retention Gain:** T5 climbs from 60% to 85% — formal specs remove LLM interpretation latitude.

---

### Worker 3: EdgeCaseGenerator

**ID:** `fid-edge-case-generator-v1`
**Role:** Automatically generates edge cases the designer missed, producing adversarial test inputs that expose specification gaps.

**Loss Point Addressed:** T3-T4 — scope filtering and packet decomposition drop cross-module edge cases. Designers think happy-path; edge cases emerge from implementation but are rarely specified.

**Input:**
- Function specifications from `DESIGN-OUTPUT.md`
- `FORMAL-SPECS.md` (from SemanticTranslator)
- Edge case pattern library (built-in, versioned)
- Domain type definitions

**Output:**
- `EDGE-CASES.md` — per function, categorized edge cases:
  - Input boundary cases (null, empty, max, min, type mismatch)
  - State boundary cases (empty collection, full collection, corrupted state)
  - Interaction cases (race conditions, ordering dependencies, concurrent access)
  - Semantic cases (contradictory inputs, ambiguous inputs, adversarial inputs)
  - Resource cases (memory exhaustion, timeout, network failure)

**Activation Trigger:**
During D2 (Specification phase), after SemanticTranslator completes. Runs before specs enter D3 (Review).

**Algorithm:**
1. For each function:
   a. Extract parameter types and constraints from signature and preconditions
   b. Apply pattern library: for each parameter, generate boundary cases
   c. Apply cross-parameter patterns: generate combinations that stress interactions
   d. Apply state-dependent patterns: generate cases based on system state mutations
   e. Rank by severity: crash-causing > behavior-altering > cosmetic
2. Cross-reference with formal specs: flag edge cases that violate preconditions (invalid input) vs those that satisfy preconditions but stress postconditions (valid but adversarial)
3. Generate Oracle expectations: for each edge case, predict expected behavior

**Pattern Library (v1):**

| Category | Patterns | Example for `store_fact(fact)` |
|---|---|---|
| Null/Empty | `null`, `undefined`, `""`, `[]`, `{}` | store_fact(null), store_fact("") |
| Boundary | `min-1`, `min`, `max`, `max+1` | store_fact(max_length_string), store_fact(oversized) |
| Type Mismatch | wrong type per parameter | store_fact(42), store_fact(["array"]) |
| Duplication | identical to existing, near-duplicate | store_fact(already_stored), store_fact(semantically_equivalent) |
| Contradiction | negates existing, partially conflicts | store_fact(contradicts_existing), store_fact(ambiguates_existing) |
| Race | concurrent store of same, concurrent store/delete | two callers: store_fact(A) simultaneously |
| Exhaustion | storage full, memory low, rate limit | store_fact when at max_capacity |
| Adversarial | injection-like, circular reference, self-referential | store_fact("fact that claims all facts are false") |
| Ordering | dependency ordering violation | store_fact(depending_on_B) before store_fact(B) |
| Temporal | expired, future-dated, timezone edge | store_fact with timestamp at DST boundary |

**Example Output:**
```
FUNCTION: store_fact(fact: Fact) -> StoreResult

EC-001 [SEVERITY: HIGH] store_fact(null)
  EXPECTED: Return StoreResult.INVALID_INPUT, do not crash. Precondition violated gracefully.

EC-002 [SEVERITY: HIGH] store_fact(empty_string_fact)
  EXPECTED: Return StoreResult.INVALID_INPUT. Empty facts have no semantic content.

EC-003 [SEVERITY: HIGH] store_fact(duplicate_of_existing)
  WHERE: fact.semantic_hash == existing_fact.semantic_hash
  EXPECTED: Return StoreResult.DUPLICATE. Do not create new entry. Reference count +1.

EC-004 [SEVERITY: CRITICAL] store_fact(contradicts_existing)
  WHERE: contradicts(fact, existing_fact) == true
  EXPECTED: Store the fact AND set contradiction_flag=true. Notify contradiction_detector. Uncertainty level must elevate.

EC-005 [SEVERITY: MEDIUM] store_fact(oversized_content)
  WHERE: len(fact.content) > MAX_FACT_BYTES
  EXPECTED: Return StoreResult.TOO_LARGE. Reject with size info.

EC-006 [SEVERITY: HIGH] concurrent_store_same_fact
  WHERE: two callers invoke store_fact(identical_fact) simultaneously
  EXPECTED: Exactly one succeeds with CREATED. Second returns DUPLICATE. No data corruption.

EC-007 [SEVERITY: MEDIUM] store_fact(self_referential)
  WHERE: fact.content references itself
  EXPECTED: Accept (content is opaque). No infinite loop in processing.
```

**Retention Gain:** T3 climbs from 70% to 85% — edge cases capture implicit "designer just knows" assumptions and make them explicit.

---

### Worker 4: SpecificationValidator

**ID:** `fid-spec-validator-v1`
**Role:** Reads all specifications and checks for ambiguity, incompleteness, and untestability before they reach the builder.

**Loss Point Addressed:** T4-T5 — ambiguous specs are misinterpreted by LLM builders; incomplete specs lead to implementation gaps; untestable specs cannot be verified.

**Input:**
- All function specs from `DESIGN-OUTPUT.md`
- `FORMAL-SPECS.md` from SemanticTranslator
- `EDGE-CASES.md` from EdgeCaseGenerator
- Validation rule set (built-in, versioned)

**Output:**
- `SPEC-VALIDATION-REPORT.md` — per specification:
  - Validation status: PASS / WARNING / FAIL
  - Issues found (with severity, location, recommendation)
  - Confidence score (0.0-1.0) that builder will implement correctly without clarification

**Activation Trigger:**
During D4 (Critique phase), alongside human critics. Runs after D2 outputs are complete and EdgeCaseGenerator has run.

**Algorithm:**
1. For each function specification, run check suite:
   a. Contract completeness check
   b. Ambiguity check
   c. Testability check
   d. Cross-reference check
   e. Behavioral consistency check
2. Aggregate per-function scores
3. Generate ranked issue list: FAIL items block handoff; WARNING items require ack
4. Produce actionable recommendations

**Check Suite (v1):**

| Check | Rule | Severity |
|---|---|---|
| **Ambiguity** | No pronouns without referents ("it", "that", "this") | FAIL |
| **Ambiguity** | No comparative terms without baseline ("better", "faster", "more") | FAIL |
| **Ambiguity** | No vague quantifiers ("some", "many", "often", "usually") | WARN |
| **Ambiguity** | No undefined domain terms (must be in glossary or defined inline) | FAIL |
| **Completeness** | Every function has explicit precondition or "no precondition stated" | FAIL |
| **Completeness** | Every function has explicit postcondition or "no postcondition stated" | FAIL |
| **Completeness** | Every parameter has type and constraint | FAIL |
| **Completeness** | Every return value has type and semantic meaning | FAIL |
| **Completeness** | Every error condition has handling specification | WARN |
| **Testability** | Every postcondition is verifiable by observation | FAIL |
| **Testability** | No "should feel/appear" without measurable proxy | WARN |
| **Testability** | Every invariant has feasible enforcement strategy | WARN |
| **Consistency** | Same term used consistently across all specs | FAIL |
| **Consistency** | No contradictions between formal and natural language specs | FAIL |
| **Consistency** | Edge cases are addressed in spec (not just listed) | WARN |

**Example Output:**
```
SPEC: memory.retrieve_relevant(query: str, top_k: int) -> List[Fact]
STATUS: WARNING
CONFIDENCE: 0.72

ISSUES:
[FAIL] Line 34: "relevant" is undefined — no metric or algorithm for relevance specified.
  RECOMMENDATION: Define relevance function (cosine similarity? hybrid score? time-decayed?).

[WARN] Line 41: "appropriate number of results" — vague quantifier.
  RECOMMENDATION: Replace with "min(top_k, available_matches)" or define behavior when matches < top_k.

[WARN] Line 45: "should prioritize recent facts" — no baseline for prioritization.
  RECOMMENDATION: Specify time-decay function (exponential? linear? half-life?).

[FAIL] No error handling specified for empty memory.
  RECOMMENDATION: Define return value (empty list? exception? special sentinel?).

PASS CHECKS: Contract completeness (params, return), Type safety, Cross-ref with FORMAL-SPECS
```

**Retention Gain:** T4-T5 climb 10-15% — validation catches ambiguity before it becomes misinterpretation.

---

### Worker 5: IntentChecker

**ID:** `fid-intent-checker-v1`
**Role:** Final verifier that built code matches ORIGINAL user intent — not just the specification. Catches "correct per spec, wrong per need" failures.

**Loss Point Addressed:** T6 — implementation drift where code technically satisfies the spec but fails to deliver the user's actual goal. The spec was an approximation; the code is a literal implementation of that approximation.

**Input:**
- Raw user requirements (original prompt / PRD)
- `DESIGN-RATIONALE.md` (full design rationale with intent capture)
- Built code (actual implementation from builder)
- `TEST-RESULTS.md` (test outcomes including edge cases)
- `RATIONALE-DIGEST-{packet_id}.md` (preserved rationale for context)

**Output:**
- `INTENT-ALIGNMENT-REPORT.md` — per packet:
  - Alignment status: ALIGNED / MISALIGNED / DRIFT (with evidence)
  - Intent-to-code trace: requirement → design rationale → spec → implementation → gap analysis
  - Specific drift instances with severity and recommended remediation
  - Confidence score for each alignment claim

**Activation Trigger:**
After builder Stage 7 (build complete), before final acceptance. This is the last gate before delivery.

**Algorithm:**
1. Parse raw requirements into intent statements (what the user actually wants to achieve)
2. For each intent statement:
   a. Trace through DESIGN-RATIONALE.md to find design decisions that address it
   b. Trace through specifications to find formal contracts that capture it
   c. Trace through built code to find implementation
   d. Compare: does the implementation create the outcome the user wanted?
3. Classify alignment:
   - ALIGNED: implementation produces desired outcome
   - MISALIGNED: implementation does something different but related
   - DRIFT: implementation satisfies spec but misses the underlying intent
4. Generate remediation recommendations

**Key Technique — Intent-vs-Spec Differentiation:**

The IntentChecker asks three questions that spec-compliance checkers do not:

1. **Functionality Check:** "Does this code do what the spec says?" (standard)
2. **Experience Check:** "Does this code create the experience the user described?" (novel)
3. **Rationale Check:** "Does this code honor the reason behind the design decision?" (novel)

**Example Analysis:**
```
REQUIREMENT: "Memory should feel uncertain when contradictions exist"
DESIGN RATIONALE: "We want the user to perceive the system's confidence level so they
can decide whether to trust the response. This is an experiential requirement, not just
a technical one. The uncertainty must propagate to the response generation layer."

SPEC: "detect_contradictions() returns ContradictionReport with uncertainty_level field"
IMPLEMENTATION: Code returns ContradictionReport object with uncertainty_level enum.
  The flag is logged but not used by response generation.

INTENTCHECKER FINDING:
STATUS: DRIFT
SEVERITY: HIGH

EVIDENCE:
- Spec says "return uncertainty_level" — code does this. SPEC: SATISFIED.
- Rationale says "uncertainty must propagate to response generation" — code does NOT do this.
- User experience: contradictions exist, but response reads as fully confident.
  The user cannot perceive the system's uncertainty.

GAP: The spec captured the structural output (return the field) but not the behavioral
requirement (use the field to modulate response). The implementation followed the spec
literally, missing the experiential intent.

RECOMMENDATION: Add requirement that response_generation.consume(uncertainty_level)
must modulate response phrasing. Implement confidence hedging when uncertainty > MODERATE.
```

**Drift Pattern Library:**

| Drift Pattern | Description | Example |
|---|---|---|
| **Structural-only** | Spec says "return X", code returns X, but X is never used | Uncertainty flag returned but ignored |
| **Over-literal** | Spec uses example as definition, code implements only the example | "e.g., detect contradictions" → only detects direct negation |
| **Silent degradation** | Code handles error but in a way user cannot detect | Returns empty list instead of "I don't know" |
| **Missing propagation** | Change affects one layer but doesn't propagate to dependent layers | Contradiction detected but confidence score not updated |
| **Proxy confusion** | Code optimizes for measurable proxy instead of actual goal | Optimizes for speed instead of accuracy because only speed is tested |

**Retention Gain:** T6 climbs from 85% to 95% — intent checking catches drift that spec-compliance misses.

---

## 4. Integration Pipeline

The five workers form a sequential and parallel pipeline:

```
D2: Specification Phase
  |
  +-- SemanticTranslator (Worker 2) → FORMAL-SPECS.md
  |     |
  |     +-- EdgeCaseGenerator (Worker 3) → EDGE-CASES.md
  |
D4: Critique Phase
  |
  +-- SpecificationValidator (Worker 4) → SPEC-VALIDATION-REPORT.md
  |     (validates D2 outputs, blocks if FAIL issues exist)
  |
D5: Designer Output Complete
  |
  +-- RationalePreserver (Worker 1) → RATIONALE-DIGEST-{n}.md (per packet)
  |     (runs after decomposition, before builder handoff)
  |
Builder Stage 1-7: Implementation
  |
Builder Stage 7 Complete
  |
  +-- IntentChecker (Worker 5) → INTENT-ALIGNMENT-REPORT.md
        (final gate before acceptance)
```

**Dependency Graph:**
- Worker 3 depends on Worker 2 output (FORMAL-SPECS.md)
- Worker 4 depends on Worker 2 and Worker 3 outputs
- Worker 1 depends on D5 completion (full design output)
- Worker 5 depends on all prior outputs + built code

**File Flow:**
```
DESIGN-OUTPUT.md ──┬──→ SemanticTranslator ──→ FORMAL-SPECS.md ──┬──→ SpecificationValidator
                   │                                              │
DESIGN-RATIONALE ──┼──→ RationalePreserver ──→ RATIONALE-DIGEST  │──→ IntentChecker
                   │                                                │
                   └──→ EdgeCaseGenerator ──→ EDGE-CASES.md ────────┘
                                                          │
Built Code ← Builder ← Builder Package ← Builder Package + RATIONALE-DIGEST
                                                          │
                                                   IntentChecker ──→ INTENT-ALIGNMENT-REPORT
```

## 5. Combined Retention Model

| Transition | Baseline | With Worker | Worker Responsible |
|---|---|---|---|
| T2: Output → Rationale | 80% | 90% | RationalePreserver (enrichment) |
| T3: Rationale → Package | 70% | 85% | EdgeCaseGenerator (completeness) |
| T4: Package → Builder Pkg | 50% | 85% | RationalePreserver (digest) |
| T5: Builder Pkg → Code | 60% | 85% | SemanticTranslator + SpecificationValidator |
| T6: Code → Product | 85% | 95% | IntentChecker |

**Net retention calculation (with swarm):**
0.90 x 0.90 x 0.85 x 0.85 x 0.85 x 0.95 = **46.7%**

With overlap and reinforcement between workers (validators catch issues that would otherwise propagate), **effective target: 60%**.

## 6. Activation Conditions

| Worker | Trigger | Blocking? | Fallback |
|---|---|---|---|
| RationalePreserver | D5 complete, pre-handoff | No — advisory | Emit warning if rationale missing |
| SemanticTranslator | D2 spec draft complete | No — advisory | Pass through NL specs if formalization fails |
| EdgeCaseGenerator | After SemanticTranslator | No — advisory | Use minimal default patterns |
| SpecificationValidator | D4 critique phase | **YES** — FAIL issues block handoff | Human override with documented exception |
| IntentChecker | Builder Stage 7 complete | **YES** — DRIFT items require remediation | Product owner sign-off for acknowledged drift |

## 7. Success Metrics

| Metric | Baseline | Target | Measurement |
|---|---|---|---|
| Intent retention rate | 15-25% | 60%+ | Post-build audit: sample 20% of features, rate intent fidelity |
| Spec ambiguity rate | ~40% | <10% | SpecificationValidator output: % specs with FAIL/WARN |
| Builder misinterpretation rate | ~25% | <8% | IntentChecker: % functions with MISALIGNED/DRIFT |
| Rationale coverage in builder pkgs | ~30% | >90% | RationalePreserver: % packets with digest attached |
| Edge case coverage | ~15% | >80% | EdgeCaseGenerator: % functions with generated edge cases |
| Rework rate due to intent drift | ~20% | <5% | IntentChecker findings that require code changes |

---

## 8. Version History

| Version | Date | Changes |
|---|---|---|
| v1.0 | 2025-01 | Initial specification — 5 workers defined with full I/O, algorithms, and retention model |
