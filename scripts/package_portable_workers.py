#!/usr/bin/env python3
"""Build portable NeuroWorkers export for transplant into any repo.

Run from Neura Core repo root:
  python3 NeuraWorkers/scripts/package_portable_workers.py
  python3 NeuraWorkers/scripts/package_portable_workers.py --out /path/to/NeuroWorkers
"""
from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "NeuraWorkers"
DEFAULT_OUT = ROOT / "export" / "NeuroWorkers"

PORTABLE_SCRIPTS = {
    "assess_existing_system.py",
    "check_behavior.py",
    "check_complexity.py",
    "check_contract_coverage.py",
    "check_design_completeness.py",
    "check_security.py",
    "check_shallow.py",
    "check_vision.py",
    "convert_project_schematics.py",
    "normalize_schematics.py",
    "validate_puzzle_pieces.py",
    "run_packet_tests.py",
    "migrate_schematics.py",
    "threshold_tuner.py",
    "track_mutants.py",
    "generate_worker_packages.py",
    "package_portable_workers.py",
}

DESIGN_DOCS = {
    "IDEA-GENESIS-PIPELINE.md",
    "FOUR-PASS-IDEA-PIPELINE.md",
    "DESIGN-TEAM-TURN-LAW.md",
    "INDEX.md",
}

EXCLUDE_SCRIPT_PREFIXES = (
    "generate_pk_",
    "detail_pk_",
    "formatter_pk_",
    "dsecurity_pk_",
)

CORE_BUILD_WORKERS = [
    "ATHENA", "THEMIS", "MNEMOSYNE", "HERMES", "ARGUS", "AEGIS", "SOLON", "HARMONIA",
    "APATE", "NEMESIS", "URANIA", "CLOTHO", "ALETHEIA", "TERPSICHORE", "MOMUS", "CHRONOS",
]
EXTENDED_BUILD_WORKERS = [
    "SEMA", "LEXIS", "PRAGMA", "ONTOS", "TESTIS", "INTEGRA", "FUZZ", "BENCH", "MUTANT",
    "COVER", "DEPLOY", "CONFIG", "SCALE", "MONITOR", "BACKUP", "FAIL", "PIXEL", "AUDIO",
    "MATCH", "STABLE", "CONSIST", "ACCESS", "FLOW", "ERROR", "LOCAL", "PERF",
]
DESIGN_WORKERS = [
    "BRAINSTORMER", "EVOLVER", "CONFIGURATOR", "DESIGNER", "DETAIL", "DSECURITY",
    "CRITIC-A", "CRITIC-B", "CRITIC-C", "FORMATTER", "VALIDATOR", "HANDOFF",
    "ARCHIVIST", "COORDINATOR", "RECOVERY",
]


def _rm_tree(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)


def _copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _parse_designer_inboxes(ref_path: Path) -> dict[str, str]:
    if not ref_path.is_file():
        return {}
    text = ref_path.read_text(encoding="utf-8")
    blocks: dict[str, str] = {}
    hdr = r"^# INBOX [—\-] "
    for m in re.finditer(hdr + r"([^\n]+)\n(.*?)(?=\n# INBOX [—\-] |\Z)", text, re.S | re.M):
        name = m.group(1).strip().upper().replace(" ", "-")
        if name == "SECURITY":
            name = "DSECURITY"
        body = m.group(2).strip()
        blocks[name] = f"# INBOX — {m.group(1).strip()}\n\n{body}\n"
    return blocks


def _portable_inbox_body(worker: str, lane: str) -> str:
    return f"""# INBOX — {worker}

## Status
READY

## Lane
{lane}

## Read first
1. `NeuraWorkers/docs/{lane}/{"DESIGN-PROGRESS.md" if lane == "design" else "build/BUILD-PROGRESS.md"}`
2. `NeuraWorkers/FULL-SYSTEM.md`
3. `HUMAN-DIRECTION.md` (project root)
4. `NeuraWorkers/docs/reference/designer-activation-prompts.md` (design) or coordinator routing (build)

## Instructions
[Coordinator or prior worker fills task-specific instructions.]

## Output
Write results to `OUTPUT.md`. End with exactly one line: `Next route: <WORKER>`
"""


