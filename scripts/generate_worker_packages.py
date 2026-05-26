#!/usr/bin/env python3
"""
generate_worker_packages.py — Neura Core Worker Package Generator

Auto-generates per-worker information packages from design documents.
Parses DESIGN-OUTPUT.md and creates context-limited packages (3000 lines max)
for each of 13 builder + 13 designer workers.

Usage::

    python generate_worker_packages.py --design DESIGN-OUTPUT.md --component WP-040 -o packages/
    python generate_worker_packages.py --design DESIGN-OUTPUT.md --worker Hermes -o packages/
    python generate_worker_packages.py --design DESIGN-OUTPUT.md --mode designer -o packages/
    python generate_worker_packages.py --list-workers
    python generate_worker_packages.py --verify packages/ --max-lines 3000
"""
from __future__ import annotations

import argparse
import dataclasses
import re
import sys
import textwrap
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Final

DEFAULT_MAX_LINES: Final[int] = 3000
PACKAGE_EXT: Final[str] = ".worker-package.md"


@dataclasses.dataclass(frozen=True)
class Worker:
    """Worker identity, role, and content-filter keywords."""
    name: str
    role: str
    mode: str           # "builder" or "designer"
    ring: int           # 1-3 for builders, 0 for designers
    keywords: tuple[str, ...]
    description: str
    outputs: tuple[str, ...]
    next_worker: str


@dataclasses.dataclass
class Section:
    """A parsed heading-delimited block from a design document."""
    title: str
    level: int
    body: str
    line_start: int
    line_end: int
    tags: list[str] = dataclasses.field(default_factory=list)

    @property
    def line_count(self) -> int:
        return self.body.count("\n") + 1 if self.body else 0


@dataclasses.dataclass
class DesignDoc:
    path: Path
    raw: str
    lines: list[str]
    sections: list[Section]
    component_id: str
    organ: str


# ---------------------------------------------------------------------------
# Worker catalogues
# ---------------------------------------------------------------------------

