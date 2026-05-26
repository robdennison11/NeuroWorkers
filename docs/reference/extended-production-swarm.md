# EXTENDED PRODUCTION SWARM — Neura Core
## Closing the Production Readiness Gap: 22% → 75%

---

## 1. OVERVIEW

Six AI workers build operational infrastructure for Neura Core (12-organ AGI system). They write infrastructure-as-code, configs, and runbooks — they CREATE the CI/CD they don't require.

**Target:** 22% → 75%. **Activation:** W1-4 after organs built; W5 after LoadTester; W6 after W1-5.

---

## 2. WORKER CATALOG

| # | Worker | Role | Activates After | Files |
|---|--------|------|----------------|-------|
| 1 | DeploymentEngineer | Containers, health checks, lifecycle scripts | All organs accepted | 6 |
| 2 | ObservabilityEngineer | Metrics, logs, dashboards, traces | DeploymentEngineer | 4 |
| 3 | ResilienceEngineer | Circuit breakers, retries, fallbacks | All organs accepted | 4 |
| 4 | SecurityOps | Auth, audit, secrets management | All organs accepted | 4 |
| 5 | PerformanceEngineer | Benchmarks, profiles, optimizations | LoadTester results | 3 |
| 6 | OperationalRunbookWriter | Runbooks, on-call guides, troubleshooting | Workers 1-5 done | 4 + ops/ |

**Total: 25 operational artifacts from 6 workers.**

---

## 3. WORKER 1: DeploymentEngineer

### 3.1 Role
Builds deployment artifacts and container configuration for how Neura Core starts, stops, and reports health.

### 3.2 Input / Output

| Artifact | Purpose |
|----------|---------|
| `Dockerfile` | Multi-stage container build |
| `docker-compose.yml` | Multi-service orchestration |
| `health_check.py` | HTTP health endpoint per organ |
| `start.sh` / `stop.sh` | Graceful startup / shutdown |
| `DEPLOYMENT-GUIDE.md` | Deployment instructions |

### 3.4 Dockerfile
```dockerfile
FROM python:3.11-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt
FROM python:3.11-slim AS runtime
WORKDIR /app
COPY --from=builder /root/.local /root/.local
COPY . .
ENV PATH=/root/.local/bin:$PATH
EXPOSE 8000 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD python health_check.py || exit 1
CMD ["./start.sh"]
```

### 3.5 docker-compose.yml
```yaml
version: "3.8"
services:
  neura-core:
    build: .; ports: ["8000:8000"]; environment: [LOG_LEVEL=info, ENV=production]
    volumes: [neura-data:/data]; restart: unless-stopped
    depends_on: [redis, prometheus]
  redis: {image: redis:7-alpine, volumes: [redis-data:/data]}
  prometheus: {image: prom/prometheus, volumes: [./prometheus.yml:/etc/prometheus/prometheus.yml]}
volumes: {neura-data:, redis-data:}
```

### 3.6 health_check.py
Exposes `/health` returning JSON per organ. `200` if critical organs respond; `503` with failing names. Timeout: 2s.

### 3.7 Activation & Success
**start.sh:** Validate env → pre-flight → redis/prometheus → organs → block for health=200 (60s max).
**stop.sh:** DRAINING → wait in-flight (30s) → flush → save Memory → stop organs (reverse) → stop services.
**Activates:** All 12 organs accepted. **Success:** `docker build` passes, `compose up` within 60s, health 200 within 60s, graceful stop.

---

## 4. WORKER 2: ObservabilityEngineer

### 4.1 Role
Builds monitoring, logging, and tracing with structured, queryable telemetry per organ.

### 4.2 Input / Output

| Artifact | Purpose |
|----------|---------|
| `logging_config.yaml` | Structured logging config |
| `metrics_definitions.py` | Prometheus metric definitions |
| `dashboard.json` | Importable Grafana dashboard |
| `OBSERVABILITY-GUIDE.md` | Setup and query guide |

