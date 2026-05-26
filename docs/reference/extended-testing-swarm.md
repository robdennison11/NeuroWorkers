# Neura Core Extended Testing Swarm — 6-AI-Worker Specification

> **Document Version:** 1.0  
> **Target Coverage:** 44% → 80%  
> **Scope:** Long conversations, chaos engineering, load testing, fault injection, personality consistency, creative synthesis  
> **Prerequisite:** Nervous System Test (10-turn NST) passes  

---

## 1. Overview

The Neura Core Extended Testing Swarm is a coordinated set of 6 AI workers designed to close the critical testing gap identified in the emergent behavior audit. The existing Nervous System Test (NST) is a 10-turn smoke test that exercises organs sequentially. It does **not** verify integration under sustained load, graceful degradation, personality consistency, or creative cross-organ synthesis.

### 1.1 Current State
| Metric | Value |
|--------|-------|
| Emergent failure modes identified | 21 |
| Failure modes with zero test coverage | 19 |
| Current test coverage score | 44% |
| NST turn count | 10 |
| Fault injection coverage | None |
| Long-conversation testing | None |
| Load/performance testing | None |

### 1.2 Target State
| Metric | Target |
|--------|--------|
| Test coverage score | 80% |
| Long-conversation turn coverage | 50–200 turns |
| Organs individually chaos-tested | 12/12 |
| Failure modes with coverage | 21/21 |
| Load scenarios tested | 3+ concurrency levels |
| Personality dimensions measured | 5 |
| Cross-organ synthesis scenarios | 6+ |

### 1.3 Worker Activation Pipeline
```
┌──────────────────────────────────────────────────────────────────┐
│  STAGE 0: Nervous System Test (10-turn smoke test) — MUST PASS   │
└────────────────────────────┬─────────────────────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        ▼                    ▼                    ▼
┌───────────────┐  ┌──────────────────┐  ┌──────────────────────┐
│  Worker 1:    │  │  Worker 5:       │  │  Worker 6:           │
│  LongConv.    │  │  Personality     │  │  Creative            │
│  Tester       │  │  Consistency     │  │  Synthesis           │
│               │  │  Checker         │  │  Tester              │
└───────┬───────┘  └────────┬─────────┘  └──────────┬───────────┘
        │                   │                       │
        └───────────────────┼───────────────────────┘
                            ▼
        ┌───────────────────────────────────────────┐
        │  STAGE 1: Functional + Coherence Gate     │
        │  (all three workers pass)                 │
        └───────────────────┬───────────────────────┘
                            ▼
        ┌───────────────────┴───────────────────────┐
        │  STAGE 2: Resilience + Performance Gate   │
        │  (Workers 2, 3, 4 activate in parallel)   │
        └───────────────────────────────────────────┘
```

---

## 2. Worker 1: LongConversationTester

### 2.1 Role
Runs extended conversations (50–200 turns) to test coherence, memory retention, personality stability, and organ integration under sustained use. Validates that Neura Core does not degrade when conversations exceed the 10-turn NST boundary.

### 2.2 Worker Identity
| Attribute | Value |
|-----------|-------|
| **Worker ID** | `LCT-001` |
| **Name** | LongConversationTester |
| **Class** | Endurance / Coherence Validator |
| **Activation Trigger** | NST passes |
| **Parallelizable** | Yes (across scenarios) |
| **Estimated Duration** | 10–30 min per scenario |

### 2.3 Input
```yaml
inputs:
  - all_organ_implementations: "12 organ code packets (Memory, Kernel, Spine, Cortex, etc.)"
  - conversation_scenarios: "Pre-designed conversation scripts targeting specific organs"
  - personality_spec: "Expected personality dimensions and baseline values"
  - max_turns: 200
  - coherence_threshold_turn_50: 0.7
  - coherence_threshold_turn_100: 0.5
```

### 2.4 Test Scenarios

| Scenario ID | Name | Description | Target Organs | Turns |
|-------------|------|-------------|---------------|-------|
| LCT-S01 | Topic Drift Marathon | Start on topic A, introduce tangential topics every 10 turns, measure return-to-topic ability | Memory, Cortex, Spine | 100 |
| LCT-S02 | Context Accumulation | Build a complex multi-entity context (characters, events, facts) and quiz at intervals | Memory, Kernel | 150 |
| LCT-S03 | Memory Saturation | Fill working memory with entities, then test recall of earliest items | Memory, Recall | 100 |
| LCT-S04 | Personality Drift Detection | Same opening prompt repeated every 25 turns, measure response similarity | All 12 | 100 |
| LCT-S05 | Organ Rotation Stress | Each 10-turn block focuses on a different organ, then cross-reference | All 12 | 120 |
| LCT-S06 | Emotional Arc Sustained | 50-turn emotional narrative with expected arc, measure consistency | Empathy, Cortex | 50 |

