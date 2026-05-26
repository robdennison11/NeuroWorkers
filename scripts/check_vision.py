#!/usr/bin/env python3
"""check_vision.py -- Vision completeness scanner

Scans code for markers of incomplete implementation:
- TODO, FIXME, XXX, HACK comments
- "not yet implemented", "future work", "placeholder"
- pass statements in non-abstract methods
- Functions with no body
- Missing docstrings on public functions

Usage: python check_vision.py --path core/neura_os/ [--packet WP-040] [--output report.md]
Output: PASS or FAIL with completeness score and specific gaps

The completeness score (0-100):
  90-100: Complete -- no markers of incompletion
  70-89:  Mostly complete -- minor TODOs only
  50-69:  Incomplete -- FIXMEs or NotImplementedError found
  30-49:  Significantly incomplete -- multiple placeholders
  0-29:   Critically incomplete -- pervasive stubs and TODOs

Exit codes:
  0 = Score >= 70 (mostly complete)
  1 = Score < 70 (significant gaps)
  2 = Error
"""

import ast
import os
import re
import sys
import argparse
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional, Set, Tuple
from datetime import datetime


@dataclass
class VisionFinding:
    """A single vision completeness finding."""
    file: str
    line: int
    pattern: str  # "TODO", "FIXME", "future_work", "not_implemented",
                  # "pass_body", "no_docstring", "placeholder_constant",
                  # "hack_comment", "xxx_comment"
    severity: str  # "CRITICAL", "WARNING", "INFO"
    evidence: str  # The actual line or description
    suggestion: str = ""


# ---------------------------------------------------------------------------
# Pattern definitions
# ---------------------------------------------------------------------------

# Regex patterns for incomplete markers
COMMENT_PATTERNS = [
    (r'#\s*TODO\b', 'TODO', 'WARNING', 'Complete before marking DONE'),
    (r'#\s*FIXME\b', 'FIXME', 'CRITICAL', 'Must be fixed before DONE'),
    (r'#\s*XXX\b', 'XXX_COMMENT', 'WARNING', 'Review and resolve'),
    (r'#\s*HACK\b', 'HACK_COMMENT', 'WARNING', 'Replace with proper implementation'),
    (r'(?i)not\s+yet\s+implemented', 'not_implemented', 'CRITICAL',
     'Implement or document as honest gap'),
    (r'(?i)future\s+work', 'future_work', 'WARNING',
     'Implement or document as honest gap'),
    (r'(?i)future\s+implementation', 'future_work', 'WARNING',
     'Implement or document as honest gap'),
    (r'(?i)placeholder', 'placeholder', 'CRITICAL',
     'Replace with proper logic'),
    (r'(?i)coming\s+soon', 'future_work', 'WARNING',
     'Implement or remove the claim'),
    (r'(?i)implement\s+me', 'not_implemented', 'CRITICAL',
     'Implement the function'),
]


# ---------------------------------------------------------------------------
# AST analysis helpers
# ---------------------------------------------------------------------------

def is_abstract_method(node) -> bool:
    """Check if a function/method is abstract (decorated with @abstractmethod)."""
    for decorator in node.decorator_list:
        if isinstance(decorator, ast.Name) and decorator.id == 'abstractmethod':
            return True
        if isinstance(decorator, ast.Attribute) and decorator.attr == 'abstractmethod':
            return True
    return False


def has_docstring(node) -> bool:
    """Check if a function has a docstring."""
    if not node.body:
        return False
    first = node.body[0]
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) \
       and isinstance(first.value.value, str) and first.value.value.strip():
        return True
    return False


def is_public_function(node) -> bool:
    """Check if function is public (doesn't start with _)."""
    return not node.name.startswith('_')