### 4.4 logging_config.yaml
```yaml
version: 1
formatters:
  structured: {class: pythonjsonlogger.jsonlogger.JsonFormatter,
    format: "%(timestamp)s %(level)s %(organ)s %(event)s %(message)s %(trace_id)s"}
handlers:
  console: {class: logging.StreamHandler, formatter: structured, level: INFO}
  file: {class: logging.handlers.RotatingFileHandler, formatter: structured,
    filename: /data/logs/neura-core.log, maxBytes: 10485760, backupCount: 10}
loggers:
  brain_cortex: {level: INFO, handlers: [console,file], propagate: false}
  memory_organ: {level: INFO, handlers: [console,file], propagate: false}
  motor_organ: {level: INFO, handlers: [console,file], propagate: false}
  sensory_organ: {level: INFO, handlers: [console,file], propagate: false}
  reasoning_core: {level: INFO, handlers: [console,file], propagate: false}
  emotion_organ: {level: INFO, handlers: [console,file], propagate: false}
  attention_organ: {level: INFO, handlers: [console,file], propagate: false}
  language_organ: {level: INFO, handlers: [console,file], propagate: false}
  spatial_organ: {level: INFO, handlers: [console,file], propagate: false}
  temporal_organ: {level: INFO, handlers: [console,file], propagate: false}
  metacognition: {level: INFO, handlers: [console,file], propagate: false}
  ethics_organ: {level: INFO, handlers: [console,file], propagate: false}
```

### 4.5 metrics_definitions.py
```python
from prometheus_client import Histogram, Counter, Gauge, Info

ORGAN_LATENCY = Histogram(
    "neura_organ_latency_seconds", "Latency per organ", ["organ_name"],
    buckets=[.001,.005,.01,.05,.1,.5,1.0,5.0])
ORGAN_ERRORS = Counter(
    "neura_organ_errors_total", "Errors per organ", ["organ_name","error_type"])
ACTIVE_ORGANS = Gauge("neura_active_organs", "Active organs")
LLM_CALLS = Counter("neura_llm_calls_total", "LLM calls", ["provider","status"])
LLM_LATENCY = Histogram(
    "neura_llm_latency_seconds", "LLM latency", ["provider"],
    buckets=[.1,.5,1.0,2.0,5.0,10.0,30.0])
ORGAN_ACTIVATIONS = Counter(
    "neura_organ_activations_total", "Activations", ["organ_name","trigger"])
SYSTEM_INFO = Info("neura_core", "Build info")
```

### 4.6 dashboard.json (Grafana)
- **Row 1: Overview** — Active organs, RPS, error rate %, memory graph
- **Row 2: Per-Organ Latency** — Heatmap all 12 organs, P50/P95/P99
- **Row 3: LLM Performance** — Calls/min by provider, latency, error rate
- **Row 4: Error Analysis** — Errors by organ+type, circuit breaker states

### 4.6 Activation & Success
**Activates:** After DeploymentEngineer. **Success:** JSON logs parseable, Prometheus clean, Grafana imports, histograms in 5 min.

---

## 5. WORKER 3: ResilienceEngineer

### 5.1 Role
Adds circuit breakers, retries, fallbacks wrapping all external calls (LLM, DB, filesystem).

### 5.2 Input / Output

| Artifact | Purpose |
|----------|---------|
| `resilience_wrappers.py` | Retry/CB/fallback decorators |
| `circuit_breaker.py` | State machine |
| `retry_config.yaml` | Per-organ config |
| `RESILIENCE-GUIDE.md` | Pattern docs |

### 5.3 circuit_breaker.py
```python
from enum import Enum
class State(Enum): CLOSED="closed"; OPEN="open"; HALF_OPEN="half_open"

class CircuitBreaker:
    """CLOSED->OPEN->HALF_OPEN->CLOSED. CLOSED=pass, OPEN=fail-fast, HALF_OPEN=limited test."""
    def __init__(self, name, failure_threshold=5, recovery_timeout=30.0, half_open_max=3):
        self.name=name; self.failure_threshold=failure_threshold
        self.recovery_timeout=recovery_timeout; self.half_open_max=half_open_max
        self.state=State.CLOSED; self.failure_count=0
        self.last_failure_time=None; self.half_open_calls=0

    async def call(self, func, *args, **kwargs):
        if self.state==State.OPEN:
            if self._should_attempt_reset():
                self.state=State.HALF_OPEN; self.half_open_calls=0
            else: raise CircuitBreakerOpenError(f"{self.name} OPEN")
        if self.state==State.HALF_OPEN:
            if self.half_open_calls>=self.half_open_max:
                raise CircuitBreakerOpenError("Half-open limit")
            self.half_open_calls+=1
        try: result=await func(*args,**kwargs); self._on_success(); return result
        except Exception: self._on_failure(); raise
```

