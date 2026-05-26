#!/usr/bin/env python3
"""
check_contract_coverage.py

Measure how well contracts cover edge cases and behavior in DESIGN-OUTPUT.md.

Metrics:
  1. Contract coverage       — % of functions with contracts (target: 100%)
  2. Oracle density          — avg oracle cases per contract (target: >=2)
  3. Edge case coverage      — % of common edge cases addressed (target: >=80%)
  4. Behavioral coverage     — % of functions with behavioral contracts
  5. Null safety             — % of functions that specify null behavior
  6. Error contract coverage — % of functions with error/exception contracts

CLI:
    python check_contract_coverage.py --design docs/output/DESIGN-OUTPUT.md
    python check_contract_coverage.py --design docs/output/DESIGN-OUTPUT.md --threshold 0.8

Exit: 0 = all metrics meet thresholds, 1 = some metrics below threshold.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPORT_FILENAME = "CONTRACT-COVERAGE-REPORT.md"

FUNC_RE = re.compile(r"(?:def|function|fn)\s+`?([A-Za-z_]\w*)\s*\(", re.M | re.I)
CONTRACT_RE = re.compile(r"\b(Contract|Precondition|Postcondition|Invariant|Requires|Ensures)\b", re.I)
ORACLE_RE = re.compile(r"\b(Oracle|Example|Test case|Given|When|Then|Assert|Expect|Returns)\b", re.I)

EDGE_CASES = ["empty", "null", "none", "zero", "boundary", "overflow", "underflow",
              "negative", "maximum", "minimum", "edge", "corner", "invalid", "malformed",
              "whitespace", "duplicate", "timeout", "race", "concurrent"]
EDGE_RE = re.compile(r"\b(" + "|".join(EDGE_CASES) + r")\b", re.I)

BEHAVIORAL = ["behavior", "state", "side effect", "mutates", "modifies", "transitions",
              "emits", "triggers", "notifies", "async", "callback", "event", "sequence", "order"]
BEHAVIORAL_RE = re.compile(r"\b(" + "|".join(BEHAVIORAL) + r")\b", re.I)

NULL_RE = re.compile(r"\b(null|none|nil|undefined|optional|nullable)\b", re.I)
ERROR_RE = re.compile(r"\b(raise|throw|error|exception|fail|reject|abort|panic)\b", re.I)


@dataclass
class FunctionRecord:
    """Coverage data for a single function."""
    name: str
    line: int
    has_contract: bool = False
    oracle_count: int = 0
    has_edge_case: bool = False
    has_behavioral: bool = False
    has_null_safety: bool = False
    has_error_contract: bool = False

    @property
    def coverage_score(self) -> float:
        """Compute a composite coverage score 0-100 for this function."""
        score = 0.0
        if self.has_contract:
            score += 40.0
        score += min(self.oracle_count * 10, 20.0)
        if self.has_edge_case:
            score += 10.0
        if self.has_behavioral:
            score += 10.0
        if self.has_null_safety:
            score += 10.0
        if self.has_error_contract:
            score += 10.0
        return score


@dataclass
class Metric:
    """A computed metric with target and actual value."""
    name: str
    actual: float
    target: float
    unit: str = "%"
    passed: bool = False
    details: str = ""


class DesignParser:
    """Parse DESIGN-OUTPUT.md and extract function records."""

    def __init__(self, design_path: Path) -> None:
        self.design_path = design_path
        self.content = ""

    def _line_no(self, pos: int) -> int:
        return self.content[:pos].count("\n") + 1

    def _blocks(self) -> List[Tuple[str, int, int]]:
        """Extract (name, start, end) for each function block."""
        blocks: List[Tuple[str, int, int]] = []
        for m in FUNC_RE.finditer(self.content):
            start = m.start()
            nxt = re.search(r"\n#{2}\s+", self.content[start + 1:])
            end = start + 1 + nxt.start() if nxt else len(self.content)
            blocks.append((m.group(1), start, end))
        return blocks

    def parse(self) -> List[FunctionRecord]:
        if not self.design_path.exists():
            raise FileNotFoundError(f"Design file not found: {self.design_path}")
        self.content = self.design_path.read_text(encoding="utf-8")
        records: List[FunctionRecord] = []
        for name, start, end in self._blocks():
            block = self.content[start:end]
            rec = FunctionRecord(name=name, line=self._line_no(start))
            rec.has_contract = bool(CONTRACT_RE.search(block))
            rec.oracle_count = len(ORACLE_RE.findall(block))
            rec.has_edge_case = bool(EDGE_RE.search(block))
            rec.has_behavioral = bool(BEHAVIORAL_RE.search(block))
            rec.has_null_safety = bool(NULL_RE.search(block))
            rec.has_error_contract = bool(ERROR_RE.search(block))
            records.append(rec)
        return records


class CoverageCalculator:
    """Compute coverage metrics from parsed function records."""

    def __init__(self, records: List[FunctionRecord], threshold: float = 0.8) -> None:
        self.records = records
        self.threshold = threshold
        self.metrics: List[Metric] = []
        self.gaps: List[str] = []

    def _add(self, name: str, actual: float, target: float, unit: str, passed: bool, details: str) -> None:
        self.metrics.append(Metric(name, actual, target, unit, passed, details))

    def calculate(self) -> Tuple[List[Metric], List[str]]:
        total = len(self.records)
        if total == 0:
            self._add("Contract Coverage", 0.0, 100.0, "%", False, "No functions found in design document")
            self._add("Oracle Density", 0.0, 2.0, "count", False, "No contracts to measure")
            self._add("Edge Case Coverage", 0.0, self.threshold * 100, "%", False, "No functions")
            self._add("Behavioral Coverage", 0.0, 60.0, "%", False, "No functions")
            self._add("Null Safety", 0.0, 70.0, "%", False, "No functions")
            self._add("Error Contract Coverage", 0.0, 50.0, "%", False, "No functions")
            return self.metrics, self.gaps

        # 1. Contract coverage
        wc = sum(1 for r in self.records if r.has_contract)
        cp = wc / total * 100
        self._add("Contract Coverage", round(cp, 1), 100.0, "%", cp >= 100.0, f"{wc}/{total} functions have contracts")
        if cp < 100.0:
            missing = [r.name for r in self.records if not r.has_contract]
            self.gaps.append(f"Missing contracts ({len(missing)}): {', '.join(missing[:10])}{'...' if len(missing) > 10 else ''}")

        # 2. Oracle density
        rc = [r for r in self.records if r.has_contract]
        avg = sum(r.oracle_count for r in rc) / len(rc) if rc else 0.0
        self._add("Oracle Density", round(avg, 2), 2.0, "count", avg >= 2.0, f"Avg {avg:.2f} oracle cases per contract")
        if avg < 2.0:
            low = [r.name for r in rc if r.oracle_count < 2]
            self.gaps.append(f"Low oracle density ({len(low)}): {', '.join(low[:10])}{'...' if len(low) > 10 else ''}")

        # 3. Edge case coverage
        we = sum(1 for r in self.records if r.has_edge_case)
        ep = we / total * 100
        te = self.threshold * 100
        self._add("Edge Case Coverage", round(ep, 1), te, "%", ep >= te, f"{we}/{total} functions handle edge cases")
        if ep < te:
            missing = [r.name for r in self.records if not r.has_edge_case]
            self.gaps.append(f"Edge case gaps ({len(missing)}): {', '.join(missing[:10])}{'...' if len(missing) > 10 else ''}")

        # 4. Behavioral coverage
        wb = sum(1 for r in self.records if r.has_behavioral)
        bp = wb / total * 100
        self._add("Behavioral Coverage", round(bp, 1), 60.0, "%", bp >= 60.0, f"{wb}/{total} functions have behavioral contracts")

        # 5. Null safety
        wn = sum(1 for r in self.records if r.has_null_safety)
        np = wn / total * 100
        self._add("Null Safety", round(np, 1), 70.0, "%", np >= 70.0, f"{wn}/{total} functions specify null behavior")
        if np < 70.0:
            missing = [r.name for r in self.records if not r.has_null_safety]
            self.gaps.append(f"Null safety gaps ({len(missing)}): {', '.join(missing[:10])}{'...' if len(missing) > 10 else ''}")

        # 6. Error contract coverage
        wer = sum(1 for r in self.records if r.has_error_contract)
        erp = wer / total * 100
        self._add("Error Contract Coverage", round(erp, 1), 50.0, "%", erp >= 50.0, f"{wer}/{total} functions have error contracts")

        return self.metrics, self.gaps


class ReportGenerator:
    """Generate CONTRACT-COVERAGE-REPORT.md."""

    def __init__(self, design_path: Path, total: int, functions: List[FunctionRecord],
                 metrics: List[Metric], gaps: List[str]) -> None:
        self.design_path = design_path
        self.total = total
        self.functions = functions
        self.metrics = metrics
        self.gaps = gaps

    def generate(self, out_dir: Path) -> Path:
        rp = out_dir / REPORT_FILENAME
        passed = all(m.passed for m in self.metrics)
        avg_score = sum(r.coverage_score for r in self.functions) / len(self.functions) if self.functions else 0.0
        lines = [
            "# Contract Coverage Report",
            "",
            f"**Design file:** `{self.design_path}`  ",
            f"**Total functions:** {self.total}  ",
            f"**Avg coverage score:** {avg_score:.1f}/100  ",
            f"**Overall:** {'PASS' if passed else 'FAIL'}",
            "",
            "## Coverage Metrics",
            "| # | Metric | Actual | Target | Unit | Status |",
            "|---|--------|--------|--------|------|--------|",
        ]
        for i, m in enumerate(self.metrics, 1):
            em = "✅" if m.passed else "❌"
            lines.append(f"| {i} | {m.name} | {m.actual} | {m.target} | {m.unit} | {em} {m.passed and 'PASS' or 'FAIL'} |")
        lines.extend(["", "## Metric Details", ""])
        for m in self.metrics:
            lines.extend([
                f"### {m.name}",
                f"- **Actual:** {m.actual} {m.unit}",
                f"- **Target:** {m.target} {m.unit}",
                f"- **Status:** {m.passed and 'PASS' or 'FAIL'}",
                f"- **Details:** {m.details}",
                "",
            ])
        lines.extend(["## Identified Gaps", ""])
        if self.gaps:
            for g in self.gaps:
                lines.append(f"- {g}")
        else:
            lines.append("*No significant gaps found.*")
        lines.extend(["", "## Per-Function Breakdown",
                      "| Function | Line | Contract | Oracles | Edge | Behavioral | Null | Error | Score |",
                      "|----------|------|----------|---------|------|------------|------|-------|-------|"])
        for r in self.functions:
            lines.append(
                f"| `{r.name}` | {r.line} | {'Y' if r.has_contract else 'N'} | {r.oracle_count} | "
                f"{'Y' if r.has_edge_case else 'N'} | {'Y' if r.has_behavioral else 'N'} | "
                f"{'Y' if r.has_null_safety else 'N'} | {'Y' if r.has_error_contract else 'N'} | "
                f"{r.coverage_score:.0f} |")
        rp.write_text("\n".join(lines), encoding="utf-8")
        return rp


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="check_contract_coverage.py",
        description="Measure contract coverage metrics for DESIGN-OUTPUT.md.")
    p.add_argument("--design", required=True, type=Path, help="Path to DESIGN-OUTPUT.md")
    p.add_argument("--threshold", type=float, default=0.8, help="Edge-case threshold 0.0–1.0 (default: 0.8)")
    p.add_argument("--out-dir", type=Path, default=None, help="Report output directory")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    dp = args.design.resolve()
    od = (args.out_dir or dp.parent).resolve()
    od.mkdir(parents=True, exist_ok=True)
    try:
        records = DesignParser(dp).parse()
        metrics, gaps = CoverageCalculator(records, threshold=args.threshold).calculate()
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    gen = ReportGenerator(dp, len(records), records, metrics, gaps)
    rp = gen.generate(od)
    print(f"Contract coverage report: {rp}")
    print(f"  Functions: {len(records)}")
    for m in metrics:
        print(f"  {'✅' if m.passed else '❌'} {m.name}: {m.actual} {m.unit} (target {m.target})")
    passed = all(m.passed for m in metrics)
    print("RESULT: PASS — All thresholds met." if passed else "RESULT: FAIL — See report for gaps.")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
