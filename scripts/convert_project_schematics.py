#!/usr/bin/env python3
"""Convert ```text schematic blocks project-wide to Layer B format.

- Flow blocks (-> arrows): insert ```mermaid before ```text fallback
- Field/schema lists: convert fence to ```yaml
- Prose-only blocks: keep ```text

Usage:
  python3 NeuraWorkers/scripts/convert_project_schematics.py --dry-run
  python3 NeuraWorkers/scripts/convert_project_schematics.py --write
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parents[2]

INCLUDE_ROOTS = [
    ROOT / "docs" / "neura-core",
    ROOT / "NeuraWorkers" / "docs",
    ROOT / "START-HERE.md",
    ROOT / "AGENTS.md",
    ROOT / "NeuraWorkers" / "FULL-SYSTEM.md",
    ROOT / "NeuraWorkers" / "README.md",
]

# Historical packets/group-chat — convert when --include-archive
ARCHIVE_ROOTS = [
    ROOT / ".archive",
]

SKIP_PARTS = {"dont-touch", "node_modules", ".git", "__pycache__"}
TEXT_FENCE_RE = re.compile(r"^```text\s*$", re.M)
FENCE_END_RE = re.compile(r"^```\s*$", re.M)


@dataclass
class BlockChange:
    kind: str  # flow, yaml, prose, skip
    had_mermaid: bool = False


@dataclass
class FileReport:
    path: Path
    blocks: int = 0
    flow: int = 0
    yaml: int = 0
    prose: int = 0
    skipped: int = 0


def _slug(s: str, i: int) -> str:
    base = re.sub(r"[^a-zA-Z0-9]+", "_", s.strip())[:40].strip("_") or f"step_{i}"
    if base[0].isdigit():
        base = f"n_{base}"
    return f"{base}_{i}"


def _is_flow(content: str) -> bool:
    lines = [ln.rstrip() for ln in content.strip().splitlines() if ln.strip()]
    if not lines:
        return False
    arrow_lines = sum(1 for ln in lines if "->" in ln or "→" in ln)
    if arrow_lines >= 1 and arrow_lines >= len(lines) * 0.3:
        return True
    # vertical flow with leading arrows
    if any(re.match(r"^\s*->\s+", ln) for ln in lines):
        return True
    return False


def _is_field_list(content: str) -> bool:
    lines = [ln.strip() for ln in content.strip().splitlines() if ln.strip()]
    if not lines or len(lines) < 2:
        return False
    if _is_flow(content):
        return False
    # ratings / long prose
    if any(len(ln) > 120 for ln in lines):
        return False
    if lines[0].lower().startswith(("idea rating", "schematic rating", "build readiness")):
        return False
    fieldish = 0
    for ln in lines:
        if re.match(r"^[\w][\w.-]*(\s*=\s*.+)?$", ln):
            fieldish += 1
        elif re.match(r"^[\w][\w.-]*$", ln):
            fieldish += 1
    return fieldish >= max(2, len(lines) * 0.6)


def _parse_flow_steps(content: str) -> List[str]:
    steps: List[str] = []
    for raw in content.splitlines():
        ln = raw.strip()
        if not ln:
            continue
        ln = re.sub(r"^->\s*", "", ln)
        ln = re.sub(r".*->\s*", "", ln) if "->" in ln and not ln.startswith("->") else ln
        if "->" in ln:
            parts = [p.strip() for p in ln.split("->") if p.strip()]
            steps.extend(parts)
        else:
            steps.append(ln)
    out: List[str] = []
    for s in steps:
        s = s.strip()
        if s and (not out or out[-1] != s):
            out.append(s)
    return out


def _to_mermaid(steps: List[str]) -> str:
    if not steps:
        return ""
    lines = ["```mermaid", "flowchart TD"]
    ids = [_slug(s, i) for i, s in enumerate(steps)]
    for i, (sid, label) in enumerate(zip(ids, steps)):
        safe = label.replace('"', "'")[:80]
        lines.append(f'  {sid}["{safe}"]')
    for i in range(len(ids) - 1):
        lines.append(f"  {ids[i]} --> {ids[i + 1]}")
    lines.append("```")
    return "\n".join(lines) + "\n\n"


def _to_yaml(content: str) -> str:
    lines = content.strip().splitlines()
    out = ["```yaml", "fields:"]
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        if "=" in ln:
            k, _, v = ln.partition("=")
            out.append(f"  {k.strip()}: {v.strip()}")
        else:
            out.append(f"  - {ln}")
    out.append("```")
    return "\n".join(out) + "\n\n"


def _convert_block(content: str) -> Tuple[str, BlockChange]:
    body = content
    if not body.strip():
        return "```text\n\n```\n\n", BlockChange("skip")

    if _is_flow(body):
        steps = _parse_flow_steps(body)
        mermaid = _to_mermaid(steps)
        text_fallback = "```text\n" + body.strip() + "\n```\n\n"
        return mermaid + text_fallback, BlockChange("flow")

    if _is_field_list(body):
        return _to_yaml(body), BlockChange("yaml")

    return "```text\n" + body.strip() + "\n```\n\n", BlockChange("prose")


def convert_file(path: Path, write: bool) -> FileReport:
    text = path.read_text(encoding="utf-8", errors="replace")
    if "```text" not in text:
        return FileReport(path=path)

    report = FileReport(path=path)
    out: List[str] = []
    pos = 0
    for m in TEXT_FENCE_RE.finditer(text):
        report.blocks += 1
        start = m.start()
        out.append(text[pos:start])
        rest = text[m.end() :]
        end_m = FENCE_END_RE.search(rest)
        if not end_m:
            out.append(text[start:])
            pos = len(text)
            break
        body = rest[: end_m.start()]
        converted, ch = _convert_block(body)
        if ch.kind == "flow":
            report.flow += 1
        elif ch.kind == "yaml":
            report.yaml += 1
        elif ch.kind == "prose":
            report.prose += 1
        else:
            report.skipped += 1
        out.append(converted)
        pos = m.end() + end_m.end()
    out.append(text[pos:])
    new_text = "".join(out)

    if write and new_text != text:
        path.write_text(new_text, encoding="utf-8")

    return report


def iter_md_files(include_archive: bool = False) -> List[Path]:
    files: List[Path] = []
    roots = list(INCLUDE_ROOTS)
    if include_archive:
        roots.extend(ARCHIVE_ROOTS)
    for root_spec in roots:
        if root_spec.is_file():
            if root_spec.suffix == ".md":
                files.append(root_spec)
            continue
        if not root_spec.exists():
            continue
        for p in root_spec.rglob("*.md"):
            if any(part in SKIP_PARTS for part in p.parts):
                continue
            files.append(p)
    # dedupe
    seen = set()
    uniq: List[Path] = []
    for p in files:
        rp = p.resolve()
        if rp not in seen:
            seen.add(rp)
            uniq.append(p)
    return sorted(uniq)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument(
        "--include-archive",
        action="store_true",
        help="Also convert .archive/ historical markdown",
    )
    args = ap.parse_args()
    if not args.write:
        args.dry_run = True

    reports: List[FileReport] = []
    for p in iter_md_files(include_archive=args.include_archive):
        r = convert_file(p, write=args.write)
        if r.blocks:
            reports.append(r)

    total_blocks = sum(r.blocks for r in reports)
    total_flow = sum(r.flow for r in reports)
    total_yaml = sum(r.yaml for r in reports)
    total_prose = sum(r.prose for r in reports)

    report_path = ROOT / "NeuraWorkers" / "docs" / "output" / "PROJECT-SCHEMATIC-CONVERSION-REPORT.md"
    lines = [
        "# Project schematic conversion report",
        "",
        f"**Mode:** {'WRITE' if args.write else 'DRY-RUN'}",
        f"**Files converted:** {len(reports)}",
        f"**Blocks processed:** {total_blocks}",
        "",
        "| Conversion | Count |",
        "|------------|-------|",
        f"| Flow (+ mermaid + text fallback) | {total_flow} |",
        f"| Field list → yaml | {total_yaml} |",
        f"| Prose (text kept) | {total_prose} |",
        "",
        "## Per file",
        "",
        "| File | Blocks | Flow | YAML | Prose |",
        "|------|--------|------|------|-------|",
    ]
    for r in sorted(reports, key=lambda x: str(x.path)):
        rel = r.path.relative_to(ROOT) if r.path.is_relative_to(ROOT) else r.path
        lines.append(f"| `{rel}` | {r.blocks} | {r.flow} | {r.yaml} | {r.prose} |")

    lines.extend(
        [
            "",
            "## Scope",
            "",
            "- Included: `docs/neura-core/` (except dont-touch), `NeuraWorkers/docs/`, root guides",
            f"- Archive: {'included' if args.include_archive else 'excluded (use --include-archive)'}",
            "",
            "**Standard:** `NeuraWorkers/docs/design/SCHEMATIC-FORMAT-STANDARD.md`",
        ]
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Report: {report_path}")
    print(f"files={len(reports)} blocks={total_blocks} flow={total_flow} yaml={total_yaml} prose={total_prose}")
    if args.dry_run:
        print("DRY-RUN — use --write to apply")
    return 0


if __name__ == "__main__":
    sys.exit(main())
