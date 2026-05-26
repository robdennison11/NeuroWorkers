# Extended swarm → v2 worker map

v2 installs **42 handoff workers**. The archived **extended swarms** (53-worker era) map onto them — activate the v2 worker, read the matching reference spec.

| Swarm | v4 name | v2 worker | Reference |
|-------|---------|-----------|-----------|
| Semantic | Ontologist | **ONTOS** | `docs/reference/extended-semantic-swarm.md` |
| Semantic | SemanticValidator | **SEMA** | same |
| Semantic | ContractRefiner | **LEXIS** | same |
| Semantic | CrossOrganTester | **INTEGRA** | same |
| Semantic | SemanticIntegrationAuditor | **PRAGMA** | same |
| Testing | LongConversationTester | **TESTIS** | `docs/reference/extended-testing-swarm.md` |
| Testing | ChaosEngineer | **FUZZ** | same |
| Testing | FaultInjection | **FAIL** | same |
| Testing | PersonalityDrift | **STABLE** | same |
| Testing | BehavioralRegression | **CONSIST** | same |
| Testing | CoverageAuditor | **COVER** | same |
| Production | Deploy / Config / Scale / Monitor / Backup | **DEPLOY**, **CONFIG**, **SCALE**, **MONITOR**, **BACKUP** | `docs/reference/extended-production-swarm.md` |
| Fidelity | RationaleKeeper / SpecEnforcer / EdgeCase / IntentChecker | **URANIA**, **ALETHEIA**, **MOMUS**, **CLOTHO** | `docs/reference/extended-fidelity-swarm.md` |
| UX | UXEvaluator / PersonaSimulator / … | **PIXEL**, **AUDIO**, **MATCH**, **FLOW**, **ACCESS** | `docs/reference/extended-ux-swarm.md` |

## When to pull a swarm

| Situation | Workers |
|-----------|---------|
| Cross-organ meaning drift | SEMA + ONTOS + INTEGRA |
| Long-run / chaos / personality | TESTIS + FUZZ + STABLE |
| Ship / deploy / observability | DEPLOY + MONITOR + CONFIG |
| Design ≠ implementation | URANIA + ALETHEIA + CLOTHO |
| Child-safe tone / UX bar | PIXEL + ACCESS + MATCH |

Full catalog: `docs/reference/extended-workers-spec.md`.
