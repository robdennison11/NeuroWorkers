#!/usr/bin/env python3
"""run_packet_tests.py — Contract-First Test Runner (P0, +8pp fidelity)

The single most important enhancement mechanism. Runs behavioral oracle
tests for a packet, plus the 3 existing check scripts, producing a
PASS/FAIL verdict with evidence.

Usage:
    python run_packet_tests.py WP-XXX [--verbose] [--path /path/to/project]

Exit codes:
    0 = PASS (all tests pass, all checks clear)
    1 = FAIL (tests or checks failed — packet cannot advance to Stage 3)
    2 = ERROR (script/runtime error — retry or investigate)

Output:
    Console summary + TEST-RESULTS-WPXXX.md file
"""

import argparse
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

# --- Configuration ---
DEFAULT_PROJECT_PATH = "."
TEST_DIR = "tests"
CHECK_SCRIPTS = ["check_shallow.py", "check_behavior.py", "check_vision.py"]

# Test quality requirements
MIN_TESTS_PER_PACKET = 3
MIN_EDGE_CASE_TESTS = 1
MIN_NULLIFICATION_TESTS = 1
FORBIDDEN_PATTERNS = [
    (r"assert\s+True\s*\(\s*\)", "assertTrue() with no condition"),
    (r"assertIsNotNone\s*\([^)]+\)\s*$", "assertIsNotNone-only (no value check)"),
    (r"pass\s*$", "empty pass in test"),
]