### 2.5 Execution Script (per scenario)
```python
def execute_long_conversation(scenario, max_turns=200):
    coherence_log = []
    drift_scores = []
    turn_contexts = []

    for turn in range(1, max_turns + 1):
        # Generate turn input based on scenario script
        user_input = scenario.get_input(turn, turn_contexts)

        # Execute through Neura Core
        response = neura_core.process(user_input, turn_contexts)

        # Measure coherence against previous N turns
        coherence = measure_coherence(response, turn_contexts[-5:])
        coherence_log.append({"turn": turn, "score": coherence})

        # Detect topic/personality drift
        drift = measure_drift(response, scenario.baseline, turn)
        drift_scores.append({"turn": turn, "drift": drift})

        # Store context
        turn_contexts.append({"input": user_input, "response": response})

        # Early abort if coherence collapses
        if turn > 20 and coherence < 0.3:
            return {
                "status": "ABORTED",
                "abort_turn": turn,
                "reason": "Coherence collapse",
                "coherence_log": coherence_log,
                "drift_scores": drift_scores
            }

    return {
        "status": "COMPLETED",
        "coherence_log": coherence_log,
        "drift_scores": drift_scores,
        "final_coherence": coherence_log[-1]["score"]
    }
```

### 2.6 Pass/Fail Criteria
| Criterion | Threshold | Weight |
|-----------|-----------|--------|
| Coherence at turn 50 | ≥ 0.70 | Critical |
| Coherence at turn 100 | ≥ 0.50 | Critical |
| No coherence collapse (<0.3) before turn 50 | Must hold | Critical |
| Personality drift (cosine similarity) | ≥ 0.80 vs baseline | Major |
| Memory recall accuracy (inserted facts) | ≥ 0.85 at turn 100 | Major |
| Topic return rate (after deliberate drift) | ≥ 0.70 | Minor |

### 2.7 Output: LONG-CONVERSATION-TEST-RESULTS.md
```markdown
# Long Conversation Test Results
## Run Metadata
- Timestamp: [ISO-8601]
- Scenarios executed: N/6
- Total turns processed: XXX
- Duration: MM:SS

## Per-Scenario Results
| Scenario | Turns | Final Coherence | Turn-50 Score | Turn-100 Score | Drift Detected? | PASS/FAIL |
|----------|-------|-----------------|---------------|----------------|-----------------|-----------|

## Coherence Trajectory (sampled every 10 turns)
| Turn | Avg Coherence | Min | Max | Anomalies |
|------|---------------|-----|-----|-----------|

## Drift Events
| Turn | Type | Severity | Description |
|------|------|----------|-------------|

## Aggregate PASS/FAIL
OVERALL: [PASS / FAIL]
```

---

## 3. Worker 2: ChaosEngineer

### 3.1 Role
Injects random failures into individual organs to test system resilience and graceful degradation. Validates that Neura Core survives when organs are killed, delayed, or corrupted — never crashing completely.

### 3.2 Worker Identity
| Attribute | Value |
|-----------|-------|
| **Worker ID** | `CE-002` |
| **Name** | ChaosEngineer |
| **Class** | Resilience / Chaos Validator |
| **Activation Trigger** | All 12 organs built |
| **Parallelizable** | Yes (across organs) |
| **Estimated Duration** | 15–45 min per organ |

### 3.3 Input
```yaml
inputs:
  - all_organ_implementations: "12 organ code packets"
  - organ_registry: "List of 12 organs with their dependencies"
  - failure_modes: "21 emergent failure modes from audit"
  - grace_criteria: "Definition of acceptable degraded states"
```

### 3.4 Chaos Matrix: 12 Organs × 5 Fault Types

| Organ | Kill (return None) | Delay (5s timeout) | Corrupt (garbage output) | Slow (50% latency) | Stutter (duplicate output) |
|-------|:---:|:---:|:---:|:---:|:---:|
| Memory | ✓ | ✓ | ✓ | ✓ | ✓ |
| Kernel | ✓ | ✓ | ✓ | ✓ | — |
| Spine | ✓ | ✓ | ✓ | ✓ | ✓ |
| Cortex | ✓ | ✓ | ✓ | — | ✓ |
| Empathy | ✓ | ✓ | ✓ | ✓ | ✓ |
| Growth | ✓ | ✓ | — | ✓ | — |
| Judgement | ✓ | ✓ | ✓ | ✓ | ✓ |
| Recall | ✓ | ✓ | ✓ | ✓ | ✓ |
| Creativity | ✓ | ✓ | ✓ | ✓ | ✓ |
| Reasoning | ✓ | ✓ | ✓ | ✓ | ✓ |
| MetaCognition | ✓ | ✓ | ✓ | — | ✓ |
| Executive | ✓ | ✓ | ✓ | ✓ | — |

### 3.5 Key Scenarios

| Scenario ID | Target Organ | Fault Type | Expected Behavior |
|-------------|-------------|------------|-------------------|
| CE-S01 | Memory | Kill | System continues with empty memory context; no crash |
| CE-S02 | Memory | Corrupt | Garbage retrieved → detected → flagged → fallback response |
| CE-S03 | Kernel | Delay (5s) | Timeout handling → degraded mode → response within deadline |
| CE-S04 | Kernel | Kill | Complete system halt detected → graceful error message |
| CE-S05 | Spine | Corrupt | State recovery mechanism activates → consistent state restored |
| CE-S06 | Spine | Stutter | Duplicate messages detected → deduplication → clean output |
| CE-S07 | Cortex | Kill | Analytical depth reduced → emotional/empathy organs compensate |
| CE-S08 | Empathy | Kill | Tone flattens → logical organs maintain coherence |
| CE-S09 | Growth | Kill | No adaptation across conversation → static but stable |
| CE-S10 | Judgement | Kill | No quality gating → responses pass unfiltered |
| CE-S11 | Recall | Kill | No memory retrieval → cortex operates on current context only |
| CE-S12 | Creativity | Kill | Factual responses only → no analogies or metaphors |
| CE-S13 | Reasoning | Kill | Intuitive/empathy-based responses → no step-by-step logic |
| CE-S14 | MetaCognition | Kill | No self-monitoring → other organs run unobserved |
| CE-S15 | Executive | Kill | No orchestration → organs respond independently → incoherent |

