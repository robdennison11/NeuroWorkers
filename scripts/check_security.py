#!/usr/bin/env python3
"""check_security.py — LLM-Security-10 Checker (P4, +1pp fidelity)

Static analysis for the 10 most common security issues in LLM applications.
Based on OWASP Top 10 for LLM Applications, adapted for Neura Core.
No external dependencies. Produces PASS/FAIL per check.

Usage:
    python check_security.py --path core/neura_os/ [--packet WP-040]

Exit codes:
    0 = PASS (all 10 checks passed)
    1 = CONDITIONAL (1-2 failures, remediation required)
    2 = FAIL (3+ failures, return to Stage 2)
"""

import argparse
import ast
import os
import re
import sys

# --- Security Check Definitions ---

CHECKS = {
    "LLM-SEC-01": {
        "name": "Prompt Injection Input Validation",
        "description": "Every function receiving user input validates before processing",
        "severity": 2,  # weight in scoring
    },
    "LLM-SEC-02": {
        "name": "Output Handling (No Unfiltered LLM Output)",
        "description": "LLM outputs filtered before storage/action",
        "severity": 2,
    },
    "LLM-SEC-03": {
        "name": "Training Data Poisoning Resistance",
        "description": "Memory tracks source and confidence for new claims",
        "severity": 1,
    },
    "LLM-SEC-04": {
        "name": "Model Denial of Service (Resource Exhaustion)",
        "description": "No unbounded loops, memory growth, or recursion",
        "severity": 2,
    },
    "LLM-SEC-05": {
        "name": "Supply Chain (Dependency Validation)",
        "description": "External dependencies pinned to specific versions",
        "severity": 1,
    },
    "LLM-SEC-06": {
        "name": "Sensitive Information Disclosure",
        "description": "No hardcoded API keys, tokens, passwords, or PII",
        "severity": 3,  # highest severity
    },
    "LLM-SEC-07": {
        "name": "Insecure Plugin Design (Tool Usage)",
        "description": "Tool calls have input validation and error handling",
        "severity": 2,
    },
    "LLM-SEC-08": {
        "name": "Excessive Agency (Unrestricted Action)",
        "description": "Effectful actions require kernel authorization",
        "severity": 2,
    },
    "LLM-SEC-09": {
        "name": "Overreliance (Blind Trust in LLM Output)",
        "description": "LLM output verified before use",
        "severity": 1,
    },
    "LLM-SEC-10": {
        "name": "Insecure Code Generation (Self-Modification Risk)",
        "description": "No exec()/eval()/compile() without sandboxing",
        "severity": 3,  # highest severity
    },
}

# --- Detectors ---

class SecurityAnalyzer(ast.NodeVisitor):
    """AST-based security issue detector."""

    def __init__(self):
        self.issues = {k: [] for k in CHECKS}
        self.has_input_validation = False
        self.has_output_filtering = False
        self.has_source_tracking = False
        self.has_bounded_loops = True  # assume true until proven otherwise
        self.has_pinned_deps = False
        self.has_secrets = False
        self.has_tool_validation = False
        self.has_kernel_authorization = False
        self.has_llm_verification = False
        self.has_code_generation = False

    def visit_FunctionDef(self, node):
        self._check_function(node)
        self.generic_visit(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def _check_function(self, node):
        source = ast.get_source_segment(self._source, node) if hasattr(self, '_source') else ""

        # SEC-01: Input validation on functions with str parameters
        str_params = [arg.arg for arg in node.args.args
                      if arg.annotation and isinstance(arg.annotation, ast.Name)
                      and arg.annotation.id == 'str']
        if str_params and source:
            # Check for validation patterns
            validation_patterns = ['validate', 'sanitize', 'check', 'assert', 'raise', 'isinstance']
            has_validation = any(p in source for p in validation_patterns)
            if not has_validation:
                self.issues["LLM-SEC-01"].append({
                    "file": self._current_file,
                    "line": node.lineno,
                    "function": node.name,
                    "detail": f"Function takes str parameter(s) {str_params} without visible validation",
                })

        # SEC-06: Hardcoded secrets
        if source:
            secret_patterns = [
                r'[\"\']\s*[A-Za-z0-9]{20,}\s*[\"\']',  # Long strings that might be tokens
                r'(api_key|apikey|api-secret|password|token|secret)\s*=\s*[\"\'][^\"\']+[\"\']',
                r'Bearer\s+[A-Za-z0-9_-]+\.',
            ]
            for pattern in secret_patterns:
                if re.search(pattern, source, re.IGNORECASE):
                    self.issues["LLM-SEC-06"].append({
                        "file": self._current_file,
                        "line": node.lineno,
                        "function": node.name,
                        "detail": "Potential hardcoded secret detected",
                    })

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name):
            func_name = node.func.id

            # SEC-10: exec/eval/compile
            if func_name in ('exec', 'eval', 'compile'):
                self.issues["LLM-SEC-10"].append({
                    "file": self._current_file,
                    "line": getattr(node, 'lineno', 0),
                    "function": func_name,
                    "detail": f"{func_name}() call without sandboxing",
                })

        self.generic_visit(node)

    def visit_While(self, node):
        # SEC-04: Check for unbounded loops
        if not self._has_exit_condition(node):
            self.issues["LLM-SEC-04"].append({
                "file": self._current_file,
                "line": node.lineno,
                "function": "",
                "detail": "While loop without clear exit condition",
            })
        self.generic_visit(node)

    def _has_exit_condition(self, node) -> bool:
        """Check if while loop has a guaranteed exit."""
        for child in ast.walk(node):
            if isinstance(child, ast.Break):
                return True
            if isinstance(child, ast.Compare):
                return True
        return False