def is_empty_pass_body(body: List[ast.stmt]) -> bool:
    """Check if body is just docstring + pass."""
    real_body = body[:]
    # Strip docstring
    if real_body and isinstance(real_body[0], ast.Expr) \
       and isinstance(real_body[0].value, ast.Constant) \
       and isinstance(real_body[0].value.value, str):
        real_body = real_body[1:]
    if not real_body:
        return True
    if len(real_body) == 1 and isinstance(real_body[0], ast.Pass):
        return True
    return False


def is_placeholder_return(body: List[ast.stmt]) -> Tuple[bool, str]:
    """Check for placeholder return values."""
    real_body = body[:]
    if real_body and isinstance(real_body[0], ast.Expr) \
       and isinstance(real_body[0].value, ast.Constant) \
       and isinstance(real_body[0].value.value, str):
        real_body = real_body[1:]
    if len(real_body) == 1 and isinstance(real_body[0], ast.Return):
        val = real_body[0].value
        if isinstance(val, ast.Constant):
            if val.value is None:
                return True, "returns None (placeholder)"
            if val.value == 0:
                return True, "returns 0 (placeholder)"
            if val.value == "":
                return True, 'returns "" (placeholder)'
            if val.value == []:
                return True, "returns [] (placeholder)"
            if val.value == {}:
                return True, "returns {} (placeholder)"
    return False, ""


def has_raise_not_implemented(body: List[ast.stmt]) -> bool:
    """Check for raise NotImplementedError."""
    for node in ast.walk(ast.Module(body=body, type_ignores=[])):
        if isinstance(node, ast.Raise):
            if isinstance(node.exc, ast.Call):
                func = node.exc.func
                if isinstance(func, ast.Name) and 'NotImplemented' in func.id:
                    return True
            elif isinstance(node.exc, ast.Name) and 'NotImplemented' in node.exc.id:
                return True
    return False


# ---------------------------------------------------------------------------
# File analysis
# ---------------------------------------------------------------------------

def scan_comments(filepath: str, lines: List[str]) -> List[VisionFinding]:
    """Scan file lines for incomplete markers in comments."""
    findings = []
    for line_num, line in enumerate(lines, 1):
        # Skip test files for TODOs (TODOs allowed in tests)
        is_test_file = 'test' in filepath.lower()
        for regex, pattern_name, severity, suggestion in COMMENT_PATTERNS:
            # In test files, only flag CRITICAL patterns
            if is_test_file and severity != 'CRITICAL':
                if pattern_name in ('TODO',):
                    continue
            if re.search(regex, line):
                findings.append(VisionFinding(
                    file=filepath,
                    line=line_num,
                    pattern=pattern_name,
                    severity=severity,
                    evidence=line.strip(),
                    suggestion=suggestion
                ))
                break  # One finding per line
    return findings


def analyze_functions(filepath: str, tree: ast.AST) -> List[VisionFinding]:
    """Analyze function definitions for completeness issues."""
    findings = []

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        # Skip private functions and tests
        if not is_public_function(node):
            continue
        if node.name.startswith('test_'):
            continue

        # Check 1: No docstring on public function
        if not has_docstring(node):
            findings.append(VisionFinding(
                file=filepath,
                line=node.lineno,
                pattern="no_docstring",
                severity="INFO",
                evidence=f"Public function '{node.name}' has no docstring",
                suggestion="Add a docstring describing the function's behavior"
            ))

        # Skip abstract methods (pass is expected)
        if is_abstract_method(node):
            continue

        # Check 2: pass-only body
        if is_empty_pass_body(node.body):
            findings.append(VisionFinding(
                file=filepath,
                line=node.lineno,
                pattern="pass_body",
                severity="CRITICAL",
                evidence=f"Function '{node.name}' has pass-only body (non-abstract)",
                suggestion="Implement the function or mark as abstract"
            ))

        # Check 3: raise NotImplementedError
        if has_raise_not_implemented(node.body):
            findings.append(VisionFinding(
                file=filepath,
                line=node.lineno,
                pattern="not_implemented",
                severity="CRITICAL",
                evidence=f"Function '{node.name}' raises NotImplementedError",
                suggestion="Implement the function or remove the claim"
            ))

        # Check 4: Placeholder return values
        is_placeholder, reason = is_placeholder_return(node.body)
        if is_placeholder:
            findings.append(VisionFinding(
                file=filepath,
                line=node.lineno,
                pattern="placeholder_constant",
                severity="WARNING",
                evidence=f"Function '{node.name}' {reason}",
                suggestion="Replace with proper logic"
            ))

    return findings


