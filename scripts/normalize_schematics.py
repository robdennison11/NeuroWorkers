#!/usr/bin/env python3
"""Audit and retrofit design schematics to SCHEMATIC-FORMAT-STANDARD.md.

  python3 NeuraWorkers/scripts/normalize_schematics.py --audit
  python3 NeuraWorkers/scripts/normalize_schematics.py --write

Exit 0 if audit clean enough; 1 if major gaps remain.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NW = ROOT / "NeuraWorkers"
DESIGN = NW / "docs" / "design"
OUTPUT = NW / "docs" / "output"
REPORT = OUTPUT / "SCHEMATIC-RETROFIT-REPORT.md"

SCAN_DIRS = [
    DESIGN,
    NW / "docs" / "critique",
    OUTPUT,
    ROOT / "docs" / "neura-core" / "whole-picture",
]

INTERFACE_MARKERS = ("**Inputs:**", "**State:**", "**Outputs:**", "**Update triggers:**")


@dataclass
class Stats:
    files: int = 0
    text_fences: int = 0
    mermaid_fences: int = 0
    yaml_fences: int = 0
    interface_blocks: int = 0
    broken_mermaid_hints: list[str] = field(default_factory=list)


def scan_file(path: Path, stats: Stats) -> None:
    stats.files += 1
    text = path.read_text(encoding="utf-8", errors="replace")
    stats.text_fences += len(re.findall(r"^```text\s*$", text, re.M))
    stats.mermaid_fences += len(re.findall(r"^```mermaid\s*$", text, re.M))
    stats.yaml_fences += len(re.findall(r"^```ya?ml\s*$", text, re.M))
    stats.interface_blocks += text.count("### Schematic interface")
    # crude mermaid hazard scan
    for i, line in enumerate(text.splitlines(), 1):
        if "```mermaid" in line:
            continue
        if re.search(r"\b\w+/\w+\b", line) and "-->" in line:
            stats.broken_mermaid_hints.append(f"{path}:{i} possible slash in mermaid edge")
        if re.search(r"subgraph\s+\w+\s+\[.*[/\\].*\]", line):
            stats.broken_mermaid_hints.append(f"{path}:{i} slash in subgraph label")


def write_report(stats: Stats) -> str:
    lines = [
        "# Schematic retrofit report",
        "",
        f"**Files scanned:** {stats.files}",
        "",
        "| Fence type | Count | Renders as graphic? |",
        "|------------|-------|---------------------|",
        f"| ` ```text ` | {stats.text_fences} | No (fallback) |",
        f"| ` ```mermaid ` | {stats.mermaid_fences} | Yes |",
        f"| ` ```yaml ` | {stats.yaml_fences} | No |",
        f"| Schematic interface blocks | {stats.interface_blocks} | N/A |",
        "",
        "## Interpretation",
        "",
        "- High `text` + low `mermaid` → diagrams will **not** show as graphics until mermaid pairs are added.",
        "- Layer B canonical file: `docs/design/MECHANISTIC-SCHEMATICS.md`",
        "- Layer C for scripts: `docs/output/DESIGN-OUTPUT-SCHEMATIC.md`",
        "",
    ]
    if stats.broken_mermaid_hints:
        lines.append("## Mermaid hazards\n")
        for h in stats.broken_mermaid_hints[:20]:
            lines.append(f"- {h}")
    else:
        lines.append("## Mermaid hazards\n\nNone flagged.\n")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", action="store_true", help="Write SCHEMATIC-RETROFIT-REPORT.md")
    ap.add_argument("--write", action="store_true", help="Ensure canonical B+C files exist (idempotent)")
    args = ap.parse_args()
    if not args.audit and not args.write:
        args.audit = True

    stats = Stats()
    for d in SCAN_DIRS:
        if not d.exists():
            continue
        for p in d.rglob("*.md"):
            if ".archive" in p.parts:
                continue
            scan_file(p, stats)

    if args.audit:
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(write_report(stats), encoding="utf-8")
        print(f"Report: {REPORT}")

    if args.write:
        mech = DESIGN / "MECHANISTIC-SCHEMATICS.md"
        dout = OUTPUT / "DESIGN-OUTPUT-SCHEMATIC.md"
        if not mech.exists():
            print(f"WARN: {mech} missing — run DESIGNER retrofit pass")
        if not dout.exists():
            print(f"WARN: {dout} missing — run FORMATTER retrofit pass")
        else:
            print(f"OK: {dout}")

    print(
        f"text={stats.text_fences} mermaid={stats.mermaid_fences} "
        f"interfaces={stats.interface_blocks}"
    )
    missing = not (DESIGN / "MECHANISTIC-SCHEMATICS.md").exists() or not (
        OUTPUT / "DESIGN-OUTPUT-SCHEMATIC.md"
    ).exists()
    if missing:
        print("WARN: canonical Layer B or C file missing")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