### 5.4 resilience_wrappers.py
```python
import asyncio, random, logging
from functools import wraps
from circuit_breaker import CircuitBreaker, CircuitBreakerOpenError

logger = logging.getLogger(__name__)
CIRCUIT_BREAKERS: dict[str, CircuitBreaker] = {}

def with_resilience(organ_name, max_retries=3, base_delay=1.0, max_delay=60.0,
                    fallback_value=None, timeout=30.0):
    def decorator(func):
        cb_key=f"{organ_name}_{func.__name__}"
        if cb_key not in CIRCUIT_BREAKERS:
            CIRCUIT_BREAKERS[cb_key]=CircuitBreaker(name=cb_key)
        breaker=CIRCUIT_BREAKERS[cb_key]
        @wraps(func)
        async def wrapper(*args,**kwargs):
            for attempt in range(max_retries+1):
                try:
                    return await asyncio.wait_for(
                        breaker.call(func,*args,**kwargs), timeout=timeout)
                except asyncio.TimeoutError:
                    logger.warning(f"[{organ_name}] timeout {attempt+1}")
                except Exception:
                    if attempt==max_retries:
                        if fallback_value is not None:
                            logger.error(f"[{organ_name}] fallback")
                            return fallback_value
                        raise
                    delay=min(base_delay*(2**attempt),max_delay)
                    await asyncio.sleep(delay+random.uniform(0,delay*0.1))
        return wrapper
    return decorator
```

### 5.5 retry_config.yaml
```yaml
resilience:
  global: {timeout_multiplier: 1.5, jitter_factor: 0.1}
  organs:
    brain_cortex:
      llm_call: {max_retries: 3, base_delay: 1.0, max_delay: 30.0, timeout: 45.0, fallback: llm_fallback}
      memory_recall: {max_retries: 2, base_delay: 0.5, max_delay: 10.0, timeout: 5.0}
    motor_organ:
      tool_execution: {max_retries: 2, base_delay: 2.0, max_delay: 20.0, timeout: 60.0, fallback: tool_disabled}
    sensory_organ:
      input_validation: {max_retries: 0, timeout: 2.0}
    memory_organ:
      vector_search: {max_retries: 3, base_delay: 0.5, max_delay: 15.0, timeout: 10.0}
      persistence: {max_retries: 5, base_delay: 1.0, max_delay: 60.0, timeout: 10.0, fallback: memory_in_memory_only}
  circuit_breakers:
    brain_cortex_llm: {failure_threshold: 5, recovery_timeout: 30.0}
    motor_organ_tool: {failure_threshold: 3, recovery_timeout: 60.0}
```

### 5.6 Activation & Success
**Activates:** After all organs built. **Success:** All LLM calls wrapped, CB opens at threshold, fallback <100ms, no unhandled exceptions.

---

## 6. WORKER 4: SecurityOps

### 6.1 Role
Implements auth, authorization, audit logging, secrets management. Every organ action is authenticated, authorized, auditable.

### 6.2 Input / Output

| Artifact | Purpose |
|----------|---------|
| `auth_middleware.py` | AuthN/AuthZ layer |
| `audit_logger.py` | Immutable audit trail |
| `secrets_manager.py` | Encrypted vault |
| `SECURITY-OPS-GUIDE.md` | Security docs |