def analyze_file(filepath: str) -> List[VisionFinding]:
    """Analyze a single Python file."""
    findings = []

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            source = f.read()
            lines = source.splitlines()
        tree = ast.parse(source)
    except (SyntaxError, UnicodeDecodeError) as e:
        findings.append(VisionFinding(
            file=filepath,
            line=1,
            pattern="parse_error",
            severity="WARNING",
            evidence=f"Could not parse file: {e}",
            suggestion="Check for syntax errors"
        ))
        return findings

    # Scan comments
    findings.extend(scan_comments(filepath, lines))

    # Analyze functions
    findings.extend(analyze_functions(filepath, tree))

    return findings


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def calculate_completeness_score(findings: List[VisionFinding],
                                  files_scanned: int,
                                  functions_found: int) -> int:
    """Calculate a 0-100 completeness score."""
    if files_scanned == 0:
        return 0

    critical = len([f for f in findings if f.severity == "CRITICAL"])
    warnings = len([f for f in findings if f.severity == "WARNING"])
    infos = len([f for f in findings if f.severity == "INFO"])

    # Start at 100, deduct based on findings
    score = 100

    # CRITICAL: -15 each (cap at -60)
    score -= min(critical * 15, 60)

    # WARNING: -5 each (cap at -25)
    score -= min(warnings * 5, 25)

    # INFO: -1 each (cap at -10)
    score -= min(infos * 1, 10)

    # Per-file penalty for density
    if files_scanned > 0:
        avg_findings = len(findings) / files_scanned
        if avg_findings > 5:
            score -= 10
        elif avg_findings > 2:
            score -= 5

    return max(0, min(100, score))


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def generate_report(findings: List[VisionFinding], output_path: str,
                    packet_id: Optional[str] = None,
                    files_scanned: int = 0,
                    functions_found: int = 0) -> dict:
    """Generate markdown report."""
    critical = [f for f in findings if f.severity == "CRITICAL"]
    warnings = [f for f in findings if f.severity == "WARNING"]
    infos = [f for f in findings if f.severity == "INFO"]

    score = calculate_completeness_score(findings, files_scanned, functions_found)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("# VISION COMPLETENESS SCAN REPORT\n\n")
        if packet_id:
            f.write(f"**Packet:** {packet_id}\n")
        f.write(f"**Generated:** {datetime.now().isoformat()}\n")
        f.write(f"**Files scanned:** {files_scanned}\n")
        f.write(f"**Functions analyzed:** {functions_found}\n")
        f.write(f"**Findings:** {len(findings)} total\n")
        f.write(f"**Completeness score:** {score}/100\n\n")

        # Score interpretation
        if score >= 90:
            f.write("**Rating: COMPLETE** -- No significant markers of incompletion\n\n")
        elif score >= 70:
            f.write("**Rating: MOSTLY COMPLETE** -- Minor TODOs only\n\n")
        elif score >= 50:
            f.write("**Rating: INCOMPLETE** -- FIXMEs or NotImplementedError found\n\n")
        elif score >= 30:
            f.write("**Rating: SIGNIFICANTLY INCOMPLETE** -- Multiple placeholders\n\n")
        else:
            f.write("**Rating: CRITICALLY INCOMPLETE** -- Pervasive stubs and TODOs\n\n")

        # CRITICAL
        if critical:
            f.write("## CRITICAL (Must Fix Before DONE)\n\n")
            for finding in critical:
                f.write(f"### `{finding.file}:{finding.line}`\n")
                f.write(f"- **Pattern:** `{finding.pattern}`\n")
                f.write(f"- **Evidence:** `{finding.evidence}`\n")
                if finding.suggestion:
                    f.write(f"- **Action:** {finding.suggestion}\n")
                f.write("\n")

        # WARNINGS
        if warnings:
            f.write("## WARNINGS (Review Recommended)\n\n")
            for finding in warnings:
                f.write(f"- `{finding.file}:{finding.line}` -- **{finding.pattern}**: {finding.evidence}\n")
            f.write("\n")

        # INFO
        if infos:
            f.write("## INFO (Minor)\n\n")
            for finding in infos:
                f.write(f"- `{finding.file}:{finding.line}` -- **{finding.pattern}**: {finding.evidence}\n")
            f.write("\n")

        # Summary
        f.write("---\n\n")
        if score >= 70:
            f.write("## VERDICT: **PASS**\n\n")
            f.write(f"Completeness score: {score}/100 (mostly complete or better)\n")
        elif score >= 50:
            f.write("## VERDICT: **CONDITIONAL PASS**\n\n")
            f.write(f"Completeness score: {score}/100 (incomplete but not critical)\n")
            f.write("Address FIXME and NotImplementedError issues before DONE.\n")
        else:
            f.write("## VERDICT: **FAIL**\n\n")
            f.write(f"Completeness score: {score}/100 (below minimum threshold of 70)\n")
            f.write("Significant gaps must be addressed before packet can advance.\n")

    return {
        "total": len(findings),
        "critical": len(critical),
        "warnings": len(warnings),
        "infos": len(infos),
        "score": score,
        "pass": score >= 70
    }