def _genesis_inboxes() -> dict[str, str]:
    return {
        "BRAINSTORMER": """# INBOX — BRAINSTORMER

## Status
READY — awaiting `open genesis` or `open improve`

## Read
- `NeuraWorkers/docs/design/IDEA-GENESIS-PIPELINE.md`
- `NeuraWorkers/docs/design/DESIGN-PROGRESS.md`
- `NeuraWorkers/templates/IDEA-TEMP.md` or `IMPROVE-TEMP.md`

## Your job
Create or refine `NeuraWorkers/docs/design/temp/IDEA-<id>.md` (new) or `IMPROVE-<id>.md` (improve).
Revolutionary-but-buildable; read project doctrine first if present.
**One turn.** End with `Next route: EVOLVER` (pass 1).
""",
        "EVOLVER": """# INBOX — EVOLVER

## Status
READY — one pass per turn

## Law
Read `NeuraWorkers/docs/design/IDEA-GENESIS-PIPELINE.md`.

Each pass:
1. Read the **full** temp file.
2. Ask: "How can I make this better?"
3. Improve it **this turn** (one focused sweep).
4. Append one row to **Pass log**.
5. Passes 1–14: `Next route: EVOLVER` · Pass 15: `Next route: CONFIGURATOR`
""",
    }


