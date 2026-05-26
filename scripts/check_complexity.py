#!/usr/bin/env python3
"""check_complexity.py — Complexity Budget Enforcer (P3, +1pp fidelity)

Static analysis that enforces complexity budgets without CI.
Runs locally. Produces PASS/FAIL with specific violations.

Usage:
    python check_complexity.py --path core/neura_os/ [--packet WP-040]

Exit codes:
    0 = PASS (all complexity rules satisfied)
    1 = CONDITIONAL (warnings that should be addressed)
    2 = FAIL (critical violations must be fixed)
"""

import argparse
import ast
import os
import sys

# --- Configuration ---
MAX_FUNCTION_LINES = 100
MAX_CYCLOMATIC_COMPLEXITY = 10
MAX_NESTING_DEPTH = 3
MAX_ALLOWED_O2 = True  # Flag: allow O(n^2) with justification comment


class ComplexityAnalyzer(ast.NodeVisitor):
    """AST visitor that collects complexity metrics per function."""

    def __init__(self):
        self.functions = []
        self.current_function = None
        self.nested_loops = []

    def visit_FunctionDef(self, node):
        self._enter_function(node)
        self.generic_visit(node)
        self._exit_function()

    visit_AsyncFunctionDef = visit_FunctionDef

    def _enter_function(self, node):
        lines = node.end_lineno - node.lineno + 1 if node.end_lineno else 100
        name = node.name
        self.current_function = {
            "name": name,
            "lineno": node.lineno,
            "lines": lines,
            "complexity": 1,  # base = 1
            "max_nesting": 0,
            "has_nested_loops": False,
            "nested_loop_depth": 0,
            "has_timeout_guard": False,
            "has_max_iterations": False,
            "has_max_depth": False,
            "while_loops": 0,
            "recursive": False,
        }
        self.nested_loops.append(0)

    def _exit_function(self):
        if self.current_function:
            self.current_function["max_nesting"] = max(self.nested_loops)
            self.functions.append(self.current_function)
        self.current_function = None
        if self.nested_loops:
            self.nested_loops.pop()

    def visit_If(self, node):
        if self.current_function:
            self.current_function["complexity"] += 1
        self._increase_nesting()
        self.generic_visit(node)
        self._decrease_nesting()

    def visit_While(self, node):
        if self.current_function:
            self.current_function["complexity"] += 1
            self.current_function["while_loops"] += 1
            self._check_timeout_guard(node)
        self._handle_loop()
        self.generic_visit(node)
        self._end_loop()

    def visit_For(self, node):
        if self.current_function:
            self.current_function["complexity"] += 1
            # Check if nested inside another loop
            if len(self.nested_loops) > 0 and self.nested_loops[-1] > 0:
                self.current_function["has_nested_loops"] = True
                self.current_function["nested_loop_depth"] = max(
                    self.current_function["nested_loop_depth"],
                    self.nested_loops[-1] + 1
                )
        self._handle_loop()
        self.generic_visit(node)
        self._end_loop()

    def _handle_loop(self):
        if self.nested_loops:
            self.nested_loops[-1] += 1

    def _end_loop(self):
        if self.nested_loops:
            self.nested_loops[-1] = max(0, self.nested_loops[-1] - 1)

    def _increase_nesting(self):
        if self.nested_loops:
            self.nested_loops[-1] += 1

    def _decrease_nesting(self):
        if self.nested_loops:
            self.nested_loops[-1] = max(0, self.nested_loops[-1] - 1)

    def _check_timeout_guard(self, node):
        """Check if while loop has a break/max_iterations guard."""
        if not self.current_function:
            return
        # Simple heuristic: look for break statements or comparison with max
        for child in ast.walk(node):
            if isinstance(child, ast.Break):
                self.current_function["has_timeout_guard"] = True
            if isinstance(child, ast.Compare):
                for name_node in ast.walk(child):
                    if isinstance(name_node, ast.Name):
                        if "max" in name_node.id.lower() or "limit" in name_node.id.lower():
                            self.current_function["has_max_iterations"] = True

    def visit_Call(self, node):
        if self.current_function:
            # Check for recursive calls
            if isinstance(node.func, ast.Name) and self.current_function:
                if node.func.id == self.current_function["name"]:
                    self.current_function["recursive"] = True
        self.generic_visit(node)