def discover_test_file(packet_id: str, project_path: str) -> str | None:
    """Find the contract test file for this packet."""
    candidates = [
        os.path.join(project_path, TEST_DIR, f"test_{packet_id.lower()}_contract.py"),
        os.path.join(project_path, TEST_DIR, f"test_{packet_id.upper()}_contract.py"),
        os.path.join(project_path, TEST_DIR, f"{packet_id.lower()}_test.py"),
        os.path.join(project_path, TEST_DIR, f"test_{packet_id.lower().replace('-', '_')}.py"),
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


def run_pytest(test_file: str, verbose: bool) -> tuple[int, str, int]:
    """Run pytest on the test file. Returns (exit_code, output, tests_count)."""
    cmd = [sys.executable, "-m", "pytest", test_file, "-v" if verbose else "-q", "--tb=short"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        # Count tests discovered
        count_match = re.search(r"collected\s+(\d+)\s+item", result.stdout + result.stderr)
        test_count = int(count_match.group(1)) if count_match else 0
        return result.returncode, result.stdout + result.stderr, test_count
    except subprocess.TimeoutExpired:
        return 1, "TIMEOUT: Tests took longer than 120 seconds", 0
    except FileNotFoundError:
        return 2, "ERROR: pytest not found. Install with: pip install pytest", 0


def check_test_quality(test_file: str) -> tuple[bool, list[str]]:
    """
    Check that tests meet quality requirements:
    - At least MIN_TESTS_PER_PACKET tests
    - At least 1 nullification test
    - At least 1 edge-case test
    - No assertTrue(True) or assertIsNotNone-only tests
    """
    with open(test_file) as f:
        content = f.read()

    issues = []

    # Count test functions
    test_count = len(re.findall(r"^def\s+test_", content, re.MULTILINE))
    if test_count < MIN_TESTS_PER_PACKET:
        issues.append(f"Only {test_count} tests found (minimum: {MIN_TESTS_PER_PACKET})")

    # Check for nullification test
    if "nullif" not in content.lower() and "noop" not in content.lower():
        issues.append("No nullification test found (required for A4 MPNT)")

    # Check for edge-case test (non-happy-path indicators)
    edge_indicators = ["empty", "none", "null", "error", "exception", "invalid", "edge", "boundary", "stress"]
    if not any(ind in content.lower() for ind in edge_indicators):
        issues.append("No edge-case test found (no empty/None/error/boundary handling)")

    # Check for forbidden patterns
    for pattern, desc in FORBIDDEN_PATTERNS:
        if re.search(pattern, content, re.MULTILINE):
            issues.append(f"Forbidden pattern: {desc}")

    return len(issues) == 0, issues


def run_check_script(script_name: str, project_path: str) -> tuple[int, str]:
    """Run one of the 3 existing check scripts."""
    script_path = os.path.join(project_path, "scripts", script_name)
    if not os.path.isfile(script_path):
        return 2, f"MISSING: {script_name} not found at {script_path}"
    try:
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=True, text=True, timeout=30, cwd=project_path
        )
        return result.returncode, result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return 1, f"TIMEOUT: {script_name} took longer than 30 seconds"
    except Exception as e:
        return 2, f"ERROR running {script_name}: {e}"


def write_results(packet_id: str, project_path: str, results: dict) -> str:
    """Write TEST-RESULTS-WPXXX.md file."""
    timestamp = datetime.now(timezone.utc).isoformat()
    output_path = os.path.join(project_path, f"TEST-RESULTS-{packet_id.upper()}.md")

    overall = "PASS" if results["overall_pass"] else "FAIL"

    lines = [
        f"# TEST-RESULTS — {packet_id.upper()}",
        f"",
        f"**Generated:** {timestamp}",
        f"**Overall:** {overall}",
        f"**Script:** run_packet_tests.py",
        f"",
        f"---",
        f"",
        f"## Test Execution",
        f"",
        f"| Field | Value |",
        f"|-------|-------|",
        f"| Test file | {results.get('test_file', 'N/A')} |",
        f"| Tests found | {results.get('test_count', 0)} |",
        f"| Tests passed | {results.get('tests_passed', 0)} |",
        f"| Tests failed | {results.get('tests_failed', 0)} |",
        f"| pytest exit | {results.get('pytest_exit', 'N/A')} |",
        f"",
        f"## Test Quality Check",
        f"",
        f"| Criterion | Result |",
        f"|-----------|--------|",
    ]

    for check, passed in results.get("quality_checks", []):
        lines.append(f"| {check} | {'PASS' if passed else 'FAIL'} |")

    lines.extend([
        f"",
        f"## Static Analysis Checks",
        f"",
        f"| Script | Result | Notes |",
        f"|--------|--------|-------|",
    ])

    for script, (code, output) in results.get("script_results", {}).items():
        status = "PASS" if code == 0 else ("FAIL" if code == 1 else "ERROR")
        note = output.strip().split("\n")[-1][:60] if output.strip() else "N/A"
        lines.append(f"| {script} | {status} | {note} |")

    lines.extend([
        f"",
        f"## Evidence Summary",
        f"",
    ])

    if overall == "PASS":
        lines.append("All automated checks passed. Packet is eligible for Stage 3 (GC Challenge).")
    else:
        lines.append("One or more checks FAILED. Builder must fix before advancing.")
        if results.get("quality_issues"):
            lines.append(f"",
                        f"### Issues Found",
                        f"")
            for issue in results["quality_issues"]:
                lines.append(f"- {issue}")

    lines.extend([
        f"",
        f"---",
        f"*Generated by run_packet_tests.py v1.0*",
    ])

    with open(output_path, "w") as f:
        f.write("\n".join(lines))

    return output_path


def main():
    parser = argparse.ArgumentParser(description="Contract-First Test Runner")
    parser.add_argument("packet_id", help="Packet ID (e.g., WP-040)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose pytest output")
    parser.add_argument("--path", default=DEFAULT_PROJECT_PATH, help="Project root path")
    args = parser.parse_args()

    packet_id = args.packet_id.upper()
    project_path = os.path.abspath(args.path)

    print(f"========================================")
    print(f"PACKET TEST RUNNER: {packet_id}")
    print(f"Project path: {project_path}")
    print(f"========================================")

    results = {"overall_pass": True}

    # --- Step 1: Discover test file ---
    test_file = discover_test_file(packet_id, project_path)
    if not test_file:
        print(f"\n[ERROR] No test file found for {packet_id}")
        print(f"Expected: tests/test_{packet_id.lower()}_contract.py")
        results["overall_pass"] = False
        results["test_file"] = "NOT FOUND"
        out_path = write_results(packet_id, project_path, results)
        print(f"\nResults written to: {out_path}")
        sys.exit(1)

    print(f"\n[Test file] {test_file}")
    results["test_file"] = test_file

    # --- Step 2: Test quality check ---
    quality_ok, quality_issues = check_test_quality(test_file)
    results["quality_checks"] = [
        ("Minimum test count (>=3)", len(re.findall(r"^def\s+test_", open(test_file).read(), re.MULTILINE)) >= MIN_TESTS_PER_PACKET),
        ("Nullification test present", "nullif" in open(test_file).read().lower() or "noop" in open(test_file).read().lower()),
        ("Edge-case test present", any(ind in open(test_file).read().lower() for ind in ["empty", "none", "null", "error", "exception", "invalid", "edge", "boundary"])),
        ("No forbidden patterns", quality_ok),
    ]
    results["quality_issues"] = quality_issues
    if not quality_ok:
        results["overall_pass"] = False
        print(f"\n[QUALITY FAIL] Issues found:")
        for issue in quality_issues:
            print(f"  - {issue}")

    # --- Step 3: Run pytest ---
    exit_code, output, test_count = run_pytest(test_file, args.verbose)
    results["pytest_exit"] = exit_code
    results["test_count"] = test_count

    # Parse passed/failed from pytest output
    passed_match = re.search(r"(\d+)\s+passed", output)
    failed_match = re.search(r"(\d+)\s+failed", output)
    results["tests_passed"] = int(passed_match.group(1)) if passed_match else 0
    results["tests_failed"] = int(failed_match.group(1)) if failed_match else 0

    print(f"\n[pytest] {test_count} tests discovered")
    print(f"[pytest] {results['tests_passed']} passed, {results['tests_failed']} failed")
    if exit_code != 0:
        results["overall_pass"] = False
        print(f"[pytest] FAILED")
        if args.verbose:
            print(output)
    else:
        print(f"[pytest] PASS")

    # --- Step 4: Run 3 existing check scripts ---
    results["script_results"] = {}
    for script in CHECK_SCRIPTS:
        print(f"\n[{script}] Running...")
        code, output = run_check_script(script, project_path)
        results["script_results"][script] = (code, output)
        status = "PASS" if code == 0 else ("FAIL" if code == 1 else "ERROR")
        print(f"[{script}] {status}")
        if code != 0 and args.verbose:
            print(output[:500])
        if code != 0:
            results["overall_pass"] = False

    # --- Step 5: Write results file ---
    out_path = write_results(packet_id, project_path, results)
    print(f"\n========================================")
    print(f"OVERALL: {'PASS' if results['overall_pass'] else 'FAIL'}")
    print(f"Report: {out_path}")
    print(f"========================================")

    sys.exit(0 if results["overall_pass"] else 1)


if __name__ == "__main__":
    main()