def build_export(out: Path) -> None:
    _rm_tree(out)
    out.mkdir(parents=True)

    # Core runtime
    for name in ("setup_neura.py", "bootstrap_full_system.py", "FULL-SYSTEM.md", "README.md"):
        _copy_file(SRC / name, out / name)

    # Templates & protocols
    shutil.copytree(SRC / "templates", out / "templates")
    shutil.copytree(SRC / "protocols", out / "protocols")

    # Reference library (full)
    shutil.copytree(SRC / "docs" / "reference", out / "docs" / "reference")

    # Portable design law (no project temp/state)
    (out / "docs" / "design" / "blueprints").mkdir(parents=True, exist_ok=True)
    (out / "docs" / "design" / "temp").mkdir(parents=True, exist_ok=True)
    (out / "docs" / "design" / "rationale").mkdir(parents=True, exist_ok=True)
    for fn in DESIGN_DOCS:
        src = SRC / "docs" / "design" / fn
        if src.is_file():
            _copy_file(src, out / "docs" / "design" / fn)
    _write(
        out / "docs" / "design" / "temp" / "README.md",
        "# Temp genesis artifacts\n\nIDEA-* and IMPROVE-* files live here during Phase A.\n"
        "Not canonical until CONFIGURATOR promotes scope.\n",
    )
    _write(
        out / "docs" / "design" / "MECHANISTIC-SCHEMATICS-SKELETON.md",
        (SRC / "templates" / "SCHEMATIC-BLOCK.md").read_text(encoding="utf-8")
        if (SRC / "templates" / "SCHEMATIC-BLOCK.md").is_file()
        else "# Mechanistic schematics skeleton\n\nUse SCHEMATIC-BLOCK template per organ.\n",
    )

    # Build lane templates (no packet state)
    (out / "docs" / "build").mkdir(parents=True)
    for tpl_name, content in _build_templates().items():
        _write(out / "docs" / "build" / tpl_name, content)

    # Ops docs shells
    for sub in ("critique", "verification", "output", "protocols"):
        (out / "docs" / sub).mkdir(parents=True, exist_ok=True)
    _write(out / "docs" / "DECISIONS.md", "# Decisions\n\n| Date | Decision | Owner |\n|------|----------|-------|\n")
    _write(out / "docs" / "BLOCKERS.md", "# Blockers\n\n| ID | Blocker | Owner |\n|----|---------|-------|\n")
    _copy_file(SRC / "docs" / "SWARM-MAP.md", out / "docs" / "SWARM-MAP.md")

    # Scripts
    (out / "scripts").mkdir(parents=True)
    for fn in PORTABLE_SCRIPTS:
        src = SRC / "scripts" / fn
        if src.is_file():
            _copy_file(src, out / "scripts" / fn)

    # Skills + cursor
    skill_src = ROOT / ".cursor" / "skills" / "neura-brainstorming" / "SKILL.md"
    if skill_src.is_file():
        _write(out / "skills" / "brainstorming" / "SKILL.md", _portable_brainstorm_skill(skill_src.read_text(encoding="utf-8")))
    _write(out / "cursor" / "neuro-workers.mdc.template", _cursor_rule_template())
    _write(out / "cursor" / "install.sh", _cursor_install_sh())

    # Handoffs — design
    inboxes = _parse_designer_inboxes(out / "docs" / "reference" / "designer-inbox-templates.md")
    genesis = _genesis_inboxes()
    for w in DESIGN_WORKERS:
        d = out / "docs" / "handoffs" / "design" / w
        ib = genesis.get(w) or inboxes.get(w) or _portable_inbox_body(w, "design")
        ib = ib.replace("docs/design/", "NeuraWorkers/docs/design/")
        ib = ib.replace("docs/handoffs/", "NeuraWorkers/docs/handoffs/design/")
        _write(d / "INBOX.md", ib)
        _write(d / "OUTPUT.md", f"# OUTPUT — {w}\n\n[Results]\n")
        _write(d / "HISTORY.md", f"# HISTORY — {w}\n\n[Log]\n")

    # Handoffs — build
    for w in CORE_BUILD_WORKERS + EXTENDED_BUILD_WORKERS:
        d = out / "docs" / "handoffs" / w
        if w == "ATHENA":
            _write(d / "INBOX.md", _athena_inbox())
        else:
            _write(d / "INBOX.md", _portable_inbox_body(w, "build"))
        _write(d / "OUTPUT.md", f"# OUTPUT — {w}\n\n[Results]\n")
        _write(d / "HISTORY.md", f"# HISTORY — {w}\n\n[Log]\n")

    # Portable bootstrap (no .archive dependency)
    _write(out / "bootstrap_full_system.py", _portable_bootstrap_py())

    # Patch setup_neura to recognize NeuroWorkers folder name
    setup = (SRC / "setup_neura.py").read_text(encoding="utf-8")
    if '"NeuroWorkers"' not in setup:
        setup = setup.replace(
            'NW_NAMES = ["NeuraWorkers"',
            'NW_NAMES = ["NeuroWorkers", "NeuraWorkers"',
        )
    _write(out / "setup_neura.py", setup)

    # Generalize FULL-SYSTEM + README
    _write(out / "FULL-SYSTEM.md", _portable_full_system((out / "FULL-SYSTEM.md").read_text(encoding="utf-8")))
    _write(out / "README.md", _portable_readme())
    _write(out / "PORTABLE.md", _portable_md())
    _write(out / "install.sh", _install_sh())
    _write(out / "MANIFEST.json", _manifest_json())
    _write(out / "templates" / "project-root" / "AGENTS.md", (SRC / "templates" / "AGENTS.md").read_text(encoding="utf-8"))
    _write(out / "templates" / "project-root" / "HUMAN-DIRECTION.md", _human_direction_template())
    _write(out / "templates" / "project-root" / "CURRENT-PACKET.md", _current_packet_template())
    _write(out / "logs" / ".gitkeep", "")
    (out / "docs" / "handoffs" / "INDEX.md").write_text(_handoffs_index(), encoding="utf-8")


def _build_templates() -> dict[str, str]:
    return {
        "BUILD-PROGRESS.md": """# Build Progress

## Status: READY

### Active packet: —
### Active stage: —

| Ring | Workers |
|------|---------|
| 1 | ATHENA, THEMIS, MNEMOSYNE, HERMES, ARGUS, AEGIS, SOLON, HARMONIA |
| 2 | APATE, NEMESIS |
| 3 | URANIA, CLOTHO, ALETHEIA, TERPSICHORE, MOMUS, CHRONOS |

Say: **Be ATHENA, check your inbox**
""",
        "BUILD-QUEUE.md": """# Build queue

```yaml
active_wave: —
packet_id: —
next_worker: ATHENA
```

Org pass: URANIA → CRITIC-A/B/C → VALIDATOR → wave close.
Code: set `build_code: HOLD` until owner lifts.
""",
        "BUILD-TEAM-OPERATING-MODEL.md": """# Build team operating model

1. Read `HUMAN-DIRECTION.md`
2. Read `PACKET-BUILD-READINESS-RUBRIC.md`
3. Per packet: URANIA → critics → VALIDATOR (L0–L5) → organ workers (L6)

One `Next route:` per worker response.
""",
        "PACKET-BUILD-READINESS-RUBRIC.md": """# Packet build readiness rubric

| Level | Gate |
|-------|------|
| L0 | Owner direction recorded |
| L1 | Handoff package exists |
| L2 | Schematic closure |
| L3 | URANIA gap matrix |
| L4 | CRITIC-A/B/C |
| L5 | VALIDATOR phase_b |
| L6 | PK-HARDEN / implementation proof |

`mature_claimed: false` until owner promotes.
""",
        "PACKET-BUILD-READINESS-TRACKER.md": """# Packet readiness tracker

| Wave | Packets | L3 | L5 | Org pass |
|------|---------|----|----|----------|
| — | — | — | — | — |
""",
        "DESIGN-ONLY-HOLD.md": """# Design-only hold

When `build_code: HOLD` is active: organizational pass only (gap matrices, critics, VALIDATOR).
No implementation commits without owner lift.
""",
    }