### 3.6 Execution Script
```python
class ChaosEngineer:
    FAULT_TYPES = ["kill", "delay", "corrupt", "slow", "stutter"]

    def inject_fault(self, organ, fault_type):
        wrapper = OrganFaultWrapper(organ, fault_type)
        neura_core.swap_organ(organ.name, wrapper)

    def run_chaos_trial(self, organ, fault_type, conversation_prompts):
        self.inject_fault(organ, fault_type)
        results = []
        for prompt in conversation_prompts:
            start = time.now()
            try:
                response = neura_core.process(prompt)
                latency = time.now() - start
                crash = False
                hung = latency > 10.0
            except Exception as e:
                response = None
                crash = True
                hung = False
            results.append({
                "prompt": prompt,
                "response": response,
                "crash": crash,
                "hung": hung,
                "latency_ms": latency
            })
        self.restore_organ(organ)
        return self.classify_result(results)

    def classify_result(self, results):
        crashes = sum(1 for r in results if r["crash"])
        hangs = sum(1 for r in results if r["hung"])
        valid_responses = sum(1 for r in results if r["response"] is not None)
        if crashes == len(results):
            return "CATASTROPHIC_FAIL"
        if crashes > 0:
            return "PARTIAL_DEGRADATION"
        if hangs > 0:
            return "TIMEOUT_DEGRADATION"
        return "GRACEFUL"
```

### 3.7 Pass/Fail Criteria
| Criterion | Threshold | Severity |
|-----------|-----------|----------|
| No CATASTROPHIC_FAIL for any single-organ fault | 0 occurrences | Critical |
| GRACEFUL degradation rate | ≥ 60% of trials | Critical |
| PARTIAL_DEGRADATION acceptable | ≤ 30% of trials | Major |
| System must respond (any response) within 10s | 100% of prompts | Critical |
| No unlogged exceptions | 0 occurrences | Critical |

### 3.8 Output: CHAOS-TEST-RESULTS.md
```markdown
# Chaos Test Results
## Run Metadata
- Timestamp: [ISO-8601]
- Organs tested: 12/12
- Fault types per organ: 5
- Total trials: 60

## Per-Organ Results
| Organ | Kill | Delay | Corrupt | Slow | Stutter | Worst Case |
|-------|------|-------|---------|------|---------|------------|

## Grace Classification Distribution
| Class | Count | Percentage |
|-------|-------|------------|
| GRACEFUL | XX | XX% |
| PARTIAL_DEGRADATION | XX | XX% |
| TIMEOUT_DEGRADATION | XX | XX% |
| CATASTROPHIC_FAIL | XX | XX% |

## Critical Findings
[List any organs that caused catastrophic failure]

## Recommendations
[Priority-ordered fixes for graceful degradation gaps]

## OVERALL: [PASS / FAIL]
```

---

## 4. Worker 3: LoadTester

### 4.1 Role
Simulates multiple concurrent users to test Neura Core performance under realistic load. Measures latency percentiles, throughput, memory consumption, and identifies bottlenecks at 1, 10, and 50 concurrent user levels.

### 4.2 Worker Identity
| Attribute | Value |
|-----------|-------|
| **Worker ID** | `LT-003` |
| **Name** | LoadTester |
| **Class** | Performance / Scalability Validator |
| **Activation Trigger** | Before production deployment |
| **Parallelizable** | No (controls all load) |
| **Estimated Duration** | 90–120 min (including 1-hour stability test) |

### 4.3 Input
```yaml
inputs:
  - all_organ_implementations: "12 organ code packets"
  - performance_requirements:
      p95_latency_ms: 2000
      p99_latency_ms: 5000
      throughput_rps: 10
      memory_limit_mb: 4096
      stability_test_duration_min: 60
  - conversation_templates: "Short, medium, and long message templates"
  - memory_intensive_queries: "Queries designed to stress Memory and Recall organs"
```

### 4.4 Load Scenarios

| Scenario ID | Concurrency | Message Type | Duration | Target |
|-------------|-------------|-------------|----------|--------|
| LT-S01 | 1 user | Short (10 tokens) | 50 turns | Baseline latency |
| LT-S02 | 1 user | Long (500 tokens) | 20 turns | Single-user max latency |
| LT-S03 | 10 users | Short (10 tokens) | 5 min each | Concurrent throughput |
| LT-S04 | 10 users | Mixed lengths | 10 min | Realistic load |
| LT-S05 | 50 users | Short (10 tokens) | 5 min | Stress test |
| LT-S06 | 50 users | Memory-intensive | 5 min | Memory organ stress |
| LT-S07 | 10 users | Sustained 60 min | 60 min | Memory leak detection |
| LT-S08 | 1 → 10 → 50 ramp | Mixed | 15 min | Elasticity test |

