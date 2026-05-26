# NeuraWorkers — full system guide

**Design → build → verify → ship** with 42 build workers, **15 design workers** (incl. BRAINSTORMER + EVOLVER), and extended swarms mapped in `docs/SWARM-MAP.md`.

## Two lanes

```mermaid
flowchart LR
  subgraph designLane [Design lane]
    B[BRAINSTORMER] --> E[EVOLVER x15]
    E --> C[CONFIGURATOR]
    C --> D[DESIGNER]
    D --> DT[DETAIL]
    DT --> DS[DSECURITY]
    DS --> CA[CRITIC_A]
    CA --> F[FORMATTER]
    F --> V[VALIDATOR]
    V --> H[HANDOFF]
  end
  subgraph buildLane [Build lane]
    A[ATHENA] --> R1[Ring_1]
    R1 --> R2[Ring_2_APATE_NEMESIS]
    R1 --> R3[Ring_3_URANIA]
  end
  H --> A
```

Schematic detail (Layer B): `NeuraWorkers/docs/design/MECHANISTIC-SCHEMATICS.md`

| Lane | Entry command | Progress file |
|------|---------------|---------------|
| **Design** | `Be CONFIGURATOR, check your inbox` | `docs/design/DESIGN-PROGRESS.md` |
| **Build** | `Be ATHENA, check your inbox` | `docs/build/BUILD-PROGRESS.md` |
| **Body program** (active) | same | `docs/build/BODY-FULL-BUILD-PROGRAM.md`, `BUILD-QUEUE.md` |

Design handoffs: `docs/handoffs/design/<WORKER>/`  
Build handoffs: `docs/handoffs/<WORKER>/`

## Design gates (DG0–DG5)

| Gate | Worker | Output |
|------|--------|--------|
| DG0 | CONFIGURATOR | `requirement-analysis.md`, templates |
| DG1 | CONFIGURATOR → DESIGNER | Requirements clarified |
| DG2 | DESIGNER | `blueprints/Blueprint.md` |
| DG3 | DETAIL + DESIGNER | Function specs + oracle cases |
| DG4 | CRITIC-A/B/C + DSECURITY | Critique + threat model |
| DG5 | HANDOFF | `output/DESIGN-OUTPUT.md` → build |

Activation text: `docs/reference/designer-activation-prompts.md`  
Inbox detail: `docs/reference/designer-inbox-templates.md`

## Build rings

| Ring | Workers | Use for |
|------|---------|---------|
| 1 | ATHENA, THEMIS, MNEMOSYNE, HERMES, ARGUS, AEGIS, SOLON, HARMONIA | Implementation + verification |
| 2 | APATE, NEMESIS | Red team |
| 3 | URANIA, CLOTHO, ALETHEIA, TERPSICHORE, MOMUS, CHRONOS | Vision, UX, coherence |
| Extended | SEMA, ONTOS, TESTIS, DEPLOY, … | See `docs/SWARM-MAP.md` |

v4 builder names (Prometheus, Mavka, …) are **archived**; map tasks to Ring-1 workers above. Reference: `docs/reference/builder-activation-prompts-v4.md`.

## Protocols (repo)

| Protocol | File |
|----------|------|
| Puzzle-piece design | `protocols/PROTOCOL-PUZZLE-PIECE-DESIGN.md` |
| Nervous system test | `protocols/PROTOCOL-NERVOUS-SYSTEM-TEST.md` |
| Mature power verification | `protocols/PROTOCOL-MATURE-POWER-VERIFICATION.md` |
| Build-verify loop | `protocols/PROTOCOL-BUILD-VERIFY-LOOP.md` |

## Scripts (run after each packet)

```bash
python3 NeuraWorkers/scripts/convert_project_schematics.py --write   # after adding ```text blocks
python3 NeuraWorkers/scripts/normalize_schematics.py --audit
python3 NeuraWorkers/scripts/check_design_completeness.py --design NeuraWorkers/docs/output/DESIGN-OUTPUT-SCHEMATIC.md
python3 NeuraWorkers/scripts/run_packet_tests.py <id>   # build lane only
python3 NeuraWorkers/scripts/validate_puzzle_pieces.py --packets-dir packets/
python3 NeuraWorkers/scripts/check_contract_coverage.py --design NeuraWorkers/docs/output/DESIGN-OUTPUT.md
python3 NeuraWorkers/scripts/check_security.py
python3 NeuraWorkers/scripts/check_behavior.py
python3 NeuraWorkers/scripts/check_vision.py
```

## Root operational files

| File | Purpose |
|------|---------|
| `AGENTS.md` | Platform rules + activation |
| `CURRENT-PACKET.md` | Active build unit |
| `HUMAN-DIRECTION.md` | Owner overrides |
| `packets/` | Packet workspaces (create per handoff) |

## Doctrine (unchanged)

NeuraWorkers coordinates **how** work flows. **What** to build stays in:

- `<your-project-doctrine>/`
- `docs/neura-core/WHOLE-PICTURE-CLAIM-REGISTRY.md`
- `docs/neura-core/IMPLEMENTATION-MEMORY.md`

## Bootstrap / repair

```bash
python3 NeuraWorkers/setup_neura.py --health-check
python3 NeuraWorkers/bootstrap_full_system.py
```

## Override hierarchy

**DESIGNER (design lane) > COORDINATOR > ATHENA (build lane)** — document conflicts in `docs/DECISIONS.md`.


## Portable install

See `PORTABLE.md` and `install.sh`.