def _athena_inbox() -> str:
    return """# INBOX — ATHENA

## Status
READY

## Read first
1. `HUMAN-DIRECTION.md`
2. `NeuraWorkers/docs/build/BUILD-QUEUE.md`
3. `NeuraWorkers/docs/build/BUILD-PROGRESS.md`
4. `NeuraWorkers/FULL-SYSTEM.md`

## Routing
- New / unclear scope → **Be CONFIGURATOR, check your inbox**
- Genesis → **open genesis** → BRAINSTORMER → EVOLVER×15
- Build ready → assign Ring-1 workers per BUILD-PROGRESS

Output exactly one **Next route:** when coordinating.
"""


def _handoffs_index() -> str:
    core = "\n".join(f"- [{w}]({w}/INBOX.md)" for w in CORE_BUILD_WORKERS)
    ext = "\n".join(f"- [{w}]({w}/INBOX.md)" for w in EXTENDED_BUILD_WORKERS)
    des = "\n".join(f"- [{w}](design/{w}/INBOX.md)" for w in DESIGN_WORKERS)
    return f"# Handoffs index\n\n## Design lane\n{des}\n\n## Build — core\n{core}\n\n## Build — extended\n{ext}\n"


def _portable_bootstrap_py() -> str:
    return '''#!/usr/bin/env python3
"""Bootstrap design + build trackers (portable — no archive dependency)."""
from __future__ import annotations
import argparse
import re
from datetime import datetime
from pathlib import Path

NW = Path(__file__).resolve().parent
ROOT = NW.parent

DESIGN_WORKERS = ''' + repr(DESIGN_WORKERS) + '''

INBOX_ALIASES = {"DSECURITY": "Security", "CRITIC-A": "Critic-A", "CRITIC-B": "Critic-B", "CRITIC-C": "Critic-C"}

GENESIS_INBOXES = ''' + repr(_genesis_inboxes()) + '''


def _parse_inboxes() -> dict[str, str]:
    src = NW / "docs" / "reference" / "designer-inbox-templates.md"
    if not src.is_file():
        return {}
    text = src.read_text(encoding="utf-8")
    blocks = {}
    for m in re.finditer(r"^# INBOX [—\\-] ([^\\n]+)\\n(.*?)(?=\\n# INBOX [—\\-] |\\Z)", text, re.S | re.M):
        name = m.group(1).strip().upper().replace(" ", "-")
        if name == "SECURITY":
            name = "DSECURITY"
        blocks[name] = f"# INBOX — {m.group(1).strip()}\\n\\n{m.group(2).strip()}\\n"
    return blocks


def _ensure(path: Path, content: str, dry: bool, force: bool = False) -> None:
    if not force and path.exists() and path.read_text(encoding="utf-8") == content:
        return
    if dry:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()
    dry = args.dry_run
    ts = datetime.now().isoformat()
    inboxes = _parse_inboxes()
    alias = {v.upper().replace(" ", "-"): k for k, v in INBOX_ALIASES.items()}
    for w in DESIGN_WORKERS:
        d = NW / "docs" / "handoffs" / "design" / w
        ib = GENESIS_INBOXES.get(w) or inboxes.get(w) or inboxes.get(alias.get(w, ""))
        if not ib:
            ib = f"# INBOX — {w}\\n\\n## Status\\nREADY\\n"
        for old, new in [
            ("docs/design/", "NeuraWorkers/docs/design/"),
            ("DESIGN-PROGRESS.md", "NeuraWorkers/docs/design/DESIGN-PROGRESS.md"),
        ]:
            ib = ib.replace(old, new)
        _ensure(d / "INBOX.md", ib, dry, force=True)
    prog = f"""# Design Progress\\n\\n## Status: READY\\n### Gate: DG0\\n### Active: CONFIGURATOR\\n\\nBootstrapped: {ts}\\n"""
    _ensure(NW / "docs" / "design" / "DESIGN-PROGRESS.md", prog, dry)
    _ensure(ROOT / "HUMAN-DIRECTION.md", (NW / "templates" / "project-root" / "HUMAN-DIRECTION.md").read_text(encoding="utf-8"), dry)
    _ensure(ROOT / "CURRENT-PACKET.md", (NW / "templates" / "project-root" / "CURRENT-PACKET.md").read_text(encoding="utf-8"), dry)
    ag = NW / "templates" / "project-root" / "AGENTS.md"
    if ag.is_file():
        _ensure(ROOT / "AGENTS.md", ag.read_text(encoding="utf-8"), dry)
    print("bootstrap", "DRY-RUN" if dry else "DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _portable_full_system(text: str) -> str:
    text = text.replace("docs/neura-core/whole-picture/", "<your-project-doctrine>/")
    text = text.replace("Neura Core", "your project")
    text += "\n\n## Portable install\n\nSee `PORTABLE.md` and `install.sh`.\n"
    return text


def _portable_readme() -> str:
    return """# NeuroWorkers — portable worker team

Drop-in **design + build + brainstorm** coordination for any codebase.

## Quick start

```bash
# From your project root (parent of this folder):
./NeuroWorkers/install.sh .

# Or copy/symlink as NeuraWorkers (recommended for compatibility):
ln -s NeuroWorkers NeuraWorkers
python3 NeuraWorkers/setup_neura.py --health-check
python3 NeuraWorkers/bootstrap_full_system.py
```

## Commands

| Goal | Say |
|------|-----|
| New idea | `open genesis` → `Be BRAINSTORMER, check your inbox` |
| Improve design | `open improve` → `Be BRAINSTORMER, check your inbox` |
| Refine (15 passes) | `Be EVOLVER, check your inbox` |
| Start design cycle | `Be CONFIGURATOR, check your inbox` |
| Coordinate build | `Be ATHENA, check your inbox` |

Read **`FULL-SYSTEM.md`** and **`PORTABLE.md`**.

## Layout

- `setup_neura.py` / `bootstrap_full_system.py` — install & scaffold
- `docs/handoffs/` — 42 build workers + 15 design workers (incl. BRAINSTORMER, EVOLVER)
- `docs/design/IDEA-GENESIS-PIPELINE.md` — brainstorm law
- `docs/reference/` — activation prompts & swarm maps
- `skills/brainstorming/` — Cursor skill (optional)
- `cursor/` — rule template for Cursor IDE
"""


def _portable_md() -> str:
    return """# Portable transplant guide

## What this package is

**Functional worker system only** — not Neura Core packet state, gap matrices, or project-specific validation artifacts.

Includes:
- **Design lane** (15 workers): BRAINSTORMER → EVOLVER×15 → CONFIGURATOR → … → HANDOFF
- **Build lane** (42 workers): ATHENA-coordinated rings + extended swarm
- **Setup**: `setup_neura.py`, `bootstrap_full_system.py`, `install.sh`
- **Protocols**, **templates**, **reference library**, **portable scripts**

## Install into a project

1. Copy or clone this folder to `<project>/NeuroWorkers` (or `NeuraWorkers`).
2. Run `./NeuroWorkers/install.sh` from project root.
3. Optional Cursor: `./NeuroWorkers/cursor/install.sh`
4. Point doctrine: edit `HUMAN-DIRECTION.md` at project root.

## Folder name

`setup_neura.py` recognizes `NeuroWorkers` and `NeuraWorkers`. Symlink if tools expect `NeuraWorkers`.

## What you must provide

| Artifact | Purpose |
|----------|---------|
| `HUMAN-DIRECTION.md` | Owner north star |
| `<doctrine>/` | Architecture source of truth (your paths) |
| `packets/` or handoff packages | Per-unit build scope (optional) |

## Genesis (brainstorm)

See `docs/design/IDEA-GENESIS-PIPELINE.md`. Temp files under `docs/design/temp/` only until CONFIGURATOR promotes.

## GitHub

Clone: `git clone <your-repo-url> NeuroWorkers`
"""


def _install_sh() -> str:
    return """#!/usr/bin/env bash
set -euo pipefail
PROJECT_ROOT="${1:-$(pwd)}"
NW_SRC="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

if [[ ! -f "$NW_SRC/setup_neura.py" ]]; then
  echo "setup_neura.py not found in $NW_SRC" >&2
  exit 1
fi

# Prefer NeuraWorkers symlink for tool compatibility
if [[ ! -e NeuraWorkers ]]; then
  ln -sf "$(basename "$NW_SRC")" NeuraWorkers 2>/dev/null || cp -R "$NW_SRC" NeuraWorkers
fi
if [[ ! -e NeuroWorkers && -d NeuraWorkers ]]; then
  ln -sf NeuraWorkers NeuroWorkers 2>/dev/null || true
fi

NW="$PROJECT_ROOT/NeuraWorkers"
[[ -d "$NW" ]] || NW="$PROJECT_ROOT/NeuroWorkers"

echo "==> Health check"
python3 "$NW/setup_neura.py" --health-check || true

echo "==> Bootstrap design/build trackers"
python3 "$NW/bootstrap_full_system.py"

echo "==> Done. Read $NW/FULL-SYSTEM.md"
echo "    Say: Be ATHENA, check your inbox"
"""


def _cursor_install_sh() -> str:
    return """#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT="$(cd "$ROOT/.." && pwd)"
mkdir -p "$PROJECT/.cursor/rules"
cp "$ROOT/cursor/neuro-workers.mdc.template" "$PROJECT/.cursor/rules/neuro-workers.mdc"
echo "Installed .cursor/rules/neuro-workers.mdc"
SK="$PROJECT/.cursor/skills/neura-brainstorming"
mkdir -p "$SK"
cp "$ROOT/skills/brainstorming/SKILL.md" "$SK/SKILL.md"
echo "Installed brainstorming skill"
"""


def _cursor_rule_template() -> str:
    return """---
description: NeuroWorkers / NeuraWorkers multi-agent design and build coordination
alwaysApply: true
---

# Worker team (portable)

- Activation: `Be <WORKER>, check your inbox`
- Read `NeuraWorkers/docs/handoffs/<WORKER>/INBOX.md` or `.../design/<WORKER>/INBOX.md`
- Genesis: `open genesis` / `open improve` → BRAINSTORMER → EVOLVER (15 passes) → CONFIGURATOR
- End every worker turn with exactly one `Next route: <WORKER>`
- Do not use modal AskQuestion UI during unattended runs; plain text only

Source: `NeuroWorkers/FULL-SYSTEM.md`, `NeuroWorkers/docs/design/IDEA-GENESIS-PIPELINE.md`
"""


def _portable_brainstorm_skill(src: str) -> str:
    return src.replace("docs/neura-core/whole-picture/", "<your-project-doctrine>/").replace(
        "Neura Core", "your project"
    )


def _human_direction_template() -> str:
    return """# Human Direction

## North star
[What "done" means for this project.]

## Active directions
- None

## CRITICAL (overrides all workers)
- None

## Notes for ATHENA
- Read this file every coordination cycle.
"""


def _current_packet_template() -> str:
    return """# Current packet

## Packet ID: PENDING
## Status: AWAITING PROPOSAL

See `NeuraWorkers/docs/build/BUILD-QUEUE.md`.
"""


def _manifest_json() -> str:
    import json
    return json.dumps(
        {
            "name": "NeuroWorkers",
            "version": "2.0.0-portable",
            "design_workers": DESIGN_WORKERS,
            "build_workers_core": CORE_BUILD_WORKERS,
            "build_workers_extended": EXTENDED_BUILD_WORKERS,
            "includes_brainstorm_pipeline": True,
        },
        indent=2,
    ) + "\n"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = p.parse_args()
    build_export(args.out.resolve())
    print(f"Portable export: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
