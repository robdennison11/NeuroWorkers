#!/usr/bin/env python3
"""
check_design_completeness.py

Validate that DESIGN-OUTPUT.md is complete — all functions have contracts,
all contracts have oracle cases, no placeholders, no TODOs, docstrings present,
sections non-empty, and cross-references resolve.

CLI:
    python check_design_completeness.py --design docs/output/DESIGN-OUTPUT.md
    python check_design_completeness.py --design docs/output/DESIGN-OUTPUT.md --strict

Exit: 0 = all checks passed, 1 = any check failed.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Constants & regex patterns
# ---------------------------------------------------------------------------
REPORT_FILENAME = "DESIGN-COMPLETENESS-REPORT.md"

PLACEHOLDER_RE_LIST = [
    re.compile(r"\bTODO\b", re.I),
    re.compile(r"\bFIXME\b", re.I),
    re.compile(r"\bplaceholder\b", re.I),
    re.compile(r"\bTBD\b", re.I),
    re.compile(r"\bXXX\b"),
]
SECTION_RE = re.compile(r"^#{1,6}\s+(.+)$", re.M)
FUNC_RE = re.compile(r"(?:def|function|fn)\s+`?([A-Za-z_]\w*)\s*\(", re.M | re.I)
SIG_RE = re.compile(r"(?:Signature|::)\s*[:=]?\s*(?:def|function|fn)?\s*([A-Za-z_]\w*)\s*\(", re.M | re.I)
CONTRACT_RE = re.compile(r"\b(Contract|Precondition|Postcondition|Invariant|Requires|Ensures|pre|post)\b", re.I)
ORACLE_RE = re.compile(r"\b(Oracle|Example|test case|assert|expected|returns|given|when|then)\b", re.I)
DOC_RE = re.compile(r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|##\s+Description\s*\n(.+?)(?=\n##|\Z)', re.I)
XREF_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
TYPE_RE = re.compile(r"\b(type|interface|struct|enum|class)\s+([A-Z]\w+)", re.I)


class Status(Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    WARN = "WARN"


@dataclass
class Finding:
    """A single validation finding with file:line evidence."""
    check: str
    status: Status
    message: str
    file: str = ""
    line: int = 0
    evidence: str = ""

    def to_md(self) -> str:
        loc = f"`{self.file}:{self.line}`" if self.file and self.line else ""
        ev = f"  > Evidence: `{self.evidence}`" if self.evidence else ""
        return f"- **{self.status.value}** — {self.message}\n  {loc}{ev}"


@dataclass
class CheckResult:
    """Result for a single check category."""
    name: str
    status: Status
    findings: List[Finding] = field(default_factory=list)


class DesignValidator:
    """Validates a DESIGN-OUTPUT.md file for structural completeness."""

    def __init__(self, design_path: Path, strict: bool = False) -> None:
        self.design_path = design_path
        self.strict = strict
        self.content: str = ""
        self.results: List[CheckResult] = []
        self.stats: Dict[str, int] = {}

    def _read(self) -> None:
        if not self.design_path.exists():
            raise FileNotFoundError(f"Design file not found: {self.design_path}")
        self.content = self.design_path.read_text(encoding="utf-8")

    def _line_no(self, pos: int) -> int:
        return self.content[:pos].count("\n") + 1

    def _func_blocks(self) -> List[Tuple[str, int, int]]:
        """Extract (name, start, end) for each function block."""
        blocks: List[Tuple[str, int, int]] = []
        for m in FUNC_RE.finditer(self.content):
            start = m.start()
            nxt = re.search(r"\n#{2}\s+", self.content[start + 1:])
            end = start + 1 + nxt.start() if nxt else len(self.content)
            blocks.append((m.group(1), start, end))
        return blocks

    def check_signatures(self) -> CheckResult:
        name = "Function Signatures"
        funcs = {m.group(1) for m in FUNC_RE.finditer(self.content)}
        sigs = {m.group(1) for m in SIG_RE.finditer(self.content)}
        findings: List[Finding] = []
        for fn in sorted(funcs):
            if fn not in sigs:
                m = re.search(rf"(?:def|function|fn)\s+{re.escape(fn)}\b", self.content, re.I)
                ln = self._line_no(m.start()) if m else 0
                findings.append(Finding(name, Status.FAIL, f"'{fn}' has no explicit signature block",
                                        str(self.design_path), ln))
        if not findings:
            findings.append(Finding(name, Status.PASS, f"All {len(funcs)} functions have signatures"))
        st = Status.FAIL if any(f.status == Status.FAIL for f in findings) else Status.PASS
        return CheckResult(name, st, findings)

    def check_contracts(self) -> CheckResult:
        name = "Function Contracts"
        findings: List[Finding] = []
        for fn, start, end in self._func_blocks():
            block = self.content[start:end]
            if not CONTRACT_RE.search(block):
                findings.append(Finding(name, Status.FAIL,
                    f"'{fn}' missing contract (pre/post conditions)", str(self.design_path), self._line_no(start)))
        if not findings:
            count = len(self._func_blocks())
            findings.append(Finding(name, Status.PASS, f"All {count} functions have contracts"))
            self.stats["functions_with_contracts"] = count
        return CheckResult(name, Status.FAIL if any(f.status == Status.FAIL for f in findings) else Status.PASS, findings)

    def check_oracles(self) -> CheckResult:
        name = "Oracle Cases"
        findings: List[Finding] = []
        for fn, start, end in self._func_blocks():
            block = self.content[start:end]
            if CONTRACT_RE.search(block):
                count = len(ORACLE_RE.findall(block))
                if count < 2:
                    findings.append(Finding(name, Status.FAIL,
                        f"'{fn}' has only {count} oracle case(s) (need >=2)",
                        str(self.design_path), self._line_no(start), f"oracles={count}"))
        if not findings:
            findings.append(Finding(name, Status.PASS, "All contracts have >=2 oracle cases"))
        return CheckResult(name, Status.FAIL if any(f.status == Status.FAIL for f in findings) else Status.PASS, findings)

    def check_placeholders(self) -> CheckResult:
        name = "No Placeholders"
        findings: List[Finding] = []
        for pat in PLACEHOLDER_RE_LIST:
            for m in pat.finditer(self.content):
                st = Status.FAIL if self.strict else Status.WARN
                findings.append(Finding(name, st, f"Found placeholder '{m.group(0)}'",
                                        str(self.design_path), self._line_no(m.start()), m.group(0)))
        if not findings:
            findings.append(Finding(name, Status.PASS, "No placeholder keywords found"))
        s = Status.FAIL if any(f.status in (Status.FAIL, Status.WARN) for f in findings) else Status.PASS
        return CheckResult(name, s, findings)

    def check_docstrings(self) -> CheckResult:
        name = "Function Docstrings"
        findings: List[Finding] = []
        for fn, start, end in self._func_blocks():
            if not DOC_RE.search(self.content[start:end]):
                findings.append(Finding(name, Status.FAIL,
                    f"'{fn}' missing docstring / description", str(self.design_path), self._line_no(start)))
        if not findings:
            count = len(self._func_blocks())
            findings.append(Finding(name, Status.PASS, f"All {count} functions have docstrings"))
        return CheckResult(name, Status.FAIL if any(f.status == Status.FAIL for f in findings) else Status.PASS, findings)

    def check_empty_sections(self) -> CheckResult:
        name = "No Empty Sections"
        findings: List[Finding] = []
        for m in SECTION_RE.finditer(self.content):
            title, start = m.group(1), m.end()
            nxt = SECTION_RE.search(self.content, start)
            end = nxt.start() if nxt else len(self.content)
            body = self.content[start:end].strip()
            if len(body) < 5:
                findings.append(Finding(name, Status.WARN,
                    f"Section '{title}' appears empty", str(self.design_path), self._line_no(m.start())))
        if not findings:
            findings.append(Finding(name, Status.PASS, "All sections contain content"))
        s = Status.FAIL if any(f.status == Status.FAIL for f in findings) else Status.PASS
        return CheckResult(name, s, findings)

    def check_cross_refs(self) -> CheckResult:
        name = "Cross-Reference Resolution"
        findings: List[Finding] = []
        base = self.design_path.parent
        for m in XREF_RE.finditer(self.content):
            label, target = m.group(1), m.group(2)
            if target.startswith(("http://", "https://")):
                continue
            if not (base / target).exists() and not Path(target).resolve().exists():
                findings.append(Finding(name, Status.FAIL,
                    f"Cross-ref '{target}' (label: '{label}') unresolved",
                    str(self.design_path), self._line_no(m.start()), f"[{label}]({target})"))
        if not findings:
            findings.append(Finding(name, Status.PASS, "All cross-references resolve"))
        return CheckResult(name, Status.FAIL if any(f.status == Status.FAIL for f in findings) else Status.PASS, findings)

    def check_type_definitions(self) -> CheckResult:
        name = "Type Definitions"
        findings: List[Finding] = []
        types_found = list(TYPE_RE.finditer(self.content))
        if not types_found:
            findings.append(Finding(name, Status.WARN, "No type/interface/struct definitions found"))
        else:
            type_names = {m.group(2) for m in types_found}
            findings.append(Finding(name, Status.PASS, f"Found {len(type_names)} type definitions: {', '.join(sorted(type_names))}"))
        s = Status.FAIL if any(f.status == Status.FAIL for f in findings) else Status.PASS
        return CheckResult(name, s, findings)

    def run(self) -> List[CheckResult]:
        self._read()
        checks = [
            self.check_signatures, self.check_contracts, self.check_oracles,
            self.check_placeholders, self.check_docstrings, self.check_empty_sections,
            self.check_cross_refs, self.check_type_definitions,
        ]
        for fn in checks:
            self.results.append(fn())
        return self.results

    @property
    def passed(self) -> bool:
        if self.strict:
            return all(r.status == Status.PASS for r in self.results)
        return not any(r.status == Status.FAIL for r in self.results)

    def write_report(self, out_dir: Path) -> Path:
        rp = out_dir / REPORT_FILENAME
        lines = [
            "# Design Completeness Report",
            "",
            f"**Design file:** `{self.design_path}`  ",
            f"**Strict mode:** {'Yes' if self.strict else 'No'}  ",
            f"**Overall:** {'PASS' if self.passed else 'FAIL'}",
            "",
        ]
        for result in self.results:
            emoji = "✅" if result.status == Status.PASS else "⚠️" if result.status == Status.WARN else "❌"
            lines.append(f"## {emoji} {result.name} — *{result.status.value}*")
            lines.append("")
            for f in result.findings:
                lines.append(f.to_md())
            lines.append("")
        passed = sum(1 for r in self.results if r.status == Status.PASS)
        warned = sum(1 for r in self.results if r.status == Status.WARN)
        failed = sum(1 for r in self.results if r.status == Status.FAIL)
        lines.append(f"**Summary:** {passed} passed, {warned} warned, {failed} failed / {len(self.results)} checks.\n")
        rp.write_text("\n".join(lines), encoding="utf-8")
        return rp


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="check_design_completeness.py",
        description="Validate DESIGN-OUTPUT.md for completeness.")
    p.add_argument("--design", required=True, type=Path, help="Path to DESIGN-OUTPUT.md")
    p.add_argument("--strict", action="store_true", help="Treat warnings as failures")
    p.add_argument("--out-dir", type=Path, default=None, help="Report output directory (default: same as design)")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    dp = args.design.resolve()
    od = (args.out_dir or dp.parent).resolve()
    od.mkdir(parents=True, exist_ok=True)
    v = DesignValidator(dp, strict=args.strict)
    try:
        v.run()
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    rp = v.write_report(od)
    print(f"Design completeness report written to: {rp}")
    print("RESULT: PASS — Design complete." if v.passed else "RESULT: FAIL — Gaps found. See report.")
    return 0 if v.passed else 1


if __name__ == "__main__":
    sys.exit(main())