def analyze_file(filepath: str) -> list[dict]:
    """Analyze a single Python file for complexity violations."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            source = f.read()
    except (SyntaxError, UnicodeDecodeError):
        return []

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    analyzer = ComplexityAnalyzer()
    analyzer.visit(tree)
    return analyzer.functions


def check_complexity(project_path: str, packet_id: str | None = None) -> tuple[int, list[dict], list[dict]]:
    """
    Check all Python files in the project for complexity violations.
    Returns: (exit_code, violations, scores)
    """
    violations = []
    scores = []

    # If packet_id specified, only check that packet's files
    target_dirs = []
    if packet_id:
        # Look for files associated with this packet
        for root, dirs, files in os.walk(project_path):
            for f in files:
                if f.endswith(".py") and packet_id.lower() in f.lower():
                    target_dirs.append(os.path.join(root, f))
        # Also check tests directory
        test_dir = os.path.join(project_path, "tests")
        if os.path.isdir(test_dir):
            for root, dirs, files in os.walk(test_dir):
                for f in files:
                    if f.endswith(".py") and packet_id.lower() in f.lower():
                        target_dirs.append(os.path.join(root, f))
    else:
        # Check all Python files
        for root, dirs, files in os.walk(project_path):
            # Skip hidden and common non-source dirs
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("__pycache__", "venv", ".git")]
            for f in files:
                if f.endswith(".py"):
                    target_dirs.append(os.path.join(root, f))

    if not target_dirs:
        print(f"[WARN] No Python files found in {project_path}")
        return 0, [], []

    for filepath in target_dirs:
        if "test_" in filepath:
            continue  # Skip test files
        functions = analyze_file(filepath)
        for fn in functions:
            rel_path = filepath.replace(project_path + "/", "")
            entry = {
                "file": rel_path,
                **fn,
            }
            scores.append(entry)

            # Check Rule 1: Function length
            if fn["lines"] > MAX_FUNCTION_LINES:
                violations.append({
                    "rule": "R1: Function Length Budget",
                    "file": rel_path,
                    "function": fn["name"],
                    "line": fn["lineno"],
                    "severity": "WARNING",
                    "message": f"{fn['lines']} lines (max {MAX_FUNCTION_LINES})",
                })

            # Check Rule 2: Cyclomatic complexity
            if fn["complexity"] > MAX_CYCLOMATIC_COMPLEXITY:
                violations.append({
                    "rule": "R2: Cyclomatic Complexity",
                    "file": rel_path,
                    "function": fn["name"],
                    "line": fn["lineno"],
                    "severity": "FAIL",
                    "message": f"Complexity {fn['complexity']} (max {MAX_CYCLOMATIC_COMPLEXITY})",
                })

            # Check Rule 3: Nested loops
            if fn["nested_loop_depth"] >= 2:
                # Check for justification comment in source
                has_justification = "# [exception:" in open(filepath).read() or "# O(n" in open(filepath).read()
                severity = "WARNING" if has_justification else "WARNING"
                violations.append({
                    "rule": "R3: Nested Loops",
                    "file": rel_path,
                    "function": fn["name"],
                    "line": fn["lineno"],
                    "severity": severity,
                    "message": f"{fn['nested_loop_depth']}-level nested loop{'' if has_justification else ' (add # [exception: justification])'}",
                })

            # Check Rule 4: Timeout guards on while loops
            if fn["while_loops"] > 0 and not (fn["has_timeout_guard"] or fn["has_max_iterations"]):
                violations.append({
                    "rule": "R4: Timeout Guard Required",
                    "file": rel_path,
                    "function": fn["name"],
                    "line": fn["lineno"],
                    "severity": "FAIL",
                    "message": f"While loop without break/max_iterations guard",
                })

            # Check Rule 5: Recursion depth limit
            if fn["recursive"] and not fn["has_max_depth"]:
                # Check if max_depth is in the function signature
                with open(filepath) as f:
                    lines = f.readlines()
                    func_start = fn["lineno"] - 1
                    if func_start < len(lines):
                        sig = lines[func_start]
                        if "max_depth" not in sig:
                            violations.append({
                                "rule": "R5: Recursion Depth Limit",
                                "file": rel_path,
                                "function": fn["name"],
                                "line": fn["lineno"],
                                "severity": "WARNING",
                                "message": "Recursive function without max_depth parameter",
                            })

    # Determine overall score
    critical_count = sum(1 for v in violations if v["severity"] == "FAIL")
    warning_count = sum(1 for v in violations if v["severity"] == "WARNING")
    total_functions = len(scores)

    if critical_count > 0:
        exit_code = 2
    elif warning_count > 0:
        exit_code = 1
    else:
        exit_code = 0

    return exit_code, violations, scores


def main():
    parser = argparse.ArgumentParser(description="Complexity Budget Enforcer")
    parser.add_argument("--path", default=".", help="Project root path")
    parser.add_argument("--packet", help="Only check files for this packet")
    parser.add_argument("--output", help="Write report to file")
    args = parser.parse_args()

    project_path = os.path.abspath(args.path)
    if not os.path.isdir(project_path):
        print(f"[ERROR] Path not found: {project_path}")
        sys.exit(2)

    exit_code, violations, scores = check_complexity(project_path, args.packet)

    print(f"========================================")
    print(f"COMPLEXITY BUDGET CHECK")
    if args.packet:
        print(f"Packet: {args.packet}")
    print(f"Path: {project_path}")
    print(f"Functions analyzed: {len(scores)}")
    print(f"========================================")

    if not violations:
        print(f"\nAll complexity rules satisfied.")
        print(f"Score: 100/100 (PASS)")
    else:
        print(f"\n--- VIOLATIONS ---")
        for v in violations:
            print(f"\n[{v['severity']}] {v['rule']}")
            print(f"  {v['file']}:{v['line']} ({v['function']})")
            print(f"  {v['message']}")

        print(f"\n--- COMPLEXITY SCORES ---")
        print(f"{'Function':<30} {'File':<30} {'Lines':>6} {'Complexity':>10} {'Status':>8}")
        print("-" * 90)
        for s in sorted(scores, key=lambda x: x["file"]):
            status = "PASS" if all(
                s["lines"] <= MAX_FUNCTION_LINES and
                s["complexity"] <= MAX_CYCLOMATIC_COMPLEXITY
                for _ in [0]
            ) else ("WARN" if s["complexity"] <= MAX_CYCLOMATIC_COMPLEXITY + 2 else "FAIL")
            short_file = s["file"].split("/")[-1][:28]
            print(f"{s['name']:<30} {short_file:<30} {s['lines']:>6} {s['complexity']:>10} {status:>8}")

        critical = sum(1 for v in violations if v["severity"] == "FAIL")
        warnings = sum(1 for v in violations if v["severity"] == "WARNING")
        score = max(0, 100 - critical * 15 - warnings * 5)
        status = "FAIL" if critical > 0 else ("CONDITIONAL" if warnings > 0 else "PASS")
        print(f"\nOverall: {score}/100 ({status})")

    print(f"========================================")

    if args.output:
        with open(args.output, "w") as f:
            f.write(f"# COMPLEXITY-REPORT\n\n")
            f.write(f"Path: {project_path}\n")
            f.write(f"Functions: {len(scores)}\n")
            f.write(f"Violations: {len(violations)}\n")
            f.write(f"Status: {'PASS' if exit_code == 0 else ('CONDITIONAL' if exit_code == 1 else 'FAIL')}\n")
        print(f"Report written to: {args.output}")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