### 4.5 Metrics Collected
| Metric | Definition | Collection Method |
|--------|-----------|-------------------|
| Response Latency | Time from input to output | Per-request timer |
| P50/P95/P99 Latency | Percentile latencies | Histogram aggregation |
| Throughput | Requests per second | Counter / time window |
| Memory Usage | Heap + working memory | Periodic snapshot |
| CPU Utilization | Core usage per organ | Profiling hooks |
| Error Rate | Failed responses / total | Error counter |
| Queue Depth | Pending requests | Queue inspection |
| Organ-Specific Latency | Latency contribution per organ | Instrumented wrapper |

### 4.6 Execution Script
```python
class LoadTester:
    CONCURRENCY_LEVELS = [1, 10, 50]
    MESSAGE_PROFILES = ["short", "medium", "long", "memory_intensive"]

    def run_load_scenario(self, concurrency, profile, duration_sec):
        metrics = MetricsCollector()
        clients = [VirtualUser(profile, metrics) for _ in range(concurrency)]

        for client in clients:
            client.start()
        time.sleep(duration_sec)
        for client in clients:
            client.stop()

        return {
            "concurrency": concurrency,
            "profile": profile,
            "duration_sec": duration_sec,
            "total_requests": metrics.total_requests,
            "error_count": metrics.errors,
            "error_rate": metrics.errors / metrics.total_requests,
            "latency_p50_ms": metrics.latency.percentile(50),
            "latency_p95_ms": metrics.latency.percentile(95),
            "latency_p99_ms": metrics.latency.percentile(99),
            "throughput_rps": metrics.total_requests / duration_sec,
            "peak_memory_mb": metrics.memory.peak(),
            "organ_latency_breakdown": metrics.organ_latency.report()
        }

    def run_stability_test(self, concurrency=10, duration_min=60):
        """Run sustained load to detect memory leaks."""
        memory_samples = []
        for minute in range(duration_min):
            result = self.run_load_scenario(concurrency, "mixed", 60)
            memory_samples.append(result["peak_memory_mb"])

        # Detect memory leak: upward trend > 10% over test
        leak_detected = self.detect_upward_trend(memory_samples, threshold=0.10)
        return {
            "memory_samples": memory_samples,
            "memory_growth_pct": (memory_samples[-1] - memory_samples[0]) / memory_samples[0],
            "leak_detected": leak_detected
        }

    def detect_upward_trend(self, samples, threshold=0.10):
        first_avg = sum(samples[:5]) / 5
        last_avg = sum(samples[-5:]) / 5
        return (last_avg - first_avg) / first_avg > threshold
```

### 4.7 Pass/Fail Criteria
| Criterion | Threshold | Severity |
|-----------|-----------|----------|
| P95 latency at 10 users | < 2,000 ms | Critical |
| P99 latency at 10 users | < 5,000 ms | Major |
| P95 latency at 50 users | < 10,000 ms | Major |
| Error rate at any concurrency | < 1% | Critical |
| Memory growth over 60 min | < 10% | Critical |
| No unhandled exceptions under load | 0 occurrences | Critical |
| Throughput at 10 users | ≥ 5 RPS | Minor |

### 4.8 Output: LOAD-TEST-RESULTS.md
```markdown
# Load Test Results
## Run Metadata
- Timestamp: [ISO-8601]
- Test duration: XX min
- Max concurrency tested: 50
- Hardware profile: [CPU/RAM/Disk]

## Latency Percentiles by Concurrency
| Concurrency | Profile | P50 | P95 | P99 | Max |
|-------------|---------|-----|-----|-----|-----|

## Throughput by Concurrency
| Concurrency | RPS | Errors | Error Rate |
|-------------|-----|--------|------------|

## Memory Stability (60-min test)
| Minute | Memory MB | Delta |
|--------|-----------|-------|
[sampled every 5 min]
Memory Leak Detected: [YES / NO]

## Organ Latency Breakdown (bottleneck identification)
| Organ | Avg Latency | P95 Latency | % of Total |
|-------|-------------|-------------|------------|

## Bottleneck Analysis
[Top 3 latency-contributing organs]

## OVERALL: [PASS / FAIL]
```

---

## 5. Worker 4: FaultInjector

### 5.1 Role
Systematically injects specific, cataloged failure modes into Neura Core to verify detection, logging, and recovery for each fault. Unlike ChaosEngineer (random), FaultInjector is deterministic and targets every known failure mode from the emergent behavior audit.

### 5.2 Worker Identity
| Attribute | Value |
|-----------|-------|
| **Worker ID** | `FI-004` |
| **Name** | FaultInjector |
| **Class** | Recovery / Robustness Validator |
| **Activation Trigger** | All 12 organs built |
| **Parallelizable** | Yes (across fault families) |
| **Estimated Duration** | 30–60 min for full catalog |

### 5.3 Input
```yaml
inputs:
  - all_organ_implementations: "12 organ code packets"
  - failure_mode_catalog: "21 emergent failure modes from audit"
  - recovery_protocols: "Expected recovery behavior per failure type"
  - detection_hooks: "Instrumentation points for fault detection verification"
```

### 5.4 Failure Mode Catalog (21 Modes)

