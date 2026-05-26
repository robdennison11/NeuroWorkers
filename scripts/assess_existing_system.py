#!/usr/bin/env python3
"""
assess_existing_system.py

Detects existing worker/designer systems in a project and scores them against
Neura Core v4 FINAL. Produces a migration assessment to guide install/coexist/upgrade
decisions. This script is read-only — it never modifies the project.

Python 3.10+ | stdlib only
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# ───────────────────────────────────────────────
# Constants
# ───────────────────────────────────────────────

BUILDER_INDICATORS: List[Tuple[str, Optional[str], str]] = [
    ("docs/handoffs/ directory", "docs/handoffs/", "dir"),
    ("BUILD-PROGRESS.md", "BUILD-PROGRESS.md", "file"),
    ("Worker handoff (ATHENA)", "docs/handoffs/ATHENA/", "dir"),
    ("Worker handoff (HERMES)", "docs/handoffs/HERMES/", "dir"),
    ("Worker handoff (ARGUS)", "docs/handoffs/ARGUS/", "dir"),
    ("Packet directory", "packets/", "dir"),
    ("Test runner script", "scripts/run_packet_tests.py", "file"),
    ("Platform config (.cursorrules)", ".cursorrules", "file"),
    ("Platform config (CLAUDE.md)", "CLAUDE.md", "file"),
    ("Platform config (.kimi)", ".kimi/config.json", "file"),
    ("Shallow code checker", "scripts/check_shallow.py", "file"),
    ("Behavior checker", "scripts/check_behavior.py", "file"),
    ("Vision checker", "scripts/check_vision.py", "file"),
    ("Activation prompt", None, "content:Be Athena"),
    ("Worker roster", None, "content:HANDOFF RECORD"),
]

DESIGNER_INDICATORS: List[Tuple[str, Optional[str], str]] = [
    ("Design directory", "docs/design/", "dir"),
    ("DESIGN-OUTPUT.md", "docs/output/DESIGN-OUTPUT.md", "file"),
    ("DESIGN-PROGRESS.md", "DESIGN-PROGRESS.md", "file"),
    ("Designer worker (CONFIGURATOR)", "docs/handoffs/CONFIGURATOR/", "dir"),
    ("Designer worker (DESIGNER)", "docs/handoffs/DESIGNER/", "dir"),
    ("Blueprint file", None, "content:Blueprint.md"),
    ("Activation prompt", None, "content:Be Configurator"),
    ("Design rationale", None, "content:DESIGN-RATIONALE"),
    ("Oracle cases file", None, "content:ORACLE-CASES"),
    ("Threat model", None, "content:STRIDE"),
]

GENERIC_INDICATORS: List[Tuple[str, Optional[str], str]] = [
    ("Worker docs directory", "worker-docs/", "dir"),
    ("Worker docs (alt)", "workers/", "dir"),
    ("Build system directory", "build-system/", "dir"),
    ("Handoff record", None, "content:HANDOFF"),
    ("Worker activation", None, "content:Be .* check your inbox"),
    ("Progress tracker", None, "content:PROGRESS"),
    ("Schematic file", None, "content:SCHEMATIC"),
]

DIMENSIONS: Dict[str, str] = {
    "worker_definition": "Workers clearly defined with names, roles, artifacts",
    "stage_structure": "Stages/gates numbered, described, with clear flow",
    "handoff_protocol": "Clear mechanism for passing work between workers",
    "scripts_tools": "Executable scripts for verification/automation",
    "progress_tracking": "Progress tracker with current state",
    "activation_system": "Can say 'Be [Worker]' and AI knows what to do",
    "documentation": "System is documented comprehensively",
    "protocol_coverage": "Verification protocols defined (testing, security, etc.)",
    "integration_quality": "Builder + Designer work together seamlessly",
    "schematic_preservation": "Schematics stored durably, versioned, traceable",
}

MAX_SCORE = len(DIMENSIONS) * 10

READABLE_EXTS = frozenset(("", ".md", ".txt", ".rst", ".py", ".js", ".ts", ".json",
    ".yaml", ".yml", ".toml", ".cfg", ".ini", ".sh", ".bash", ".zsh"))

logger = logging.getLogger("assess_existing_system")


# ───────────────────────────────────────────────
# Data classes
# ───────────────────────────────────────────────

@dataclass
class DetectionResult:
    name: str
    found: int
    total: int
    confidence: str
    matched: List[str] = field(default_factory=list)


@dataclass
class DimensionScore:
    score: int
    evidence: str


@dataclass
class AssessmentReport:
    project_dir: Path
    timestamp: str
    builder: DetectionResult
    designer: DetectionResult
    generic: DetectionResult
    dimensions: Dict[str, DimensionScore]
    schematics: List[Tuple[Path, int, str]]
    total_score: int
    decision: str
    reason: str
    backup: bool
    confirm: bool


# ───────────────────────────────────────────────
# Detection engine
# ───────────────────────────────────────────────

def _file_contains(root: Path, pattern: str) -> bool:
    compiled = re.compile(pattern, re.IGNORECASE)
    scanned = 0
    for path in root.rglob("*"):
        if scanned >= 500:
            break
        if not path.is_file() or path.stat().st_size >= 512_000:
            continue
        if path.suffix.lower() not in READABLE_EXTS:
            continue
        scanned += 1
        try:
            with path.open("r", encoding="utf-8", errors="ignore") as fh:
                for line in fh:
                    if compiled.search(line):
                        logger.debug("Content match: %s -> '%s'", path, pattern)
                        return True
        except OSError:
            continue
    return False


def detect_system(root: Path, indicators: List[Tuple[str, Optional[str], str]]) -> Tuple[int, List[str]]:
    found: List[str] = []
    for label, hint, kind in indicators:
        if kind in ("dir", "file"):
            if hint is None:
                continue
            target = root / hint
            if kind == "dir" and target.is_dir():
                found.append(label)
            elif kind == "file" and target.is_file():
                found.append(label)
        elif kind.startswith("content:"):
            if _file_contains(root, kind.split(":", 1)[1]):
                found.append(f"{label} ('{kind.split(':', 1)[1]}')")
    return len(found), found


def confidence(found: int, total: int) -> str:
    ratio = found / total if total else 0.0
    return "HIGH" if ratio >= 0.6 else "MEDIUM" if ratio >= 0.3 else "LOW"


# ───────────────────────────────────────────────
# Scoring engine
# ───────────────────────────────────────────────

def auto_score(b: DetectionResult, d: DetectionResult, g: DetectionResult,
               schematics: List[Tuple[Path, int, str]]) -> Dict[str, DimensionScore]:
    dims: Dict[str, DimensionScore] = {}

    # worker_definition
    s = 0; ev: List[str] = []
    if b.found > 0: s += 4; ev.append(f"{len([m for m in b.matched if 'handoff' in m.lower()])} worker dirs")
    if d.found > 0: s += 3; ev.append("designer workers")
    if g.found > 0: s += 1
    dims["worker_definition"] = DimensionScore(min(s + 2 if s >= 4 else s, 10), "; ".join(ev) or "None")

    # stage_structure
    s = 0; ev = []
    if any("PROGRESS" in m for m in b.matched): s += 4; ev.append("BUILD-PROGRESS")
    if any("PROGRESS" in m for m in d.matched): s += 3; ev.append("DESIGN-PROGRESS")
    if any("Blueprint" in m for m in d.matched): s += 2; ev.append("Blueprint")
    dims["stage_structure"] = DimensionScore(min(s, 10), "; ".join(ev) or "None")

    # handoff_protocol
    s = 0; ev = []
    if any("handoffs" in m for m in b.matched): s += 5; ev.append("handoffs/ dir")
    if any("HANDOFF" in m for m in b.matched + g.matched): s += 3; ev.append("records")
    dims["handoff_protocol"] = DimensionScore(min(s, 10), "; ".join(ev) or "None")

    # scripts_tools
    s = 0; ev = []
    scripts = [m for m in b.matched if "script" in m.lower() or "checker" in m.lower()]
    if scripts: s += 6; ev.append(f"{len(scripts)} scripts")
    if any("run_packet_tests" in m for m in b.matched): s += 2; ev.append("test runner")
    dims["scripts_tools"] = DimensionScore(min(s, 10), "; ".join(ev) or "None")

    # progress_tracking
    s = 0; ev = []
    if any("PROGRESS" in m for m in b.matched): s += 5; ev.append("BUILD-PROGRESS")
    if any("PROGRESS" in m for m in d.matched): s += 3; ev.append("DESIGN-PROGRESS")
    if g.found > 0: s += 1
    dims["progress_tracking"] = DimensionScore(min(s, 10), "; ".join(ev) or "None")

    # activation_system
    s = 0; ev = []
    if any("Be Athena" in m for m in b.matched): s += 5; ev.append("'Be Athena'")
    if any("Be Configurator" in m for m in d.matched): s += 4; ev.append("'Be Configurator'")
    if any("Be .*" in m for m in g.matched): s += 1
    dims["activation_system"] = DimensionScore(min(s, 10), "; ".join(ev) or "None")

    # documentation
    s = 0; ev = []
    if b.found > 0: s += 3; ev.append(f"{b.found} builder indicators")
    if d.found > 0: s += 4; ev.append(f"{d.found} designer indicators")
    if schematics: s += 2; ev.append(f"{len(schematics)} schematics")
    dims["documentation"] = DimensionScore(min(s, 10), "; ".join(ev) or "Minimal")

    # protocol_coverage
    s = 0; ev = []
    if any("check_shallow" in m for m in b.matched): s += 2; ev.append("shallow")
    if any("check_behavior" in m for m in b.matched): s += 2; ev.append("behavior")
    if any("check_vision" in m for m in b.matched): s += 2; ev.append("vision")
    if any("STRIDE" in m for m in d.matched): s += 3; ev.append("STRIDE")
    if any("run_packet_tests" in m for m in b.matched): s += 1; ev.append("tests")
    dims["protocol_coverage"] = DimensionScore(min(s, 10), "; ".join(ev) or "None")

    # integration_quality
    s = 0; ev = []
    if b.found > 0 and d.found > 0: s += 6; ev.append("both systems")
    elif b.found > 0: s += 3; ev.append("builder only")
    elif d.found > 0: s += 3; ev.append("designer only")
    if b.found > 3 and d.found > 2: s += 3; ev.append("multi-worker")
    dims["integration_quality"] = DimensionScore(min(s, 10), "; ".join(ev) or "None")

    # schematic_preservation
    s = 0; ev = []
    if schematics: s = min(3 + len(schematics), 8); ev.append(f"{len(schematics)} schematics")
    if any("Blueprint" in m for m in d.matched): s = min(s + 2, 10); ev.append("blueprint")
    dims["schematic_preservation"] = DimensionScore(s, "; ".join(ev) or "None")

    return dims


def compute_decision(total: int) -> Tuple[str, str]:
    if total <= 19:
        return "CLEAN INSTALL", "No existing system. Safe to install Neura Core v4 FINAL."
    elif total <= 49:
        return "MAJOR UPGRADE", "Basic system found. Recommend upgrade with backup."
    elif total <= 74:
        return "SELECTIVE UPGRADE", "Partial system. Install v4 scripts/protocols, preserve worker structure."
    elif total <= 89:
        return "COEXIST", "Mature system. v4 can augment without replacing."
    else:
        return "SKIP", "Comprehensive system. No action needed unless migrating."


# ───────────────────────────────────────────────
# Schematic discovery
# ───────────────────────────────────────────────

def find_schematics(root: Path) -> List[Tuple[Path, int, str]]:
    candidates = [
        "BUILD-PROGRESS.md", "DESIGN-PROGRESS.md",
        "docs/output/DESIGN-OUTPUT.md", "DESIGN-OUTPUT.md",
        "docs/design/DESIGN-OUTPUT.md", "Blueprint.md",
        "docs/design/Blueprint.md",
    ]
    out: List[Tuple[Path, int, str]] = []
    for cand in candidates:
        p = root / cand
        if p.is_file():
            out.append((p, p.stat().st_size, "Will preserve"))
    return out


# ───────────────────────────────────────────────
# Report formatters
# ───────────────────────────────────────────────

def fmt_markdown(r: AssessmentReport) -> str:
    lines = [
        "# MIGRATION ASSESSMENT",
        "",
        f"**Project:** `{r.project_dir}`  ",
        f"**Timestamp:** {r.timestamp}  ",
        f"**Assessor:** Neura Core v4 FINAL Compatibility Checker",
        "",
        "---",
        "",
        "## Detection Results",
        "",
        "| System Type | Indicators Found | Confidence |",
        "|-------------|-----------------|------------|",
        f"| Builder | {r.builder.found}/{r.builder.total} | {r.builder.confidence} |",
        f"| Designer | {r.designer.found}/{r.designer.total} | {r.designer.confidence} |",
        f"| Generic | {r.generic.found}/{r.generic.total} | {r.generic.confidence} |",
        "",
        f"## Score: {r.total_score}/{MAX_SCORE} ({r.decision})",
        "",
        "### Dimension Breakdown",
        "",
        "| Dimension | Score | Evidence |",
        "|-----------|-------|----------|",
    ]
    for key, dim in r.dimensions.items():
        lines.append(f"| {key.replace('_', ' ').title()} | {dim.score} | {dim.evidence} |")

    lines += ["", f"## Decision: {r.decision}", "", r.reason, "", "## Schematics Found", "",
              "| File | Size | Status |", "|------|------|--------|"]
    if r.schematics:
        for p, sz, st in r.schematics:
            lines.append(f"| {p} | {sz // 1024}KB | {st} |")
    else:
        lines.append("| — | — | No schematics detected |")

    lines += ["", "## Action Required", ""]
    if r.confirm:
        lines.append("**Human confirmation required** before proceeding.")
    if r.backup:
        lines.append("**Backup recommended** — existing files may be affected.")
    if not r.confirm and not r.backup:
        lines.append("Safe to proceed with clean install.")
    lines.append("")
    return "\n".join(lines)


def fmt_json(r: AssessmentReport) -> str:
    return json.dumps({
        "systems_detected": {"builder": r.builder.found > 0, "designer": r.designer.found > 0,
                             "generic": r.generic.found > 0},
        "confidence": {"builder": r.builder.confidence, "designer": r.designer.confidence,
                       "generic": r.generic.confidence},
        "total_score": r.total_score, "max_possible": MAX_SCORE,
        "decision": r.decision, "decision_reason": r.reason,
        "dimensions": {k: {"score": v.score, "evidence": v.evidence} for k, v in r.dimensions.items()},
        "schematics_found": [{"file": str(p), "size_bytes": sz, "status": st} for p, sz, st in r.schematics],
        "backup_required": r.backup, "human_confirmation": r.confirm,
        "project_dir": str(r.project_dir), "timestamp": r.timestamp,
    }, indent=2)


# ───────────────────────────────────────────────
# CLI & Main
# ───────────────────────────────────────────────

def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="assess_existing_system.py",
        description="Detect existing worker/designer systems and score against Neura Core v4 FINAL.",
    )
    p.add_argument("--project-dir", type=Path, default=Path.cwd(),
                   help="Project directory to scan (default: current directory)")
    p.add_argument("--out", type=Path, default=None, help="Write report to file")
    p.add_argument("--verbose", "-v", action="store_true", help="Debug logging")
    p.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(level=level, format="%(asctime)s [%(levelname)s] %(message)s",
                        datefmt="%H:%M:%S")

    root = args.project_dir.resolve()
    if not root.is_dir():
        logger.error("Not a directory: %s", root)
        return 1

    logger.info("Scanning: %s", root)

    bf, bm = detect_system(root, BUILDER_INDICATORS)
    df, dm = detect_system(root, DESIGNER_INDICATORS)
    gf, gm = detect_system(root, GENERIC_INDICATORS)

    b = DetectionResult("Builder", bf, len(BUILDER_INDICATORS), confidence(bf, len(BUILDER_INDICATORS)), bm)
    d = DetectionResult("Designer", df, len(DESIGNER_INDICATORS), confidence(df, len(DESIGNER_INDICATORS)), dm)
    g = DetectionResult("Generic", gf, len(GENERIC_INDICATORS), confidence(gf, len(GENERIC_INDICATORS)), gm)

    logger.info("Builder : %d/%d (%s)", bf, len(BUILDER_INDICATORS), b.confidence)
    logger.info("Designer: %d/%d (%s)", df, len(DESIGNER_INDICATORS), d.confidence)
    logger.info("Generic : %d/%d (%s)", gf, len(GENERIC_INDICATORS), g.confidence)

    schematics = find_schematics(root)
    logger.info("Schematics: %d", len(schematics))

    dimensions = auto_score(b, d, g, schematics)
    total = sum(v.score for v in dimensions.values())
    decision, reason = compute_decision(total)

    report = AssessmentReport(
        project_dir=root,
        timestamp=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        builder=b, designer=d, generic=g,
        dimensions=dimensions, schematics=schematics,
        total_score=total, decision=decision, reason=reason,
        backup=total >= 20, confirm=total >= 50,
    )

    output = fmt_json(report) if args.json else fmt_markdown(report)

    if args.out:
        try:
            args.out.write_text(output, encoding="utf-8")
            logger.info("Report written to %s", args.out)
        except OSError as exc:
            logger.error("Write failed: %s", exc)
            return 1
    else:
        print(output)

    return 0


if __name__ == "__main__":
    sys.exit(main())