BUILDER_WORKERS: Final[list[Worker]] = [
    Worker("Athena", "Coordinator — packet-lifecycle orchestration",
           "builder", 1, ("coordination", "lifecycle", "lock", "stage",
           "gate", "handoff", "escalation", "orchestrat"),
           "Orchestrates the packet lifecycle: locking, stage transitions, "
           "handoffs, conflict resolution. Owns the Authority Separation Matrix. "
           "Cannot approve packets — coordinates, not evaluates.",
           ("PACKET-LIFECYCLE-LOG.md",), "Hermes"),
    Worker("Hermes", "Primary Builder — writes core implementation code",
           "builder", 1, ("build", "implement", "code", "function",
           "contract", "signature", "test", "write", "src/", "module"),
           "Writes production-quality implementation code with tests. "
           "Responds to challenges. Cannot approve own code (Fresh Eyes Rule).",
           ("BUILD-LOG.md", "PRE-MORTEM-OBITUARY.md", "O-CASES.md"), "Prometheus"),
    Worker("Prometheus", "GC Challenge Lead — adversarial code review",
           "builder", 2, ("challenge", "gc-challenge", "adversarial",
           "review", "critique", "flaw", "hole", "weakness"),
           "Runs adversarial review rounds to find what builders missed: "
           "subtle bugs, edge cases, wrong assumptions. Independent from builder.",
           ("GC-CHALLENGE-RESULTS.md",), "Argus"),
    Worker("Argus", "Guardian — mature power verification",
           "builder", 1, ("verify", "mature power", "mature-power",
           "evidence", "file:line", "arf", "afs", "verification"),
           "Verifies mature power claims with behavioral proof and file:line "
           "evidence. Runs ARF, AFS, SIC. Verdict is HARD BLOCK.",
           ("MATURE-POWER-VERIFICATION.md", "AFS-SCORECARD.md"), "PROSECUTE"),
    Worker("PROSECUTE", "Internal Prosecutor — bias override review",
           "builder", 2, ("prosecute", "override", "bias", "prosecutor",
           "internal", "review", "challenge"),
           "Reviews verification evidence for confirmation bias, group-think, "
           "and override attempts. Applies SDC format for semantic diffs.",
           ("PROSECUTE-REVIEW.md",), "Mavka"),
    Worker("Mavka", "Devil's Advocate — stress and edge-case testing",
           "builder", 2, ("stress", "edge case", "devil", "advocate",
           "scenario", "shock", "injection"),
           "Designs diabolical scenarios to break the implementation. "
           "Not trying to help — trying to make it fail.",
           ("SHOCK-VERDICT.md",), "Icarus"),
    Worker("Icarus", "Stub Specialist — detects shallow implementations",
           "builder", 1, ("stub", "shallow", "constant return", "empty body",
           "placeholder", "todo", "fixme"),
           "Detects shallow code: constant-return stubs, empty bodies, TODOs, "
           "pass-through code. Runs ARF Case-D detection.",
           ("STUB-REPORT.md",), "Sophia"),
    Worker("Sophia", "Vision Oracle — semantic invariant checking",
           "builder", 2, ("invariant", "semantic", "vision", "schema",
           "schematic", "vsdc", "integrity"),
           "Ensures semantic invariants are enforced structurally. Runs SIC "
           "checks. BLACK shrinkage alert is HARD BLOCK.",
           ("SIC-REPORT.md", "VISION-PARITY-AUDIT.md"), "Apate"),
    Worker("Apate", "Deception Analyst — nullification and red-team",
           "builder", 3, ("apate", "nullification", "red team", "deception",
           "a4", "mpnt", "injection", "strike"),
           "Runs nullification tests and A1 injection attacks. STRIKE scenarios. "
           "The system's red team.",
           ("MPNT-REPORT.md", "INJECTION-REPORT.md"), "Phoenix"),
    Worker("Phoenix", "Stress Test Lead — STRIKE protocol execution",
           "builder", 2, ("phoenix", "stress test", "strike", "inject",
           "mutant", "survived"),
           "Executes STRIKE protocol: injects mutants, measures survival rates. "
           "SURVIVED mutants are failures.",
           ("STRIKE-LOG.md", "INJECTION-REPORT.md"), "Thanatos"),
    Worker("Thanatos", "Integration Auditor — cross-organ contract tracing",
           "builder", 1, ("integration", "contract", "cross-organ",
           "interface", "api"),
           "Traces cross-organ contracts end-to-end. Integration without traced "
           "contracts is phantom integration.",
           ("INTEGRATION-TRACE.md",), "Hestia"),
    Worker("Hestia", "Memory Specialist — provenance and state tracking",
           "builder", 1, ("hestia", "provenance", "memory", "state",
           "tracking", "audit trail"),
           "Ensures every decision has a provenance trail. Verifies "
           "STATE-PROPAGATION-TRACE.md completeness.",
           ("STATE-PROPAGATION-TRACE.md",), "Clio"),
    Worker("Clio", "Documentation Verifier — final doc review",
           "builder", 1, ("clio", "document", "doc", "verify", "final review"),
           "Reviews documentation for accuracy and completeness. Verifies "
           "READMEs, handoff docs, BUILD-PROGRESS.md.",
           ("BUILD-PROGRESS.md", "HANDOFF-DOC.md"), "(complete)"),
]