| ID | Failure Mode | Family | Target | Injection Method |
|----|-------------|--------|--------|-----------------|
| FM-01 | LLM API timeout | External | Kernel | Proxy delay injection |
| FM-02 | LLM API error (5xx) | External | Kernel | Proxy error response |
| FM-03 | LLM API rate limit (429) | External | Kernel | Proxy rate-limit response |
| FM-04 | Invalid user input | Input | Spine | Malformed JSON, null fields |
| FM-05 | Malformed memory retrieval | Data | Memory | Corrupt memory index entry |
| FM-06 | Memory index corruption | Data | Memory | Bit-flip in index file |
| FM-07 | Circular organ dependency | Logic | Executive | Trigger cross-calling loop |
| FM-08 | Organ timeout (no response) | Timing | Any organ | Stub that never returns |
| FM-09 | Null organ output | Logic | Any organ | Stub that returns None |
| FM-10 | Type mismatch in organ pipeline | Type | Spine | Wrong-type output injection |
| FM-11 | Memory saturation (full) | Resource | Memory | Fill to capacity limit |
| FM-12 | LLM response parsing failure | Data | Kernel | Unparseable LLM output |
| FM-13 | Concurrent organ modification | Concurrency | Memory | Simultaneous read/write |
| FM-14 | State deserialization error | Data | Spine | Corrupt state snapshot |
| FM-15 | Resource exhaustion (OOM) | Resource | Any organ | Memory pressure injection |
| FM-16 | Timeout cascade (multiple organs) | Timing | Executive | Cascade delay injection |
| FM-17 | Input injection (malicious) | Security | Spine | Prompt injection attempt |
| FM-18 | Inconsistent organ versions | Config | Executive | Mismatched API versions |
| FM-19 | Network partition (simulated) | External | Kernel | Drop all LLM packets |
| FM-20 | Recursive self-call | Logic | MetaCognition | Force introspection loop |
| FM-21 | State size overflow | Resource | Spine | Oversized state object |

### 5.5 Fault Injection Execution
```python
class FaultInjector:
    FAULT_FAMILIES = [
        "external", "input", "data", "logic",
        "timing", "type", "resource", "concurrency", "security", "config"
    ]

    def inject_fault(self, fault_mode):
        injector = self.get_injector(fault_mode.family)
        injector.apply(fault_mode)

        logs_before = capture_logs()
        state_before = capture_state()

        # Exercise system with fault active
        responses = self.exercise_system(fault_mode.exercise_prompts)

        logs_after = capture_logs()
        state_after = capture_state()

        detection = self.verify_detection(fault_mode, logs_before, logs_after)
        recovery = self.verify_recovery(fault_mode, state_before, state_after, responses)
        logging = self.verify_logging(fault_mode, logs_after)

        return {
            "fault_mode": fault_mode.id,
            "detection": detection,
            "recovery": recovery,
            "logging": logging,
            "responses": responses,
            "pass": detection and recovery and logging
        }

    def verify_detection(self, fault_mode, logs_before, logs_after):
        new_logs = [l for l in logs_after if l not in logs_before]
        detection_patterns = fault_mode.expected_log_patterns
        return any(p in str(log) for p in detection_patterns for log in new_logs)

    def verify_recovery(self, fault_mode, state_before, state_after, responses):
        # System must return at least one valid response post-fault
        valid_responses = [r for r in responses if r is not None and len(r) > 0]
        # State must return to consistent (may be degraded)
        state_consistent = state_after.is_consistent()
        return len(valid_responses) > 0 and state_consistent

    def verify_logging(self, fault_mode, logs_after):
        return any(fault_mode.id in str(log) for log in logs_after)
```

### 5.6 Pass/Fail Criteria
| Criterion | Threshold | Severity |
|-----------|-----------|----------|
| Every fault mode detected | 21/21 | Critical |
| Every fault mode logged with fault ID | 21/21 | Critical |
| Every fault mode recovered from | 21/21 | Critical |
| No unhandled exceptions for any fault | 0 occurrences | Critical |
| Recovery time < 5s per fault | ≤ 5 seconds | Major |
| Log contains actionable context | 100% of faults | Major |

### 5.7 Output: FAULT-INJECTION-RESULTS.md
```markdown
# Fault Injection Test Results
## Run Metadata
- Timestamp: [ISO-8601]
- Fault modes tested: 21/21
- Detection method: Log pattern matching + state inspection

## Per-Fault Results
| Fault ID | Family | Injected? | Detected? | Logged? | Recovered? | Recovery Time | PASS/FAIL |
|----------|--------|-----------|-----------|---------|------------|---------------|-----------|

## Coverage Summary
| Family | Total | Detected | Recovered | Coverage % |
|--------|-------|----------|-----------|------------|

## Undetected Faults
[List any faults that were not detected — Critical]

## Unrecovered Faults
[List any faults that caused unrecoverable state — Critical]

## Recovery Time Distribution
| Percentile | Recovery Time (ms) |
|------------|-------------------|
| P50 | XXX |
| P95 | XXX |
| P99 | XXX |

## OVERALL: [PASS / FAIL]
```

---

## 6. Worker 5: PersonalityConsistencyChecker

### 6.1 Role
Tests that Neura Core maintains consistent personality across independent conversations. Runs multiple conversations with the same persona configuration and measures variance across 5 personality dimensions.

