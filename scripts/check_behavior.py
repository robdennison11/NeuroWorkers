#!/usr/bin/env python3
"""check_behavior.py -- Behavioral test runner

Reads behavioral test definitions from packet artifacts and evaluates them.
Not a traditional test runner -- it checks that tests actually TEST BEHAVIOR
(not just existence).

Finds:
- Tests that only check function existence
- Tests with no assertions
- Tests that assert True (always pass)
- Tests that don't vary inputs
- Tests that don't check outputs

Usage: python check_behavior.py --path tests/ [--packet WP-040] [--output report.md]
       python check_behavior.py --file tests/test_module.py [--output report.md]

Output: PASS or FAIL with behavioral quality score

The behavioral quality score (0-100):
  90-100: Excellent -- tests verify behavior with varied inputs/outputs
  70-89:  Good -- most tests check behavior, some minor issues
  50-69:  Fair -- some tests are shallow but core behavior is covered
  30-49:  Poor -- many decorative tests, behavioral coverage weak
  0-29:   Critical -- tests are mostly stubs, minimal behavioral verification

Exit codes:
  0 = Score >= 50 (acceptable)
  1 = Score < 50 (tests need improvement)
  2 = Error
"""

import ast
import os
import sys
import argparse
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Optional, Set, Dict, Tuple
from datetime import datetime


@dataclass
class TestFinding:
    """A single test quality finding."""
    file: str
    test_function: str
    line: int
    pattern: str  # "no_assertions", "asserts_true", "existence_only",
                  # "no_input_variation", "no_output_check", "exception_only",
                  # "mocks_everything"
    severity: str  # "CRITICAL", "WARNING", "INFO"
    evidence: str
    suggestion: str = ""


@dataclass
class TestScore:
    """Scoring breakdown for a single test function."""
    test_name: str
    file: str
    line: int
    has_assertions: bool = False
    asserts_true_only: bool = True  # starts True, set False if real assertion found
    checks_existence_only: bool = False  # True if just calls function with no output check
    varies_input: bool = False
    checks_output: bool = False
    has_exception_test: bool = False
    score: int = 0  # 0-100 per test


# ---------------------------------------------------------------------------
# AST analysis helpers
# ---------------------------------------------------------------------------