DESIGNER_WORKERS: Final[list[Worker]] = [
    Worker("Configurator", "Design Configurator — parameters and constraints",
           "designer", 0, ("config", "parameter", "constraint", "setting",
           "environment"), "Defines design-space parameters and configuration "
           "schema.", ("DESIGN-CONFIG.md",), "Designer"),
    Worker("Designer", "Lead Designer — architectural blueprint",
           "designer", 0, ("architect", "blueprint", "design", "structure",
           "pattern", "module"), "Creates the core architectural blueprint: "
           "components, modules, interaction patterns.",
           ("DESIGN-BLUEPRINT.md",), "Detail"),
    Worker("Detail", "Detail Designer — low-level specifications",
           "designer", 0, ("detail", "spec", "specification", "field",
           "type", "enum", "interface", "method"), "Fills low-level specs: "
           "data types, field definitions, method signatures, enum values.",
           ("DESIGN-DETAIL.md",), "Security"),
    Worker("Security", "Security Designer — threat model and mitigations",
           "designer", 0, ("security", "threat", "attack", "mitigation",
           "risk", "vulnerability", "sanitize", "auth"), "Creates threat "
           "models, identifies attack vectors, defines mitigations.",
           ("DESIGN-SECURITY.md",), "Critic-A"),
    Worker("Critic-A", "Design Critic Alpha — structural critique",
           "designer", 0, ("critic", "critique", "structural", "flaw",
           "inconsistency", "gap"), "Critiques design structure: missing "
           "components, inconsistent patterns, architectural gaps.",
           ("DESIGN-CRITIQUE-A.md",), "Critic-B"),
    Worker("Critic-B", "Design Critic Beta — semantic critique",
           "designer", 0, ("critic", "critique", "semantic", "meaning",
           "logic", "algorithm"), "Critiques semantics: algorithm "
           "correctness, logical consistency, meaning preservation.",
           ("DESIGN-CRITIQUE-B.md",), "Critic-C"),
    Worker("Critic-C", "Design Critic Gamma — feasibility critique",
           "designer", 0, ("critic", "critique", "feasibility", "practical",
           "complexity", "performance"), "Critiques feasibility: complexity "
           "budgets, performance targets, resource limits.",
           ("DESIGN-CRITIQUE-C.md",), "Formatter"),
    Worker("Formatter", "Design Formatter — standardizes document structure",
           "designer", 0, ("format", "style", "template", "markdown",
           "heading", "section"), "Standardizes document structure and "
           "produces final DESIGN-OUTPUT.md.",
           ("DESIGN-OUTPUT.md",), "Validator"),
    Worker("Validator", "Design Validator — completeness and consistency",
           "designer", 0, ("validate", "completeness", "consistent",
           "checklist"), "Runs final completeness check: every function "
           "has signature, every contract has tests.",
           ("DESIGN-VALIDATION.md",), "Handoff"),
    Worker("Handoff", "Handoff Designer — builder transition document",
           "designer", 0, ("handoff", "transition", "builder", "package",
           "assignment"), "Creates builder transition documents and "
           "package assignments.", ("DESIGN-HANDOFF.md",), "Archivist"),
    Worker("Archivist", "Design Archivist — version history and audit trail",
           "designer", 0, ("archive", "version", "history", "audit",
           "changelog"), "Maintains version history, audit trail, and "
           "changelog.", ("DESIGN-ARCHIVE.md",), "Coordinator"),
    Worker("Coordinator", "Design Coordinator — cross-worker alignment",
           "designer", 0, ("coordinate", "align", "sync", "consensus"),
           "Ensures cross-worker alignment and resolves conflicting decisions.",
           ("DESIGN-COORDINATION.md",), "Recovery"),
    Worker("Recovery", "Recovery Designer — rollback and contingency plans",
           "designer", 0, ("recover", "rollback", "contingency", "backup"),
           "Defines rollback procedures and graceful degradation strategies.",
           ("DESIGN-RECOVERY.md",), "(complete)"),
]

ALL_WORKERS: Final[list[Worker]] = BUILDER_WORKERS + DESIGNER_WORKERS


# ---------------------------------------------------------------------------
# Document parsing
# ---------------------------------------------------------------------------

def _detect_component_id(text: str) -> str:
    """Extract component ID from design document text.

    >>> _detect_component_id("Design for WP-040 — Router")
    'WP-040'
    """
    for pat in [r"(WP-\d{3})", r"(NC-[A-Z]+)", r"Component\s*[:\-]?\s*([A-Z0-9\-]+)"]:
        if m := re.search(pat, text, re.I):
            return m.group(1)
    return "UNKNOWN"


def _detect_organ(text: str) -> str:
    """Extract organ name from design document text."""
    for pat in [r"#\s*(Kernel)", r"#\s*(Memory)", r"#\s*(Security)",
                r"Organ\s*[:\-]?\s*([A-Za-z]+)"]:
        if m := re.search(pat, text, re.I):
            return m.group(1).capitalize()
    return "Unknown"


