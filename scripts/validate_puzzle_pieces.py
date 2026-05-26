#!/usr/bin/env python3
"""
validate_puzzle_pieces.py

Verify that all packets satisfy the 5 puzzle-piece design rules:
  1. Self-Contained Interior — packet doesn't depend on undefined external functions
  2. Clean Edges            — all imports/exports are explicitly declared
  3. No Circular Dependencies — dependency graph has no cycles
  4. Snap Fit               — every import has a matching export from source packet
  5. Picture Check          — all packets together implement 100% of Blueprint.md

CLI:
    python validate_puzzle_pieces.py --packets-dir packets/ --design docs/output/
    python validate_puzzle_pieces.py --packet WP-040 --design docs/output/

Exit: 0 = all rules passed, 1 = any rule failed.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

REPORT_FILENAME = "PUZZLE-PIECE-VALIDATION-REPORT.md"

IMPORT_RE = re.compile(r"(?:^|\n)\s*(?:import|require|use|from)\s+['\"]?([A-Za-z_]\w*)['\"]?", re.I)
EXPORT_RE = re.compile(r"(?:^|\n)\s*(?:export|public|provide)\s+(?:const|let|var|def|class|function)?\s*([A-Za-z_]\w*)", re.I | re.M)
FUNC_DEF_RE = re.compile(r"(?:^|\n)\s*(?:def|function|fn|class)\s+([A-Za-z_]\w*)", re.I)
PACKET_ID_RE = re.compile(r"(?:^|\n)\s*(?:Packet|packet|ID|id)[:\s#]+([A-Z]{2,4}-\d{3,4})", re.I)
BP_FUNC_RE = re.compile(r"(?:^|\n)\s*[-*]\s*(?:`)?(?:def\s+)?([A-Za-z_]\w*)", re.I)
SECTION_RE = re.compile(r"^#{1,6}\s+(.+)$", re.M)


class Status(Enum):
    PASS = "PASS"
    FAIL = "FAIL"


@dataclass
class Finding:
    """A single puzzle-piece validation finding."""
    rule: str
    status: Status
    message: str
    packet: str = ""
    evidence: str = ""

    def to_md(self) -> str:
        pkt = f" (`{self.packet}`)" if self.packet else ""
        ev = f" > `{self.evidence}`" if self.evidence else ""
        return f"- **{self.status.value}** — {self.message}{pkt}{ev}"


@dataclass
class RuleResult:
    """Result for one puzzle-piece rule."""
    name: str
    status: Status
    findings: List[Finding] = field(default_factory=list)


@dataclass
class Packet:
    """Represents a parsed design packet."""
    packet_id: str
    path: Path
    imports: Set[str] = field(default_factory=set)
    exports: Set[str] = field(default_factory=set)
    functions: Set[str] = field(default_factory=set)


def parse_packets(packets_dir: Path) -> Dict[str, Packet]:
    """Parse all .md packet files in the given directory."""
    if not packets_dir.exists():
        raise FileNotFoundError(f"Packets directory not found: {packets_dir}")
    packets: Dict[str, Packet] = {}
    md_files = list(packets_dir.rglob("*.md")) or [f for f in packets_dir.iterdir() if f.suffix == ".md"]
    for fpath in md_files:
        content = fpath.read_text(encoding="utf-8")
        m = PACKET_ID_RE.search(content)
        pid = m.group(1) if m else fpath.stem
        pkt = Packet(packet_id=pid, path=fpath)
        for im in IMPORT_RE.finditer(content):
            pkt.imports.add(im.group(1).strip())
        for em in EXPORT_RE.finditer(content):
            pkt.exports.add(em.group(1).strip())
        for fm in FUNC_DEF_RE.finditer(content):
            pkt.functions.add(fm.group(1))
        packets[pid] = pkt
    return packets


def parse_blueprint(design_dir: Path) -> Set[str]:
    """Parse Blueprint.md to extract required function names."""
    for name in ("Blueprint.md", "BLUEPRINT.md", "blueprint.md"):
        bp = design_dir / name
        if bp.exists():
            content = bp.read_text(encoding="utf-8")
            return {m.group(1) for m in BP_FUNC_RE.finditer(content) if m.group(1)}
    raise FileNotFoundError(f"Blueprint.md not found in {design_dir}")


class DependencyGraph:
    """Build and analyze inter-packet dependencies using Tarjan SCC."""

    def __init__(self, packets: Dict[str, Packet]) -> None:
        self.packets = packets
        self.edges: Dict[str, Set[str]] = defaultdict(set)
        self._build()

    def _resolve(self, imp: str) -> Optional[str]:
        """Map an import string to a known packet ID."""
        if imp in self.packets:
            return imp
        for pid in self.packets:
            if pid.lower() == imp.lower() or imp.endswith(pid):
                return pid
        stem = Path(imp).stem
        if stem in self.packets:
            return stem
        for pid in self.packets:
            if pid.lower() == stem.lower():
                return pid
        return None

    def _build(self) -> None:
        for pid, pkt in self.packets.items():
            for imp in pkt.imports:
                target = self._resolve(imp)
                if target and target != pid:
                    self.edges[pid].add(target)

    def cycles(self) -> List[List[str]]:
        """Return all cycle-containing strongly-connected components."""
        index_counter = [0]
        stack: List[str] = []
        lowlinks: Dict[str, int] = {}
        idx: Dict[str, int] = {}
        on_stack: Dict[str, bool] = {}
        sccs: List[List[str]] = []

        def strongconnect(v: str) -> None:
            idx[v] = lowlinks[v] = index_counter[0]
            index_counter[0] += 1
            stack.append(v)
            on_stack[v] = True
            for w in self.edges.get(v, set()):
                if w not in self.packets:
                    continue
                if w not in idx:
                    strongconnect(w)
                    lowlinks[v] = min(lowlinks[v], lowlinks[w])
                elif on_stack.get(w):
                    lowlinks[v] = min(lowlinks[v], idx[w])
            if lowlinks[v] == idx[v]:
                scc: List[str] = []
                while True:
                    w = stack.pop()
                    on_stack[w] = False
                    scc.append(w)
                    if w == v:
                        break
                if len(scc) > 1 or (len(scc) == 1 and scc[0] in self.edges.get(scc[0], set())):
                    sccs.append(scc)

        for v in self.packets:
            if v not in idx:
                strongconnect(v)
        return sccs


class PuzzleValidator:
    """Validates all 5 puzzle-piece design rules."""

    def __init__(self, packets: Dict[str, Packet], graph: DependencyGraph,
                 blueprint_funcs: Set[str], single: Optional[str] = None) -> None:
        self.packets = packets
        self.graph = graph
        self.blueprint_funcs = blueprint_funcs
        self.single = single
        self.results: List[RuleResult] = []

    def _check(self, pid: str) -> bool:
        return self.single is None or pid == self.single

    def r1_self_contained(self) -> RuleResult:
        name = "R1: Self-Contained Interior"
        findings: List[Finding] = []
        for pid, pkt in self.packets.items():
            if not self._check(pid):
                continue
            content = pkt.path.read_text(encoding="utf-8")
            all_calls = {m.group(1) for m in FUNC_DEF_RE.finditer(content)}
            undefined = {c for c in all_calls if c not in pkt.functions and c not in pkt.imports}
            if undefined:
                findings.append(Finding(name, Status.FAIL,
                    f"Packet '{pid}' depends on undefined: {', '.join(sorted(undefined))}", pid, ", ".join(sorted(undefined))))
        return RuleResult(name, Status.PASS if not findings else Status.FAIL,
                         findings or [Finding(name, Status.PASS, "All packets are self-contained")])

    def r2_clean_edges(self) -> RuleResult:
        name = "R2: Clean Edges"
        findings: List[Finding] = []
        for pid, pkt in self.packets.items():
            if not self._check(pid):
                continue
            content = pkt.path.read_text(encoding="utf-8")
            has_imp = bool(re.search(r"#{1,4}\s+(Imports|Dependencies)", content, re.I))
            has_exp = bool(re.search(r"#{1,4}\s+(Exports|Provides|Public API)", content, re.I))
            if pkt.imports and not has_imp:
                findings.append(Finding(name, Status.FAIL,
                    f"Packet '{pid}' has imports but no Imports section", pid))
            if pkt.exports and not has_exp:
                findings.append(Finding(name, Status.FAIL,
                    f"Packet '{pid}' has exports but no Exports section", pid))
        return RuleResult(name, Status.PASS if not findings else Status.FAIL,
                         findings or [Finding(name, Status.PASS, "All packets have clean edges")])

    def r3_no_cycles(self) -> RuleResult:
        name = "R3: No Circular Dependencies"
        findings: List[Finding] = []
        for scc in self.graph.cycles():
            cycle_str = " -> ".join(scc) + " -> " + scc[0]
            findings.append(Finding(name, Status.FAIL,
                f"Circular dependency detected: {cycle_str}", evidence=cycle_str))
        return RuleResult(name, Status.PASS if not findings else Status.FAIL,
                         findings or [Finding(name, Status.PASS, "Dependency graph is acyclic")])

    def r4_snap_fit(self) -> RuleResult:
        name = "R4: Snap Fit"
        findings: List[Finding] = []
        for pid, pkt in self.packets.items():
            if not self._check(pid):
                continue
            for imp in pkt.imports:
                target = self.graph._resolve(imp)
                if target is None:
                    findings.append(Finding(name, Status.FAIL,
                        f"Packet '{pid}' imports '{imp}' from unknown packet", pid, imp))
                    continue
                tpkt = self.packets.get(target)
                if tpkt and imp not in tpkt.exports and imp != target and target not in imp:
                    findings.append(Finding(name, Status.FAIL,
                        f"'{pid}' imports '{imp}' but '{target}' doesn't export it", pid, imp))
        return RuleResult(name, Status.PASS if not findings else Status.FAIL,
                         findings or [Finding(name, Status.PASS, "All imports snap-fit to exports")])

    def r5_picture_check(self) -> RuleResult:
        name = "R5: Picture Check"
        findings: List[Finding] = []
        all_exp = set()
        for pkt in self.packets.values():
            all_exp.update(pkt.exports)
            all_exp.update(pkt.functions)
        if self.blueprint_funcs:
            missing = self.blueprint_funcs - all_exp
            if missing:
                findings.append(Finding(name, Status.FAIL,
                    f"Blueprint functions not implemented: {', '.join(sorted(missing))}",
                    evidence=", ".join(sorted(missing))))
            covered = self.blueprint_funcs & all_exp
            if self.blueprint_funcs:
                pct = len(covered) / len(self.blueprint_funcs) * 100
                if pct < 100:
                    findings.append(Finding(name, Status.FAIL,
                        f"Blueprint coverage is {pct:.1f}% (target: 100%)",
                        evidence=f"{len(covered)}/{len(self.blueprint_funcs)}"))
        return RuleResult(name, Status.PASS if not findings else Status.FAIL,
                         findings or [Finding(name, Status.PASS, "100% blueprint coverage achieved")])

    def run(self) -> List[RuleResult]:
        for fn in [self.r1_self_contained, self.r2_clean_edges, self.r3_no_cycles,
                   self.r4_snap_fit, self.r5_picture_check]:
            self.results.append(fn())
        return self.results

    @property
    def passed(self) -> bool:
        return not any(r.status == Status.FAIL for r in self.results)

    def write_report(self, out_dir: Path) -> Path:
        rp = out_dir / REPORT_FILENAME
        lines = [
            "# Puzzle-Piece Validation Report",
            "",
            f"**Packets checked:** {len(self.packets)}  ",
            f"**Single packet mode:** {self.single or 'None'}  ",
            f"**Overall:** {'PASS' if self.passed else 'FAIL'}",
            "",
        ]
        for result in self.results:
            emoji = "✅" if result.status == Status.PASS else "❌"
            lines.append(f"## {emoji} {result.name} — *{result.status.value}*")
            lines.append("")
            for f in result.findings:
                lines.append(f.to_md())
            lines.append("")
        lines.append("## Summary\n| Rule | Status | Findings |\n|------|--------|----------|")
        for r in self.results:
            lines.append(f"| {r.name} | {r.status.value} | {len(r.findings)} |")
        rp.write_text("\n".join(lines), encoding="utf-8")
        return rp


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="validate_puzzle_pieces.py",
        description="Validate puzzle-piece design rules for all packets.")
    p.add_argument("--packets-dir", required=True, type=Path, help="Directory with packet .md files")
    p.add_argument("--design", required=True, type=Path, help="Directory with Blueprint.md")
    p.add_argument("--packet", default=None, help="Validate single packet ID (e.g., WP-040)")
    p.add_argument("--out-dir", type=Path, default=None, help="Report output directory")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    pd = args.packets_dir.resolve()
    dd = args.design.resolve()
    od = (args.out_dir or Path.cwd()).resolve()
    od.mkdir(parents=True, exist_ok=True)
    try:
        packets = parse_packets(pd)
        if not packets:
            print(f"WARNING: No packets found in {pd}", file=sys.stderr)
        bp_funcs = parse_blueprint(dd)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    graph = DependencyGraph(packets)
    validator = PuzzleValidator(packets, graph, bp_funcs, args.packet)
    validator.run()
    rp = validator.write_report(od)
    print(f"Puzzle-piece validation report: {rp}")
    print("RESULT: PASS — All rules OK." if validator.passed else "RESULT: FAIL — Violations found. See report.")
    return 0 if validator.passed else 1


if __name__ == "__main__":
    sys.exit(main())