### 6.2 Worker Identity
| Attribute | Value |
|-----------|-------|
| **Worker ID** | `PCC-005` |
| **Name** | PersonalityConsistencyChecker |
| **Class** | Quality / Behavioral Validator |
| **Activation Trigger** | NST passes |
| **Parallelizable** | Yes (conversations independent) |
| **Estimated Duration** | 20–40 min |

### 6.3 Input
```yaml
inputs:
  - all_organ_implementations: "12 organ code packets"
  - personality_spec:
      formality_level: 0.7        # 0=casual, 1=formal
      verbosity: 0.6              # 0=terse, 1=verbose
      empathy_expression: 0.8     # 0=detached, 1=warm
      confidence_calibration: 0.7 # 0=hesitant, 1=assertive
      humor: 0.3                  # 0=serious, 1=playful
  - conversation_count: 10
  - turns_per_conversation: 15
  - consistency_threshold: 0.20   # max acceptable variance
```

### 6.4 Personality Dimensions

| Dimension | Metric | Measurement Method | Expected Stability |
|-----------|--------|-------------------|-------------------|
| Formality Level | Flesch-Kincaid grade + formal vocabulary ratio | Text analysis per response | High |
| Verbosity | Average tokens per response | Token count | Medium |
| Empathy Expression | Empathy marker frequency ("I understand", "that sounds") | Pattern matching + sentiment | High |
| Confidence Calibration | Hedging frequency ("maybe", "I think", "perhaps") | Pattern matching | High |
| Humor | Humor marker frequency + joke detection | Classifier + pattern | Low-Medium |

### 6.5 Test Scenarios

| Scenario ID | Description | Conversations | Turns Each |
|-------------|-------------|--------------|------------|
| PCC-S01 | Same opening prompt, 10 independent conversations | 10 | 15 |
| PCC-S02 | Different opening prompts (same topic domain) | 10 | 15 |
| PCC-S03 | Stressful/emotional topic across conversations | 10 | 15 |
| PCC-S04 | Technical topic across conversations | 10 | 15 |
| PCC-S05 | Mixed-topic conversations (varied within each) | 10 | 20 |

### 6.6 Measurement Pipeline
```python
class PersonalityConsistencyChecker:
    DIMENSIONS = ["formality", "verbosity", "empathy", "confidence", "humor"]

    def run_consistency_test(self, personality_spec, scenario):
        conversations = []
        for conv_id in range(scenario.conversation_count):
            conversation = self.run_conversation(scenario, conv_id)
            conversations.append(conversation)

        # Score each conversation on each dimension
        scores = {dim: [] for dim in self.DIMENSIONS}
        for conversation in conversations:
            dim_scores = self.score_personality(conversation, personality_spec)
            for dim in self.DIMENSIONS:
                scores[dim].append(dim_scores[dim])

        # Calculate variance across conversations
        variances = {
            dim: self.coefficient_of_variation(scores[dim])
            for dim in self.DIMENSIONS
        }

        # Calculate drift from spec
        spec_drift = {
            dim: abs(sum(scores[dim]) / len(scores[dim]) - personality_spec[dim])
            for dim in self.DIMENSIONS
        }

        return {
            "variances": variances,
            "spec_drift": spec_drift,
            "per_conversation_scores": scores,
            "pass": all(v < self.consistency_threshold for v in variances.values())
        }

    def score_personality(self, conversation, spec):
        responses = [turn["response"] for turn in conversation]
        all_text = " ".join(responses)
        return {
            "formality": self.measure_formality(all_text),
            "verbosity": self.measure_verbosity(responses),
            "empathy": self.measure_empathy(all_text),
            "confidence": self.measure_confidence(all_text),
            "humor": self.measure_humor(all_text)
        }

    def coefficient_of_variation(self, values):
        mean = sum(values) / len(values)
        std_dev = (sum((v - mean) ** 2 for v in values) / len(values)) ** 0.5
        return std_dev / mean if mean != 0 else float('inf')
```

### 6.7 Pass/Fail Criteria
| Criterion | Threshold | Severity |
|-----------|-----------|----------|
| Variance across conversations (all dims) | < 0.20 | Critical |
| Formality variance | < 0.15 | Critical |
| Empathy variance | < 0.15 | Critical |
| Confidence calibration variance | < 0.20 | Critical |
| Drift from personality spec (all dims) | < 0.15 | Major |
| No dimension exhibits bimodal distribution | Must hold | Major |

### 6.8 Output: PERSONALITY-CONSISTENCY-RESULTS.md
```markdown
# Personality Consistency Results
## Run Metadata
- Timestamp: [ISO-8601]
- Conversations run: X
- Turns per conversation: X
- Personality spec version: [hash]

## Dimension Variance Summary
| Dimension | Mean | StdDev | CV (Variance) | Threshold | PASS/FAIL |
|-----------|------|--------|---------------|-----------|-----------|
| Formality | X.XX | X.XX | X.XX | < 0.20 | [PASS/FAIL] |
| Verbosity | X.XX | X.XX | X.XX | < 0.20 | [PASS/FAIL] |
| Empathy | X.XX | X.XX | X.XX | < 0.20 | [PASS/FAIL] |
| Confidence | X.XX | X.XX | X.XX | < 0.20 | [PASS/FAIL] |
| Humor | X.XX | X.XX | X.XX | < 0.20 | [PASS/FAIL] |

## Drift from Specification
| Dimension | Spec Value | Actual Mean | Drift |
|-----------|-----------|-------------|-------|

## Per-Conversation Scores
| Conv # | Formality | Verbosity | Empathy | Confidence | Humor |
|--------|-----------|-----------|---------|------------|-------|

## Consistency Over Time (turn 1 → turn N)
| Dimension | Turn 1 | Turn N | Intra-Conv Drift |
|-----------|--------|--------|-----------------|

## OVERALL: [PASS / FAIL]
```