def _parse_sections(lines: list[str]) -> list[Section]:
    """Parse markdown lines into heading-delimited sections."""
    sections: list[Section] = []
    heading_re = re.compile(r"^(#{1,6})\s+(.*)$")
    cur_title, cur_level, cur_start = "", 0, 0
    cur_body: list[str] = []

    def flush(end: int) -> None:
        if cur_title:
            sections.append(Section(cur_title, cur_level,
                           "\n".join(cur_body).rstrip("\n"), cur_start, end))

    for i, line in enumerate(lines, 1):
        m = heading_re.match(line)
        if m:
            flush(i - 1)
            cur_level = len(m.group(1))
            cur_title = m.group(2).strip()
            cur_start = i
            cur_body = []
        else:
            cur_body.append(line)
    flush(len(lines))
    return sections


def _tag_sections(sections: list[Section], workers: list[Worker]) -> list[Section]:
    """Tag each section with matching worker names based on keywords."""
    out: list[Section] = []
    for s in sections:
        hay = f"{s.title}\n{s.body}".lower()
        tags = [w.name for w in workers if any(k in hay for k in w.keywords)]
        out.append(dataclasses.replace(s, tags=tags))
    return out


def _parse_design(path: Path) -> DesignDoc:
    """Parse a DESIGN-OUTPUT.md into a structured DesignDoc.

    Raises:
        FileNotFoundError: with suggested paths if file missing.
    """
    if not path.exists():
        raise FileNotFoundError(
            f"Design document not found: {path}\n"
            f"Suggestions: docs/design/DESIGN-OUTPUT.md, "
            f"design/DESIGN-OUTPUT.md, docs/DESIGN-OUTPUT.md")
    raw = path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    return DesignDoc(path, raw, lines, [], _detect_component_id(raw),
                     _detect_organ(raw))


# ---------------------------------------------------------------------------
# Package generation
# ---------------------------------------------------------------------------

def _extract_sections_by_title_keyword(sections: list[Section],
                                        keywords: tuple[str, ...]) -> str:
    """Join sections whose titles match any of *keywords*."""
    out: list[str] = []
    for s in sections:
        tl = s.title.lower()
        if any(k in tl for k in keywords):
            out.append(f"### {s.title}\n\n{s.body}")
    return "\n\n".join(out)