def generate_console_output(stats: dict, output_path: str) -> None:
    print("=" * 60)
    print("VISION COMPLETENESS SCAN")
    print("=" * 60)
    print(f"Findings: {stats['total']} (CRITICAL: {stats['critical']}, "
          f"WARNING: {stats['warnings']}, INFO: {stats['infos']})")
    print(f"Completeness score: {stats['score']}/100")
    print()
    if stats['score'] >= 70:
        print("RESULT: PASS -- Mostly complete")
    elif stats['score'] >= 50:
        print("RESULT: CONDITIONAL PASS -- Needs work")
    else:
        print(f"RESULT: FAIL -- Score {stats['score']} below threshold (70)")
    print(f"Report: {output_path}")
    print("=" * 60)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Scan code for markers of incomplete implementation"
    )
    parser.add_argument("--path", required=True,
                        help="Path to Python source directory or file")
    parser.add_argument("--packet", default=None, help="Packet ID (e.g., WP-040)")
    parser.add_argument("--output", default="vision_report.md",
                        help="Output report file")
    args = parser.parse_args()

    target = Path(args.path)
    if not target.exists():
        print(f"ERROR: Path does not exist: {args.path}", file=sys.stderr)
        return 2

    all_findings = []
    files_scanned = 0
    functions_found = 0

    if target.is_file():
        py_files = [target] if target.suffix == '.py' else []
    else:
        py_files = list(target.rglob("*.py"))

    skip_dirs = {'__pycache__', '.git', 'venv', 'node_modules',
                 '.pytest_cache', 'build', 'dist', '.egg-info'}
    py_files = [p for p in py_files if not any(d in str(p) for d in skip_dirs)]

    for py_file in py_files:
        files_scanned += 1
        findings = analyze_file(str(py_file))
        # Count functions
        try:
            with open(py_file, 'r', encoding='utf-8') as f:
                tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if is_public_function(node) and not node.name.startswith('test_'):
                        functions_found += 1
        except Exception:
            pass
        all_findings.extend(findings)

    stats = generate_report(all_findings, args.output, args.packet,
                           files_scanned, functions_found)
    generate_console_output(stats, args.output)

    return 0 if stats['pass'] else 1


if __name__ == "__main__":
    sys.exit(main())