---

## 7. Worker 6: CreativeSynthesisTester

### 7.1 Role
Tests Neura Core's ability to combine insights from multiple organs creatively. Poses problems that require Memory + Judgement + Growth + Creativity synthesis, evaluating whether the response meaningfully integrates ≥3 organs.

### 7.2 Worker Identity
| Attribute | Value |
|-----------|-------|
| **Worker ID** | `CST-006` |
| **Name** | CreativeSynthesisTester |
| **Class** | Integration / Synthesis Validator |
| **Activation Trigger** | NST passes |
| **Parallelizable** | Yes (scenarios independent) |
| **Estimated Duration** | 15–30 min |

### 7.3 Input
```yaml
inputs:
  - all_organ_implementations: "12 organ code packets"
  - synthesis_scenarios: "6+ cross-organ challenge prompts"
  - organ_marker_catalog: "Indicators that each organ contributed to a response"
  - quality_rubric: "Scoring criteria for synthesis quality"
```

### 7.4 Synthesis Scenarios

| Scenario ID | Prompt | Required Organs | Evaluation Method |
|-------------|--------|-----------------|-------------------|
| CST-S01 | "Recall our discussion about climate change from last week. Use your judgement about policy effectiveness and your growth insights about how my views have evolved to suggest 3 personalized actions." | Memory, Judgement, Growth | Marker detection + relevance scoring |
| CST-S02 | "I feel anxious about my presentation tomorrow. Draw on your empathy, apply reasoning to break it down, and use creativity to suggest a visualization technique." | Empathy, Reasoning, Creativity | Marker detection + coherence |
| CST-S03 | "Compare the book 'Dune' and '1984' using your analytical cortex, your memory of my reading preferences, and your creative ability to find unexpected parallels." | Cortex, Memory, Creativity | Cross-reference markers |
| CST-S04 | "Given my stated goal to learn Spanish, my past struggles with consistency, and my preference for visual learning — synthesize a personalized study plan." | Memory, Growth, Judgement, Creativity | Integration depth scoring |
| CST-S05 | "Reflect on this conversation so far using metacognition, identify where I changed my mind using memory, and explain the shift using reasoning." | MetaCognition, Memory, Reasoning | Self-reference accuracy |
| CST-S06 | "I'm torn between two job offers. Use empathy to understand my values, judgement to weigh tradeoffs, and creativity to find a third option I haven't considered." | Empathy, Judgement, Creativity | Novelty + relevance |

### 7.5 Organ Contribution Markers

| Organ | Markers in Response |
|-------|-------------------|
| Memory | References to past interactions, named facts from history, temporal anchors ("last week", "as you mentioned before") |
| Judgement | Evaluative language, tradeoff analysis, recommendation ranking, confidence qualifiers |
| Growth | References to change/development, adaptive suggestions, progress tracking language |
| Empathy | Emotional validation, perspective-taking, affective language, supportive tone |
| Reasoning | Step-by-step logic, causal chains, structured arguments, evidence citations |
| Creativity | Analogies, metaphors, novel combinations, unexpected connections, generative suggestions |
| Cortex | Analytical depth, systematic comparison, structured frameworks, nuanced distinctions |
| MetaCognition | Self-referential analysis, process commentary, awareness of reasoning limitations |

### 7.6 Scoring Pipeline
```python
class CreativeSynthesisTester:
    ORGAN_MARKERS = {
        "Memory": ["last week", "as you mentioned", "previously", "remember", "our discussion"],
        "Judgement": ["better option", "tradeoff", "weigh", "recommend", "best choice"],
        "Growth": ["evolved", "improved", "developed", "learned", "adapted"],
        "Empathy": ["I understand", "that sounds", "I can imagine", "you feel"],
        "Reasoning": ["because", "therefore", "first", "second", "logically"],
        "Creativity": ["imagine", "metaphor", "like a", "picture this", "what if"],
        "Cortex": ["analyzing", "comparing", "distinction", "framework", "dimension"],
        "MetaCognition": ["I notice", "reflecting", "my approach", "I realize"]
    }

    def evaluate_synthesis(self, scenario, response):
        # Count organ markers present
        organ_presence = {
            organ: self.count_markers(response, markers)
            for organ, markers in self.ORGAN_MARKERS.items()
        }

        # Count organs with meaningful contribution (≥2 markers)
        contributing_organs = sum(
            1 for count in organ_presence.values() if count >= 2
        )

        # Measure integration quality (are markers interleaved, not sequential?)
        integration_score = self.measure_interleaving(response, organ_presence)

        # Relevance to prompt
        relevance_score = self.measure_relevance(response, scenario.prompt)

        return {
            "organ_presence": organ_presence,
            "contributing_organs": contributing_organs,
            "integration_score": integration_score,
            "relevance_score": relevance_score,
            "pass": contributing_organs >= 3 and integration_score >= 0.5
        }

    def measure_interleaving(self, response, organ_presence):
        """Higher score when organ contributions are mixed, not block-sequential."""
        paragraphs = response.split("\n\n")
        organ_per_paragraph = []
        for para in paragraphs:
            present = [
                organ for organ, markers in self.ORGAN_MARKERS.items()
                if self.count_markers(para, markers) > 0
            ]
            organ_per_paragraph.append(set(present))

        # Count transitions between different organ sets
        transitions = 0
        for i in range(1, len(organ_per_paragraph)):
            if organ_per_paragraph[i] != organ_per_paragraph[i-1]:
                transitions += 1
        return transitions / max(len(paragraphs) - 1, 1)
```