### 6.3 auth_middleware.py
```python
from enum import Enum
import hashlib, secrets, time
from dataclasses import dataclass

class Permission(Enum):
    READ="read"; WRITE="write"; EXECUTE="execute"; ADMIN="admin"
R,W,E,A = Permission.READ,Permission.WRITE,Permission.EXECUTE,Permission.ADMIN

@dataclass
class Session:
    token: str; created_at: float; last_used: float; permissions: list

class AuthMiddleware:
    PERMISSION_MATRIX = {
        "brain_cortex":[R,W,E], "memory_organ":[R,W], "motor_organ":[R,E],
        "sensory_organ":[R,W], "reasoning_core":[R,E], "emotion_organ":[R],
        "attention_organ":[R,W], "language_organ":[R,W,E], "spatial_organ":[R],
        "temporal_organ":[R,W], "metacognition":[R,A], "ethics_organ":[R,A]}

    def __init__(self, secrets_manager):
        self.secrets=secrets_manager; self.active_sessions: dict[str,Session]={}

    def authenticate(self, api_key: str) -> str:
        expected=self.secrets.get("api_key_hash")
        provided=hashlib.sha256(api_key.encode()).hexdigest()
        if not secrets.compare_digest(expected, provided):
            raise AuthenticationError("Invalid API key")
        token=secrets.token_urlsafe(32)
        self.active_sessions[token]=Session(
            token=token, created_at=time.time(), last_used=time.time(),
            permissions=list(Permission))
        return token

    def authorize(self, token: str, organ: str, perm: Permission) -> bool:
        if token not in self.active_sessions:
            raise AuthorizationError("Invalid session")
        sess=self.active_sessions[token]
        if time.time()-sess.created_at>86400:
            del self.active_sessions[token]; raise AuthorizationError("Expired")
        sess.last_used=time.time()
        if perm not in self.PERMISSION_MATRIX.get(organ,[]):
            raise AuthorizationError(f"{perm.value} denied for {organ}")
        return True
```

### 6.4 audit_logger.py
```python
import json, time, hashlib
from dataclasses import dataclass, asdict
from enum import Enum

class AuditEventType(Enum):
    ORGAN_ACTIVATED="organ_activated"; ORGAN_ERROR="organ_error"
    LLM_CALLED="llm_called"; LLM_RESPONSE="llm_response"
    MEMORY_ACCESSED="memory_accessed"; MEMORY_MODIFIED="memory_modified"
    TOOL_EXECUTED="tool_executed"; AUTH_SUCCESS="auth_success"; AUTH_FAILURE="auth_failure"

@dataclass
class AuditEvent:
    timestamp: float; event_type: str; organ: str; action: str
    user_id: str; session_id: str; input_hash: str; output_hash: str
    metadata: dict; result: str

class AuditLogger:
    def __init__(self, log_path="/data/audit/audit.log"):
        self.log_path=log_path; self.buffer=[]; self.buffer_size=100

    async def log(self, event: AuditEvent):
        d=asdict(event); d["timestamp"]=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())
        self.buffer.append(json.dumps(d))
        if len(self.buffer)>=self.buffer_size: await self._flush()

    async def _flush(self):
        with open(self.log_path,"a") as f:
            for e in self.buffer: f.write(e+"\n")
        self.buffer.clear()

    def hash_content(self, content: str) -> str:
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    async def query(self, start=None, end=None, organ=None, event_type=None, limit=1000):
        events=[]
        with open(self.log_path,"r") as f:
            for line in f:
                d=json.loads(line.strip())
                if start and d["timestamp"]<start: continue
                if end and d["timestamp"]>end: continue
                if organ and d["organ"]!=organ: continue
                if event_type and d["event_type"]!=event_type: continue
                events.append(AuditEvent(**d))
                if len(events)>=limit: break
        return events
```

### 6.5 secrets_manager.py
```python
import os, json
from pathlib import Path
from cryptography.fernet import Fernet

class SecretsManager:
    def __init__(self, secrets_path="/data/secrets/vault.enc"):
        self.secrets_path=Path(secrets_path)
        self.secrets_path.parent.mkdir(parents=True, exist_ok=True)
        self._key=self._load_or_create_key(); self._cipher=Fernet(self._key)
        self._cache=self._load_vault()

    def _load_or_create_key(self) -> bytes:
        kp=self.secrets_path.parent/".master_key"
        if kp.exists(): return kp.read_bytes()
        key=Fernet.generate_key(); kp.write_bytes(key); os.chmod(kp,0o400); return key

    def _load_vault(self) -> dict:
        if not self.secrets_path.exists(): return {}
        return json.loads(self._cipher.decrypt(self.secrets_path.read_bytes()))

    def _save_vault(self):
        self.secrets_path.write_bytes(self._cipher.encrypt(json.dumps(self._cache).encode()))
        os.chmod(self.secrets_path,0o600)

    def get(self, key: str) -> str:
        if key in self._cache: return self._cache[key]
        ev=os.environ.get(f"NEURA_{key.upper()}")
        if ev: return ev
        raise KeyError(f"Secret {key} not found")

    def set(self, key: str, value: str):
        self._cache[key]=value; self._save_vault()
```