def is_test_function(node) -> bool:
    """Check if an AST node is a test function."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    return node.name.startswith("test_")


def is_assert_true(node: ast.Call) -> bool:
    """Check if a call is assertTrue(True) or assertTrue(something_always_true)."""
    if isinstance(node.func, ast.Attribute):
        method_name = node.func.attr
    elif isinstance(node.func, ast.Name):
        method_name = node.func.id
    else:
        return False

    if method_name not in ("assertTrue", "assert_"):
        return False

    if not node.args:
        return False

    arg = node.args[0]
    # assertTrue(True)
    if isinstance(arg, ast.Constant) and arg.value is True:
        return True
    # assertTrue(1), assertTrue("nonempty")
    if isinstance(arg, ast.Constant) and arg.value:
        return True
    return False


def is_assert_equal_none(node: ast.Call) -> bool:
    """Check if assertion is assertIsNotNone(x) -- checks existence."""
    if isinstance(node.func, ast.Attribute):
        return node.func.attr in ("assertIsNotNone", "assertIsNone")
    return False


def is_existence_assertion(node: ast.Call) -> bool:
    """Check if assertion only verifies something exists (not behavior)."""
    if isinstance(node.func, ast.Attribute):
        method = node.func.attr
        existence_methods = {
            "assertIsNotNone", "assertIsNone", "assertTrue",
            "assertIsInstance", "assertIs"
        }
        return method in existence_methods
    return False


def is_behavioral_assertion(node: ast.Call) -> bool:
    """Check if assertion verifies actual behavior (value, state, effect)."""
    if isinstance(node.func, ast.Attribute):
        method = node.func.attr
        behavioral = {
            "assertEqual", "assertNotEqual", "assertAlmostEqual",
            "assertGreater", "assertLess", "assertIn", "assertNotIn",
            "assertDictEqual", "assertListEqual", "assertSetEqual",
            "assertRegex", "assertCountEqual", "assertMultiLineEqual",
            "assertSequenceEqual", "assertTupleEqual"
        }
        return method in behavioral
    return False


def count_assertions(body: List[ast.stmt]) -> Tuple[int, int, int]:
    """Count (total assertions, assertTrue(True) count, behavioral assertions)."""
    total = 0
    true_only = 0
    behavioral = 0

    for node in ast.walk(ast.Module(body=body, type_ignores=[])):
        # Check for `assert` statement (ast.Assert)
        if isinstance(node, ast.Assert):
            total += 1
            # Python `assert` statements with literal True are always True
            if isinstance(node.test, ast.Constant) and node.test.value is True:
                true_only += 1
            elif isinstance(node.test, ast.Compare):
                # assert x == y (behavioral)
                behavioral += 1
            elif isinstance(node.test, ast.BoolOp):
                # assert x and y (behavioral)
                behavioral += 1
            else:
                # Other assert expressions are behavioral enough
                behavioral += 1

        # Check for unittest-style assert methods (ast.Call)
        if isinstance(node, ast.Call):
            func = node.func
            is_assert = False
            if isinstance(func, ast.Attribute):
                is_assert = func.attr.startswith("assert") or func.attr == "fail"
            elif isinstance(func, ast.Name):
                is_assert = func.id.startswith("assert_") or func.id == "fail"

            if is_assert:
                total += 1
                if is_assert_true(node):
                    true_only += 1
                if is_behavioral_assertion(node):
                    behavioral += 1

    return total, true_only, behavioral


def checks_function_output(body: List[ast.stmt]) -> bool:
    """Check if the test captures and checks the return value of a function call."""
    for node in ast.walk(ast.Module(body=body, type_ignores=[])):
        # Look for: result = func_call() followed by assertion on result
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    var_name = target.id
                    # Check if this variable is later used in an assertion
                    for inner in ast.walk(ast.Module(body=body, type_ignores=[])):
                        if isinstance(inner, ast.Call):
                            for arg in inner.args:
                                if isinstance(arg, ast.Name) and arg.id == var_name:
                                    return True
                            for kw in inner.keywords:
                                if isinstance(kw.value, ast.Name) and kw.value.id == var_name:
                                    return True
    return False


def varies_inputs(body: List[ast.stmt]) -> bool:
    """Check if the test uses different input values across calls."""
    constants_seen: Set[str] = set()
    for node in ast.walk(ast.Module(body=body, type_ignores=[])):
        if isinstance(node, ast.Call):
            for arg in node.args:
                if isinstance(arg, ast.Constant):
                    constants_seen.add(repr(arg.value))
    return len(constants_seen) >= 2


def is_exception_only_test(body: List[ast.stmt]) -> bool:
    """Check if the test only verifies an exception is raised (no behavior check)."""
    has_with = False
    has_assert = False
    for node in ast.walk(ast.Module(body=body, type_ignores=[])):
        if isinstance(node, ast.With):
            has_with = True
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute) and func.attr.startswith("assert"):
                has_assert = True
            elif isinstance(func, ast.Name) and func.id.startswith("assert_"):
                has_assert = True
    # If it uses with pytest.raises() but has no other assertions
    return has_with and not has_assert


def uses_only_mocks(body: List[ast.stmt]) -> bool:
    """Check if test mocks all dependencies (may not test real behavior)."""
    mock_calls = 0
    real_calls = 0
    for node in ast.walk(ast.Module(body=body, type_ignores=[])):
        if isinstance(node, ast.Call):
            func_name = ""
            if isinstance(node.func, ast.Attribute):
                func_name = node.func.attr
            elif isinstance(node.func, ast.Name):
                func_name = node.func.id
            if "mock" in func_name.lower() or "patch" in func_name.lower():
                mock_calls += 1
            elif func_name and not func_name.startswith("assert"):
                real_calls += 1
    return mock_calls > 0 and real_calls <= 1


# ---------------------------------------------------------------------------
# Test analysis
# ---------------------------------------------------------------------------

def analyze_test_function(node, filepath: str) -> Tuple[TestScore, List[TestFinding]]:
    """Analyze a single test function for behavioral quality."""
    score = TestScore(test_name=node.name, file=filepath, line=node.lineno)
    findings = []

    body = node.body
    total_asserts, true_asserts, behavioral_asserts = count_assertions(body)

    # Check 1: No assertions at all
    if total_asserts == 0:
        findings.append(TestFinding(
            file=filepath, test_function=node.name, line=node.lineno,
            pattern="no_assertions", severity="CRITICAL",
            evidence=f"Test '{node.name}' has no assertions -- it will always pass",
            suggestion="Add assertions that verify actual behavior"
        ))
        score.has_assertions = False
    else:
        score.has_assertions = True

    # Check 2: Only asserts True
    if total_asserts > 0 and true_asserts == total_asserts:
        findings.append(TestFinding(
            file=filepath, test_function=node.name, line=node.lineno,
            pattern="asserts_true", severity="CRITICAL",
            evidence=f"Test '{node.name}' only asserts True -- will always pass",
            suggestion="Replace assertTrue(True) with real behavioral assertions"
        ))
        score.asserts_true_only = True
    elif behavioral_asserts > 0:
        score.asserts_true_only = False

    # Check 3: Existence only (just calls function, checks it's not None)
    if total_asserts > 0 and total_asserts == behavioral_asserts:
        # All assertions are behavioral -- good
        pass
    elif total_asserts > 0 and behavioral_asserts == 0:
        # No behavioral assertions -- only existence checks
        findings.append(TestFinding(
            file=filepath, test_function=node.name, line=node.lineno,
            pattern="existence_only", severity="WARNING",
            evidence=f"Test '{node.name}' only checks function existence, not behavior",
            suggestion="Add assertions that check return values and side effects"
        ))
        score.checks_existence_only = True

    # Check 4: Output checking
    score.checks_output = checks_function_output(body)
    if not score.checks_output and total_asserts > 0:
        # Check if assertions use literal values (not captured output)
        findings.append(TestFinding(
            file=filepath, test_function=node.name, line=node.lineno,
            pattern="no_output_check", severity="WARNING",
            evidence=f"Test '{node.name}' does not capture and verify function output",
            suggestion="Store function result in variable and assert on it"
        ))

    # Check 5: Input variation
    score.varies_input = varies_inputs(body)

    # Check 6: Exception-only test
    score.has_exception_test = is_exception_only_test(body)
    if score.has_exception_test:
        findings.append(TestFinding(
            file=filepath, test_function=node.name, line=node.lineno,
            pattern="exception_only", severity="INFO",
            evidence=f"Test '{node.name}' only checks exception raising",
            suggestion="Also test normal behavior and return values"
        ))

    # Calculate per-test score
    test_score = 0
    if score.has_assertions:
        test_score += 25
    if not score.asserts_true_only:
        test_score += 25
    if not score.checks_existence_only:
        test_score += 20
    if score.checks_output:
        test_score += 20
    if score.varies_input:
        test_score += 10
    score.score = min(100, test_score)

    return score, findings


def analyze_test_file(filepath: str) -> Tuple[List[TestScore], List[TestFinding], int]:
    """Analyze all test functions in a file."""
    scores = []
    findings = []
    total_tests = 0

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            source = f.read()
        tree = ast.parse(source)
    except (SyntaxError, UnicodeDecodeError):
        return scores, findings, 0

    for node in ast.walk(tree):
        if is_test_function(node):
            total_tests += 1
            score, file_findings = analyze_test_function(node, filepath)
            scores.append(score)
            findings.extend(file_findings)

    return scores, findings, total_tests


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def generate_report(test_scores: List[TestScore], findings: List[TestFinding],
                    output_path: str, packet_id: Optional[str] = None) -> dict:
    """Generate markdown report and return statistics."""
    critical = [f for f in findings if f.severity == "CRITICAL"]
    warnings = [f for f in findings if f.severity == "WARNING"]
    infos = [f for f in findings if f.severity == "INFO"]

    # Calculate overall score
    if test_scores:
        overall_score = sum(s.score for s in test_scores) // len(test_scores)
    else:
        overall_score = 0

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("# BEHAVIORAL TEST QUALITY REPORT\n\n")
        if packet_id:
            f.write(f"**Packet:** {packet_id}\n")
        f.write(f"**Generated:** {datetime.now().isoformat()}\n")
        f.write(f"**Total test functions:** {len(test_scores)}\n")
        f.write(f"**Behavioral quality score:** {overall_score}/100\n\n")

        # Score interpretation
        if overall_score >= 90:
            f.write("**Rating: EXCELLENT** -- Tests verify behavior with varied inputs/outputs\n\n")
        elif overall_score >= 70:
            f.write("**Rating: GOOD** -- Most tests check behavior, some minor issues\n\n")
        elif overall_score >= 50:
            f.write("**Rating: FAIR** -- Some tests are shallow but core behavior is covered\n\n")
        elif overall_score >= 30:
            f.write("**Rating: POOR** -- Many decorative tests, behavioral coverage weak\n\n")
        else:
            f.write("**Rating: CRITICAL** -- Tests are mostly stubs, minimal behavioral verification\n\n")

        # Per-test scores
        f.write("## Per-Test Scores\n\n")
        f.write("| Test | File | Score | Has Asserts | Real Asserts | Checks Output | Varies Input |\n")
        f.write("|------|------|-------|-------------|--------------|---------------|--------------|\n")
        for s in test_scores:
            f.write(f"| `{s.test_name}` | {Path(s.file).name} | {s.score} | ")
            f.write(f"{'Y' if s.has_assertions else 'N'} | ")
            f.write(f"{'Y' if not s.asserts_true_only else 'N'} | ")
            f.write(f"{'Y' if s.checks_output else 'N'} | ")
            f.write(f"{'Y' if s.varies_input else 'N'} |\n")
        f.write("\n")

        # Findings
        if critical:
            f.write("## CRITICAL Findings\n\n")
            for finding in critical:
                f.write(f"- `{finding.file}:{finding.line}` -- `{finding.test_function}`\n")
                f.write(f"  - **{finding.pattern}**: {finding.evidence}\n")
                if finding.suggestion:
                    f.write(f"  - *Suggestion:* {finding.suggestion}\n")
            f.write("\n")

        if warnings:
            f.write("## Warnings\n\n")
            for finding in warnings:
                f.write(f"- `{finding.file}:{finding.line}` -- `{finding.test_function}`: {finding.evidence}\n")
            f.write("\n")

        # Summary
        f.write("---\n\n")
        if overall_score >= 70:
            f.write("## VERDICT: **PASS**\n\n")
            f.write(f"Behavioral quality score: {overall_score}/100 (good or better)\n")
        elif overall_score >= 50:
            f.write("## VERDICT: **CONDITIONAL PASS**\n\n")
            f.write(f"Behavioral quality score: {overall_score}/100 (acceptable but needs improvement)\n")
        else:
            f.write("## VERDICT: **FAIL**\n\n")
            f.write(f"Behavioral quality score: {overall_score}/100 (below minimum threshold of 50)\n")
            f.write("Tests need significant improvement before packet can advance.\n")

    return {
        "total_tests": len(test_scores),
        "score": overall_score,
        "critical": len(critical),
        "warnings": len(warnings),
        "infos": len(infos),
        "pass": overall_score >= 50
    }


def generate_console_output(stats: dict, output_path: str) -> None:
    print("=" * 60)
    print("BEHAVIORAL TEST QUALITY CHECK")
    print("=" * 60)
    print(f"Total test functions: {stats['total_tests']}")
    print(f"Behavioral quality score: {stats['score']}/100")
    print(f"Findings: {stats['critical']} critical, {stats['warnings']} warnings")
    print()
    if stats['score'] >= 70:
        print("RESULT: PASS -- Good behavioral coverage")
    elif stats['score'] >= 50:
        print("RESULT: CONDITIONAL PASS -- Needs improvement")
    else:
        print(f"RESULT: FAIL -- Score {stats['score']} below threshold (50)")
    print(f"Report: {output_path}")
    print("=" * 60)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Evaluate behavioral quality of Python tests"
    )
    parser.add_argument("--path", help="Path to test directory")
    parser.add_argument("--file", help="Path to a single test file")
    parser.add_argument("--packet", default=None, help="Packet ID (e.g., WP-040)")
    parser.add_argument("--output", default="behavior_report.md", help="Output report file")
    args = parser.parse_args()

    if not args.path and not args.file:
        print("ERROR: Must specify --path or --file", file=sys.stderr)
        return 2

    all_scores = []
    all_findings = []
    total_tests = 0

    if args.file:
        target = Path(args.file)
        if not target.exists():
            print(f"ERROR: File not found: {args.file}", file=sys.stderr)
            return 2
        scores, findings, n = analyze_test_file(str(target))
        all_scores.extend(scores)
        all_findings.extend(findings)
        total_tests += n
    elif args.path:
        target = Path(args.path)
        if not target.exists():
            print(f"ERROR: Path not found: {args.path}", file=sys.stderr)
            return 2
        if target.is_file():
            scores, findings, n = analyze_test_file(str(target))
            all_scores.extend(scores)
            all_findings.extend(findings)
            total_tests += n
        else:
            skip_dirs = {'__pycache__', '.git', 'venv', 'node_modules',
                        '.pytest_cache', 'build', 'dist'}
            for py_file in target.rglob("test_*.py"):
                if any(d in str(py_file) for d in skip_dirs):
                    continue
                scores, findings, n = analyze_test_file(str(py_file))
                all_scores.extend(scores)
                all_findings.extend(findings)
                total_tests += n
            # Also check *test*.py files
            for py_file in target.rglob("*test*.py"):
                if any(d in str(py_file) for d in skip_dirs):
                    continue
                if py_file.name.startswith("test_"):
                    continue
                scores, findings, n = analyze_test_file(str(py_file))
                all_scores.extend(scores)
                all_findings.extend(findings)
                total_tests += n

    stats = generate_report(all_scores, all_findings, args.output, args.packet)
    generate_console_output(stats, args.output)

    return 0 if stats['pass'] else 1


if __name__ == "__main__":
    sys.exit(main())