def _build_package(doc: DesignDoc, worker: Worker,
                   all_secs: list[Section], max_lines: int) -> str:
    """Render a single worker's package as markdown."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    worker_secs = [s for s in all_secs if worker.name in s.tags]

    # Context summary: first 2 H1/H2 bodies
    ctx_parts: list[str] = []
    for s in all_secs:
        if s.level <= 2 and len(ctx_parts) < 2:
            p = s.body.replace("\n", " ").strip()
            if p:
                ctx_parts.append(p[:800])
    ctx = "\n\n".join(ctx_parts) if ctx_parts else "(No summary available)"

    # Assignments
    if worker_secs:
        asgn = "\n\n".join(
            f"### {s.title} (L{s.line_start}-{s.line_end})\n\n{s.body}"
            for s in worker_secs)
    else:
        asgn = ("(No directly-assigned sections. Review the full design "
                "and produce specialized artifacts per your role.)")

    contracts = _extract_sections_by_title_keyword(
        all_secs, ("contract", "signature", "function spec", "interface"))
    deps = _extract_sections_by_title_keyword(
        all_secs, ("depend", "consumer", "provider", "cross-organ"))
    sec = _extract_sections_by_title_keyword(
        all_secs, ("security", "threat", "mitigation", "vulnerability"))
    rat = _extract_sections_by_title_keyword(
        all_secs, ("rationale", "design decision", "why"))

    excluded = [s.title for s in all_secs if worker.name not in s.tags][:20]
    exc_txt = "\n".join(f"- {t}" for t in excluded)
    if len([s for s in all_secs if worker.name not in s.tags]) > 20:
        exc_txt += "\n- ... and more"

    ring_str = f"Ring {worker.ring}" if worker.ring else "Designer"
    out_files = "\n".join(f"- ``{o}``" for o in worker.outputs)

    parts = {
        "header": (f"# PACKAGE -- {worker.name} -- {doc.component_id}\n"
                   f"**Generated:** {now}\n"
                   f"**Source:** {doc.path}\n"
                   f"**Organ:** {doc.organ}\n"
                   f"**Mode:** {worker.mode}\n"
                   f"**Lines:** [computed / {max_lines} max]"),
        "role": (f"## YOUR ROLE\n**{worker.name}** -- {worker.role}  \n"
                 f"**Ring:** {ring_str}\n\n{worker.description}"),
        "context": f"## CONTEXT SUMMARY\n\n{ctx}",
        "assignments": f"## YOUR ASSIGNMENTS\n\n{asgn}",
        "contracts": f"## CONTRACTS\n\n{contracts or '(No contracts found.)'}",
        "dependencies": f"## DEPENDENCIES\n\n{deps or '(No dependencies found.)'}",
        "security": (f"## SECURITY CONSIDERATIONS\n\n"
                     f"{sec or '(No security section found.)'}"),
        "rationale": (f"## DESIGN RATIONALE\n\n"
                      f"{rat or '(No rationale found.)'}"),
        "excluded": (f"## WHAT YOU DON'T SEE (Intentionally Excluded)\n\n"
                     f"Excluded to prevent information overload:\n{exc_txt}"),
        "output": f"## YOUR OUTPUT\nProduce:\n{out_files}",
        "next": f"## NEXT WORKER\nHand off to: **{worker.next_worker}**",
    }

    full = "\n\n---\n\n".join(parts.values())
    lines = full.splitlines()

    if len(lines) > max_lines:
        trunc = lines[: max_lines - 5]
        trunc.append(f"\n---\n*Package truncated at {max_lines} line limit.*")
        warn = ("> **WARNING:** Package exceeded line cap and was truncated.\n")
        return warn + "\n".join(trunc)
    return full


def _write_package(pkg: str, worker: Worker, out_dir: Path) -> Path:
    """Write rendered package markdown to disk. Returns file path."""
    d = out_dir / worker.mode
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{worker.name}{PACKAGE_EXT}"
    p.write_text(pkg, encoding="utf-8")
    return p


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------

def verify_packages(packages_dir: Path, max_lines: int) -> dict[str, Any]:
    """Verify generated packages against quality checks.

    Returns dict with ``passed`` (bool), ``violations`` (list), ``stats`` (dict).
    """
    violations: list[str] = []
    stats = {"packages": 0, "total_lines": 0, "max_seen": 0}
    files = list(packages_dir.rglob(f"*{PACKAGE_EXT}"))
    for fp in files:
        text = fp.read_text(encoding="utf-8")
        lc = len(text.splitlines())
        stats["packages"] += 1
        stats["total_lines"] += lc
        stats["max_seen"] = max(stats["max_seen"], lc)
        name = fp.stem.replace(".worker-package", "")
        if lc > max_lines:
            violations.append(f"{name}: {lc} lines > cap {max_lines}")
        for sec in ("YOUR ASSIGNMENTS", "CONTRACTS"):
            if f"## {sec}" not in text:
                violations.append(f"{name}: missing {sec}")
        if name == "Security" and "## SECURITY CONSIDERATIONS" not in text:
            violations.append(f"{name}: Security worker missing security section")
    return {"passed": not violations, "violations": violations, "stats": stats}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="generate_worker_packages.py",
        description="Neura Core Worker Package Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            Examples:
              %(prog)s --design DESIGN-OUTPUT.md --component WP-040 -o packages/
              %(prog)s --design DESIGN-OUTPUT.md --worker Hermes -o packages/
              %(prog)s --design DESIGN-OUTPUT.md --mode designer -o packages/
              %(prog)s --list-workers
              %(prog)s --verify packages/ --max-lines 3000
        """),
    )
    p.add_argument("--design", type=Path, help="Path to DESIGN-OUTPUT.md")
    p.add_argument("--component", help="Component ID (auto-detected if omitted)")
    p.add_argument("--worker", help="Generate for a single worker only")
    p.add_argument("--mode", choices=["builder", "designer", "all"],
                   default="builder", help="Worker mode (default: builder)")
    p.add_argument("--output", "-o", type=Path, default=Path("packages"),
                   help="Output directory (default: packages/)")
    p.add_argument("--max-lines", type=int, default=DEFAULT_MAX_LINES,
                   help=f"Line cap per package (default: {DEFAULT_MAX_LINES})")
    p.add_argument("--list-workers", action="store_true",
                   help="List all 26 workers and exit")
    p.add_argument("--verify", type=Path, metavar="DIR",
                   help="Verify packages in DIR and exit")
    p.add_argument("--dry-run", action="store_true",
                   help="Show what would be generated without writing")
    p.add_argument("--verbose", "-v", action="store_true")
    return p