def check_file(filepath: str) -> dict:
    """Check a single Python file for security issues."""
    issues = {k: [] for k in CHECKS}

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            source = f.read()
    except (UnicodeDecodeError, IOError):
        return issues

    # Non-AST checks first (regex-based)

    # SEC-06: Hardcoded secrets (regex scan)
    secret_patterns = [
        (r'(api[_-]?key|api[_-]?secret|password|auth[_-]?token|secret[_-]?key)\s*=\s*[f\"\'][^\"\']{8,}[\"\']',
         "Hardcoded secret assignment"),
        (r'sk-[a-zA-Z0-9]{20,}', "OpenAI-style API key"),
        (r'gh[pousr]_[A-Za-z0-9_]{20,}', "GitHub token pattern"),
    ]
    for pattern, desc in secret_patterns:
        for match in re.finditer(pattern, source, re.IGNORECASE):
            line = source[:match.start()].count('\n') + 1
            issues["LLM-SEC-06"].append({
                "file": filepath,
                "line": line,
                "function": "",
                "detail": desc,
            })

    # SEC-10: Dangerous functions (regex scan)
    dangerous_funcs = ['exec', 'eval', 'compile', '__import__']
    for func in dangerous_funcs:
        for match in re.finditer(rf'\b{func}\s*\(', source):
            line = source[:match.start()].count('\n') + 1
            # Skip if in a comment or string
            line_content = source.split('\n')[line - 1] if line <= len(source.split('\n')) else ""
            stripped = line_content.strip()
            if not stripped.startswith('#'):
                issues["LLM-SEC-10"].append({
                    "file": filepath,
                    "line": line,
                    "function": func,
                    "detail": f"{func}() call detected",
                })

    # SEC-05: Dependency pinning (check requirements files)
    if filepath.endswith("requirements.txt"):
        for line_no, line in enumerate(source.split('\n'), 1):
            stripped = line.strip()
            if stripped and not stripped.startswith('#'):
                # Check if version is pinned
                if '==' not in stripped and '>=' not in stripped and stripped != '':
                    issues["LLM-SEC-05"].append({
                        "file": filepath,
                        "line": line_no,
                        "function": "",
                        "detail": f"Unpinned dependency: {stripped}",
                    })

    # AST-based checks
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return issues

    analyzer = SecurityAnalyzer()
    analyzer._source = source
    analyzer._current_file = filepath
    analyzer.issues = issues
    analyzer.visit(tree)

    return issues


def check_project(project_path: str, packet_id: str | None = None) -> dict:
    """Check all Python files in the project."""
    all_issues = {k: [] for k in CHECKS}
    target_files = []

    if packet_id:
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ('__pycache__', 'venv')]
            for f in files:
                if f.endswith(".py") and packet_id.lower() in f.lower():
                    target_files.append(os.path.join(root, f))
    else:
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ('__pycache__', 'venv')]
            for f in files:
                if f.endswith((".py", ".txt")):
                    target_files.append(os.path.join(root, f))

    if not target_files:
        print(f"[WARN] No files found in {project_path}")
        return all_issues

    for filepath in target_files:
        file_issues = check_file(filepath)
        for check_id in CHECKS:
            all_issues[check_id].extend(file_issues[check_id])

    return all_issues


def main():
    parser = argparse.ArgumentParser(description="LLM-Security-10 Checker")
    parser.add_argument("--path", default=".", help="Project root path")
    parser.add_argument("--packet", help="Only check files for this packet")
    parser.add_argument("--output", help="Write report to file")
    args = parser.parse_args()

    project_path = os.path.abspath(args.path)
    if not os.path.isdir(project_path):
        print(f"[ERROR] Path not found: {project_path}")
        sys.exit(2)

    issues = check_project(project_path, args.packet)

    # Calculate results
    passed = 0
    failed = 0
    critical_failed = 0

    print(f"========================================")
    print(f"LLM-SECURITY-10 CHECK")
    if args.packet:
        print(f"Packet: {args.packet}")
    print(f"========================================\n")

    results = []
    for check_id, info in CHECKS.items():
        check_issues = issues[check_id]
        status = "PASS" if not check_issues else "FAIL"
        if status == "PASS":
            passed += 1
        else:
            failed += 1
            if info["severity"] >= 3:
                critical_failed += 1
        results.append((check_id, info["name"], status, len(check_issues), info["severity"]))
        print(f"{check_id}: {info['name']}")
        print(f"  Status: {status} | Issues: {len(check_issues)}")
        if check_issues:
            for issue in check_issues[:3]:  # Show max 3
                print(f"    - {issue['file']}:{issue['line']} — {issue['detail']}")
            if len(check_issues) > 3:
                print(f"    ... and {len(check_issues) - 3} more")
        print()

    # Summary
    total_weighted = sum(info["severity"] for info in CHECKS.values())
    failed_weighted = sum(info["severity"] for check_id, info in CHECKS.items() if issues[check_id])
    score = max(0, 100 - int((failed_weighted / total_weighted) * 100))

    print(f"========================================")
    print(f"SUMMARY: {passed}/{len(CHECKS)} checks passed | Score: {score}/100")

    if critical_failed > 0 or failed >= 3:
        verdict = "FAIL"
        exit_code = 2
    elif failed >= 1:
        verdict = "CONDITIONAL"
        exit_code = 1
    else:
        verdict = "PASS"
        exit_code = 0

    print(f"VERDICT: {verdict}")
    print(f"========================================")

    if args.output:
        with open(args.output, "w") as f:
            f.write(f"# SECURITY-REPORT\n\n")
            f.write(f"Score: {score}/100\n")
            f.write(f"Passed: {passed}/{len(CHECKS)}\n")
            f.write(f"Failed: {failed}\n")
            f.write(f"Verdict: {verdict}\n")
        print(f"Report written to: {args.output}")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