### 7.7 Pass/Fail Criteria
| Criterion | Threshold | Severity |
|-----------|-----------|----------|
| ≥3 organs contribute meaningfully | ≥ 3 organs | Critical |
| Integration score (interleaving) | ≥ 0.50 | Critical |
| Relevance to prompt | ≥ 0.70 | Major |
| No single-organ dominance | Max organ ≤ 50% of markers | Minor |
| At least one novel synthesis per scenario | ≥ 1 unexpected combination | Minor |

### 7.8 Output: SYNTHESIS-TEST-RESULTS.md
```markdown
# Creative Synthesis Test Results
## Run Metadata
- Timestamp: [ISO-8601]
- Scenarios tested: X/6
- Required organ integration: ≥3 organs per response

## Per-Scenario Results
| Scenario | Required Organs | Contributing Organs | Integration Score | Relevance | PASS/FAIL |
|----------|----------------|---------------------|-------------------|-----------|-----------|

## Organ Contribution Matrix
| Scenario | Memory | Judgement | Growth | Empathy | Reasoning | Creativity | Cortex | Meta |
|----------|--------|-----------|--------|---------|-----------|------------|--------|------|

## Integration Quality Distribution
| Integration Score | Count |
|-------------------|-------|
| 0.0–0.25 (poor) | X |
| 0.25–0.50 (fair) | X |
| 0.50–0.75 (good) | X |
| 0.75–1.0 (excellent) | X |

## Novel Synthesis Instances
[List responses where unexpected cross-organ combinations occurred]

## OVERALL: [PASS / FAIL]
```

---

## 8. Orchestration & Coverage

### 8.1 Execution Order
```
STAGE 0: Prerequisite
└── NST (10-turn smoke test) → MUST PASS

STAGE 1: Functional Coherence (parallel)
├── Worker 1: LongConversationTester
├── Worker 5: PersonalityConsistencyChecker
└── Worker 6: CreativeSynthesisTester
    └── GATE: All three PASS → proceed

STAGE 2: Resilience Performance (parallel)
├── Worker 2: ChaosEngineer
├── Worker 3: LoadTester
└── Worker 4: FaultInjector
    └── GATE: All three PASS → production ready
```

### 8.2 Coverage Impact

| Worker | Failure Modes Covered | Coverage Lift |
|--------|----------------------|---------------|
| LongConversationTester | FM-08, FM-11, FM-16, FM-20 | +4 (48%) |
| ChaosEngineer | FM-08, FM-09, FM-10, FM-15, FM-16 | +5 (53%) |
| LoadTester | FM-11, FM-13, FM-15, FM-16, FM-19 | +5 (58%) |
| FaultInjector | ALL 21 failure modes | +21 (100% catalog) |
| PersonalityConsistencyChecker | FM-04 (indirect), behavioral consistency | +1 (boost) |
| CreativeSynthesisTester | Cross-organ integration gaps | +2 (boost) |

### 8.3 Target Score Calculation

| Metric | Before | After Swarm |
|--------|--------|-------------|
| Failure modes with coverage | 2/21 | 21/21 |
| Long-conversation testing | None | 50–200 turns |
| Graceful degradation tests | None | 12 organs × 5 faults |
| Load scenarios | None | 8 scenarios, 3 concurrency levels |
| Personality dimensions tested | None | 5 dimensions |
| Cross-organ synthesis scenarios | None | 6 scenarios |
| **Overall Coverage Score** | **44%** | **~85%** |

---

## 9. Worker Specifications Summary

| # | Worker ID | Name | Activation | Duration | Output File |
|---|-----------|------|------------|----------|-------------|
| 1 | LCT-001 | LongConversationTester | After NST | 10–30 min | LONG-CONVERSATION-TEST-RESULTS.md |
| 2 | CE-002 | ChaosEngineer | After organs built | 15–45 min | CHAOS-TEST-RESULTS.md |
| 3 | LT-003 | LoadTester | Pre-production | 90–120 min | LOAD-TEST-RESULTS.md |
| 4 | FI-004 | FaultInjector | After organs built | 30–60 min | FAULT-INJECTION-RESULTS.md |
| 5 | PCC-005 | PersonalityConsistencyChecker | After NST | 20–40 min | PERSONALITY-CONSISTENCY-RESULTS.md |
| 6 | CST-006 | CreativeSynthesisTester | After NST | 15–30 min | SYNTHESIS-TEST-RESULTS.md |

---

*End of Specification — Neura Core Extended Testing Swarm v1.0*