def list_workers() -> None:
    """Print formatted table of all workers."""
    print("=" * 60 + "\nNeura Core — Available Workers\n" + "=" * 60)
    print("\n--- Builder Workers (13) ---")
    for w in BUILDER_WORKERS:
        print(f"  {w.name:<14}  {w.role}")
    print("\n--- Designer Workers (13) ---")
    for w in DESIGNER_WORKERS:
        print(f"  {w.name:<14}  {w.role}")
    print("=" * 60)


def main(argv: list[str] | None = None) -> int:
    """Main entry point. Returns 0 on success, 1 on error."""
    args = _build_parser().parse_args(argv)

    if args.list_workers:
        list_workers()
        return 0

    if args.verify:
        r = verify_packages(args.verify, args.max_lines)
        print(f"\nVerification: {args.verify}")
        print(f"  Packages: {r['stats']['packages']}  "
              f"Total lines: {r['stats']['total_lines']}  "
              f"Max: {r['stats']['max_seen']}")
        print(f"  Status: {'PASS' if r['passed'] else 'FAIL'}")
        for v in r["violations"]:
            print(f"  ! {v}")
        return 0 if r["passed"] else 1

    if not args.design:
        print("Error: --design required (unless --list-workers or --verify)",
              file=sys.stderr)
        return 1

    try:
        doc = _parse_design(args.design)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except PermissionError:
        print(f"Error: Cannot read {args.design}", file=sys.stderr)
        return 1

    if args.verbose:
        print(f"Parsed {doc.path}: {len(doc.lines)} lines, "
              f"component={doc.component_id}, organ={doc.organ}")

    workers = {
        "builder": BUILDER_WORKERS, "designer": DESIGNER_WORKERS,
        "all": ALL_WORKERS,
    }[args.mode]

    if args.worker:
        workers = [w for w in workers if w.name.lower() == args.worker.lower()]
        if not workers:
            avail = ", ".join(w.name for w in ALL_WORKERS)
            print(f"Error: Worker '{args.worker}' not found.\n"
                  f"Available: {avail}", file=sys.stderr)
            return 1

    tagged = _tag_sections(_parse_sections(doc.lines), ALL_WORKERS)

    if args.verbose:
        matched = sum(1 for s in tagged if s.tags)
        print(f"Sections: {len(tagged)} total, {matched} matched keywords")

    generated: list[Path] = []
    for w in workers:
        pkg = _build_package(doc, w, tagged, args.max_lines)
        lc = pkg.count("\n") + 1
        if args.dry_run:
            print(f"[DRY-RUN] {w.mode}/{w.name}{PACKAGE_EXT} ({lc} lines)")
            continue
        generated.append(_write_package(pkg, w, args.output))
        if args.verbose:
            nsec = len([s for s in tagged if w.name in s.tags])
            print(f"  {w.name:<14} -> {w.mode}/{w.name}{PACKAGE_EXT} "
                  f"({lc} lines, {nsec} sections)")

    if not args.dry_run:
        print(f"\nGenerated {len(generated)} packages in {args.output.resolve()}/")
        r = verify_packages(args.output, args.max_lines)
        if not r["passed"]:
            for v in r["violations"]:
                print(f"  ! {v}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