### 6.6 Activation & Success
**Activates:** After organs + Constitution. **Success:** All endpoints require auth, all actions logged (hashed), secrets encrypted at rest, sessions 24h expiry, failed auth rate-limited 5/min/IP.

---

## 7. WORKER 5: PerformanceEngineer

### 7.1 Role
Benchmarks, profiles, optimizes — identifies bottlenecks with prioritized recommendations.

### 7.2 Input / Output

| Artifact | Purpose |
|----------|---------|
| `performance_benchmarks.md` | Baseline benchmarks |
| `profiling_report.md` | Hot-path analysis |
| `optimization_recommendations.md` | Prioritized actions |

### 7.3 Templates
**performance_benchmarks.md:** E2E latency (P50/P95/P99 vs targets), per-organ latency table (12 rows), throughput (req/s, RSS, LLM calls/min) with PASS/FAIL.
**profiling_report.md:** Top 10 hot paths (cumulative time), per-organ issue/impact/root-cause/fix, LLM provider performance table.
**optimization_recommendations.md:** CRITICAL (pre-prod) / HIGH (week 1) / MEDIUM / LOW / Quick Wins (<1h), each with impact and effort.

### 7.4 Activation & Success
**Activates:** After LoadTester. **Success:** P50/P95/P99 baselines per organ, top 10 hot paths, 3+ recommendations with effort estimates.

---

## 8. WORKER 6: OperationalRunbookWriter

### 8.1 Role
Creates incident runbooks, on-call guides, and troubleshooting procedures.

### 8.2 Input / Output

| Artifact | Purpose |
|----------|---------|
| `RUNBOOK.md` | P0-P2 incident response |
| `ONCALL-GUIDE.md` | Rotation, SLAs, escalation |
| `TROUBLESHOOTING.md` | Diagnostic trees, log queries |
| `ops/` | 10 executable scripts |

### 8.4 RUNBOOK.md — Key Scenarios

**"System is Slow" (P2):** Check Grafana organ latency → `python ops/check_latency.py --organ all` → check LLM status → if LLM: CB + switch provider; if memory: check vector DB → verify P95<2s for 5min.

**"Organ X Failing" (P1):** `docker logs neura-core | grep [organ]` → check error counter (Grafana) → verify CB state → check CPU/mem/FDs.

| Organ | Common Cause | Fix |
|-------|-------------|-----|
| brain_cortex | LLM timeout | Switch provider, increase timeout |
| memory_organ | Vector DB disconnect | Restart vector store |
| motor_organ | Tool API down | Disable tool, notify team |
| sensory_organ | Input validation error | Check input format |

Escalation: >15min → senior; data loss → immediate.

**"LLM API Down" (P1):** Verify provider status → switch fallback via secrets → `python ops/test_llm.py --provider fallback` → if both down: degraded mode (cached responses).

**"Memory Corrupted" (P0):** Stop requests → backup state → `python ops/repair_memory.py` → if fail: restore last good backup → verify before resuming.

### 8.5 ONCALL-GUIDE.md
```markdown
## Response SLAs
| Severity | Response | Escalation | Escalate To   |
|----------|----------|------------|---------------|
| P0       | 5 min    | 15 min     | Senior + Lead |
| P1       | 15 min   | 30 min     | Senior        |
| P2       | 1 hour   | 2 hours    | Lead          |
## Daily Checklist
- [ ] Grafana all green, no alerts >1h unacknowledged
- [ ] Log volume normal (ops/log_volume.sh)
- [ ] Backup verified, LLM quota <80%
## Weekly Checklist
- [ ] Review P1/P2 incidents, audit log anomalies
- [ ] Performance trends, secret rotation if scheduled
```

