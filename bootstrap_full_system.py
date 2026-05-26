#!/usr/bin/env python3
"""Bootstrap design + build trackers (portable — no archive dependency)."""
from __future__ import annotations
import argparse
import re
from datetime import datetime
from pathlib import Path

NW = Path(__file__).resolve().parent
ROOT = NW.parent

DESIGN_WORKERS = ['BRAINSTORMER', 'EVOLVER', 'CONFIGURATOR', 'DESIGNER', 'DETAIL', 'DSECURITY', 'CRITIC-A', 'CRITIC-B', 'CRITIC-C', 'FORMATTER', 'VALIDATOR', 'HANDOFF', 'ARCHIVIST', 'COORDINATOR', 'RECOVERY']

INBOX_ALIASES = {"DSECURITY": "Security", "CRITIC-A": "Critic-A", "CRITIC-B": "Critic-B", "CRITIC-C": "Critic-C"}

GENESIS_INBOXES = {'BRAINSTORMER': '# INBOX — BRAINSTORMER\n\n## Status\nREADY — awaiting `open genesis` or `open improve`\n\n## Read\n- `NeuraWorkers/docs/design/IDEA-GENESIS-PIPELINE.md`\n- `NeuraWorkers/docs/design/DESIGN-PROGRESS.md`\n- `NeuraWorkers/templates/IDEA-TEMP.md` or `IMPROVE-TEMP.md`\n\n## Your job\nCreate or refine `NeuraWorkers/docs/design/temp/IDEA-<id>.md` (new) or `IMPROVE-<id>.md` (improve).\nRevolutionary-but-buildable; read project doctrine first if present.\n**One turn.** End with `Next route: EVOLVER` (pass 1).\n', 'EVOLVER': '# INBOX — EVOLVER\n\n## Status\nREADY — one pass per turn\n\n## Law\nRead `NeuraWorkers/docs/design/IDEA-GENESIS-PIPELINE.md`.\n\nEach pass:\n1. Read the **full** temp file.\n2. Ask: "How can I make this better?"\n3. Improve it **this turn** (one focused sweep).\n4. Append one row to **Pass log**.\n5. Passes 1–14: `Next route: EVOLVER` · Pass 15: `Next route: CONFIGURATOR`\n'}


def _parse_inboxes() -> dict[str, str]:
    src = NW / "docs" / "reference" / "designer-inbox-templates.md"
    if not src.is_file():
        return {}
    text = src.read_text(encoding="utf-8")
    blocks = {}
    for m in re.finditer(r"^# INBOX [—\-] ([^\n]+)\n(.*?)(?=\n# INBOX [—\-] |\Z)", text, re.S | re.M):
        name = m.group(1).strip().upper().replace(" ", "-")
        if name == "SECURITY":
            name = "DSECURITY"
        blocks[name] = f"# INBOX — {m.group(1).strip()}\n\n{m.group(2).strip()}\n"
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
            ib = f"# INBOX — {w}\n\n## Status\nREADY\n"
        for old, new in [
            ("docs/design/", "NeuraWorkers/docs/design/"),
            ("DESIGN-PROGRESS.md", "NeuraWorkers/docs/design/DESIGN-PROGRESS.md"),
        ]:
            ib = ib.replace(old, new)
        _ensure(d / "INBOX.md", ib, dry, force=True)
    prog = f"""# Design Progress\n\n## Status: READY\n### Gate: DG0\n### Active: CONFIGURATOR\n\nBootstrapped: {ts}\n"""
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