### 8.6 TROUBLESHOOTING.md
```markdown
## Log Queries
# brain_cortex errors (last hour)
docker logs neura-core --since 1h | jq 'select(.organ=="brain_cortex" and .level=="ERROR")'
# Slow requests >5s
docker logs neura-core --since 1h | jq 'select(.latency_ms > 5000)'
# Audit by user
python ops/query_audit.py --user [id] --since 2024-01-01
## Common Errors
CircuitBreakerOpenError -> Check external service, tune threshold
AuthenticationError     -> Regenerate key via secrets manager
MemoryTimeoutError      -> Check vector DB, optimize query
```

### 8.7 ops/ Directory

| Script | Purpose |
|--------|---------|
| `check_latency.py` | Per-organ latency check |
| `check_memory.py` | Memory integrity checker |
| `test_llm.py` | LLM connectivity test |
| `repair_memory.py` | Memory repair utility |
| `log_volume.sh` | Daily log volume check |
| `profile_organ.py` | Single-organ profiler |
| `query_audit.py` | Audit log query tool |
| `backup.sh` | Full system backup |
| `restore.sh` | Restore from backup |
| `rotate_secrets.sh` | Secret rotation automation |

### 8.8 Activation & Success
**Activates:** After Workers 1-5. **Success:** Runbook covers all P0/P1 (diagnosis <5min), on-call guide has escalation SLAs, troubleshooting has log queries, ops/ has 10 executable scripts.

---

## 9. ACTIVATION SEQUENCE

```
All 12 organs accepted
       |
       +----------+----------+
       v          v          v
  Deployment    Resilience   SecurityOps
  Engineer      Engineer     |
       |                     |
       v                     |
  Observability <------------+
  Engineer
       |
       v
  LoadTester
       |
       v
  Performance Engineer
       |
       v
  OperationalRunbookWriter
       |
       v
  PRODUCTION READY (~81.5%)
```

---

## 10. READINESS SCORE

| Category | Weight | Before | After | Delta |
|----------|--------|--------|-------|-------|
| Deployment | 20% | 0% | 90% | +18.0 |
| Monitoring | 20% | 0% | 85% | +17.0 |
| Resilience | 15% | 0% | 80% | +12.0 |
| Security | 20% | 0% | 75% | +15.0 |
| Performance | 15% | 0% | 70% | +10.5 |
| Documentation | 10% | 0% | 90% | +9.0 |
| **Total** | **100%** | **~22%** | **~81.5%** | **+59.5** |

---

## 11. FILE MANIFEST

```
neura-core/
├── Dockerfile                       [W1]
├── docker-compose.yml               [W1]
├── health_check.py                  [W1]
├── start.sh / stop.sh               [W1]
├── DEPLOYMENT-GUIDE.md              [W1]
├── logging_config.yaml              [W2]
├── metrics_definitions.py           [W2]
├── dashboard.json                   [W2]
├── OBSERVABILITY-GUIDE.md           [W2]
├── resilience_wrappers.py           [W3]
├── circuit_breaker.py               [W3]
├── retry_config.yaml                [W3]
├── RESILIENCE-GUIDE.md              [W3]
├── auth_middleware.py               [W4]
├── audit_logger.py                  [W4]
├── secrets_manager.py               [W4]
├── SECURITY-OPS-GUIDE.md            [W4]
├── performance_benchmarks.md        [W5]
├── profiling_report.md              [W5]
├── optimization_recommendations.md  [W5]
├── RUNBOOK.md                       [W6]
├── ONCALL-GUIDE.md                  [W6]
├── TROUBLESHOOTING.md               [W6]
└── ops/                             [W6]
    ├── check_latency.py, check_memory.py, test_llm.py
    ├── repair_memory.py, log_volume.sh, profile_organ.py
    ├── query_audit.py, backup.sh, restore.sh, rotate_secrets.sh
```

**25 artifacts | 6 workers | 22% → 81.5%**

---

*End of Specification. Version 1.0*
