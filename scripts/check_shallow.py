#!/usr/bin/env python3
"""check_shallow.py -- Detects shallow implementation patterns

Finds:
- Pass-through functions (return input unchanged)
- Functions with empty bodies or just 'pass'
- Constant return values (always returns same thing regardless of input)
- Dead parameters (parameters never used in function body)
- Functions with no conditional logic
- High ratio of docstring/comments to actual code

Usage: python check_shallow.py --path core/neura_os/ [--packet WP-040] [--output report.md]
Output: PASS or FAIL with specific issues found

Exit codes:
  0 = No critical findings (may have warnings)
  1 = Critical findings found (empty bodies, constant returns)
  2 = Error (invalid path, etc.)
"""

import ast
import os
import sys
import argparse
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Optional, Set, Tuple


@dataclass
class ShallowFinding:
    """A single shallow pattern finding."""
    file: str
    function: str
    line: int
    pattern: str  # "empty_body", "constant_return", "unused_params", "pass_through",
                  # "no_conditionals", "docstring_heavy", "placeholder_body"
    severity: str  # "CRITICAL", "WARNING", "INFO"
    evidence: str
    suggestion: str = ""


# ---------------------------------------------------------------------------
# AST analysis helpers
# ---------------------------------------------------------------------------

def get_docstring_node(body: List[ast.stmt]) -> Optional[ast.Expr]:
    """Return the docstring expression node if the body starts with one."""
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)        and isinstance(body[0].value.value, str):
        return body[0]
    return None


def body_without_docstring(body: List[ast.stmt]) -> List[ast.stmt]:
    """Return body with docstring stripped (if present)."""
    if get_docstring_node(body):
        return body[1:]
    return body[:]


def is_empty_body(body: List[ast.stmt]) -> bool:
    """Check if function body is effectively empty."""
    real_body = body_without_docstring(body)
    if not real_body:
        return True
    if len(real_body) == 1:
        stmt = real_body[0]
        if isinstance(stmt, ast.Pass):
            return True
        # Single ellipsis (...)
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant)            and stmt.value.value is ...:
            return True
    return False


def is_placeholder_body(body: List[ast.stmt]) -> Tuple[bool, str]:
    """Check for placeholder patterns like 'pass  # TODO implement'."""
    real_body = body_without_docstring(body)
    if not real_body:
        return False, ""
    placeholder_keywords = ["placeholder", "todo", "fixme", "not implemented",
                            "future work", "coming soon", "implement me"]
    for stmt in real_body:
        # Check for pass with comment
        if isinstance(stmt, ast.Pass):
            return True, "pass statement (likely placeholder)"
        # Check for raise NotImplementedError
        if isinstance(stmt, ast.Raise) and isinstance(stmt.exc, ast.Call):
            func = stmt.exc.func
            if isinstance(func, ast.Name) and "NotImplemented" in func.id:
                return True, f"raises {func.id}"
        # Check for return with placeholder comment indicator
        if isinstance(stmt, ast.Return) and isinstance(stmt.value, ast.Constant):
            if stmt.value.value is None or stmt.value.value == 0 or stmt.value.value == "":
                return True, f"returns {repr(stmt.value.value)} (likely placeholder)"
    return False, ""


def is_pass_through_function(func: ast.FunctionDef) -> bool:
    """Check if function returns its first parameter unchanged."""
    real_body = body_without_docstring(func.body)
    if len(real_body) != 1:
        return False
    stmt = real_body[0]
    if not isinstance(stmt, ast.Return):
        return False
    ret_val = stmt.value
    if not isinstance(ret_val, ast.Name):
        return False
    # Check if it returns the first positional argument
    if func.args.args:
        first_arg = func.args.args[0].arg
        if ret_val.id == first_arg:
            return True
    # Also check *args
    if func.args.vararg and ret_val.id == func.args.vararg.arg:
        return True
    return False


def get_constant_return(body: List[ast.stmt]) -> Optional[Tuple[ast.Constant, str]]:
    """If function always returns the same constant, return it."""
    real_body = body_without_docstring(body)
    if not real_body:
        return None
    # Must have exactly one return statement, and it must be the last statement
    if len(real_body) == 1 and isinstance(real_body[0], ast.Return):
        ret = real_body[0].value
        if isinstance(ret, ast.Constant):
            return ret, repr(ret.value)
    return None


def has_conditional_logic(body: List[ast.stmt]) -> bool:
    """Check if function body contains any conditional logic."""
    for node in ast.walk(ast.Module(body=body, type_ignores=[])):
        if isinstance(node, (ast.If, ast.IfExp)):
            return True
    return False


def count_code_lines(body: List[ast.stmt]) -> int:
    """Count lines of actual code (excluding docstring)."""
    real_body = body_without_docstring(body)
    if not real_body:
        return 0
    lines = set()
    for node in ast.walk(ast.Module(body=real_body, type_ignores=[])):
        if hasattr(node, 'lineno'):
            lines.add(node.lineno)
    return len(lines)


def find_unused_params(func: ast.FunctionDef) -> List[str]:
    """Find parameters never referenced in function body (excluding the function itself)."""
    param_names = set()
    for arg in func.args.args:
        param_names.add(arg.arg)
    for arg in func.args.kwonlyargs:
        param_names.add(arg.arg)
    if func.args.vararg:
        param_names.add(func.args.vararg.arg)
    if func.args.kwarg:
        param_names.add(func.args.kwarg.arg)
    # Exclude 'self' and 'cls' - they are conventionally used but may not be referenced
    param_names.discard('self')
    param_names.discard('cls')

    if not param_names:
        return []

    # Walk body to find all Name references (as loaded, not just any)
    referenced = set()
    for node in ast.walk(ast.Module(body=func.body, type_ignores=[])):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            referenced.add(node.id)
        # Also check attribute access like self.foo
        if isinstance(node, ast.Attribute):
            if isinstance(node.value, ast.Name):
                referenced.add(node.value.id)

    return sorted(param_names - referenced)


# ---------------------------------------------------------------------------
# File analysis
# ---------------------------------------------------------------------------

def analyze_file(filepath: str) -> List[ShallowFinding]:
    """Analyze a Python file for shallow patterns."""
    findings = []

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            source = f.read()
        tree = ast.parse(source)
    except (SyntaxError, UnicodeDecodeError) as e:
        findings.append(ShallowFinding(
            file=filepath, function="<module>", line=1,
            pattern="parse_error", severity="WARNING",
            evidence=f"Could not parse file: {e}",
            suggestion="Check for syntax errors"
        ))
        return findings

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        # Skip test functions
        if node.name.startswith('test_') or node.name.startswith('_'):
            continue
        # Skip dunder methods
        if node.name.startswith('__') and node.name.endswith('__'):
            continue

        body = node.body
        real_body = body_without_docstring(body)

        # Check 1: Empty body
        if is_empty_body(body):
            findings.append(ShallowFinding(
                file=filepath, function=node.name, line=node.lineno,
                pattern="empty_body", severity="CRITICAL",
                evidence=f"Function '{node.name}' has empty/pass body (only docstring)",
                suggestion="Implement the function or remove it"
            ))
            continue  # Skip further checks for empty functions

        # Check 2: Placeholder body
        is_placeholder, placeholder_reason = is_placeholder_body(body)
        if is_placeholder:
            findings.append(ShallowFinding(
                file=filepath, function=node.name, line=node.lineno,
                pattern="placeholder_body", severity="CRITICAL",
                evidence=f"Function '{node.name}' has placeholder body: {placeholder_reason}",
                suggestion="Implement the function before marking DONE"
            ))

        # Check 3: Pass-through function
        if is_pass_through_function(node):
            findings.append(ShallowFinding(
                file=filepath, function=node.name, line=node.lineno,
                pattern="pass_through", severity="CRITICAL",
                evidence=f"Function '{node.name}' returns its first parameter unchanged",
                suggestion="Either implement real logic or remove the function"
            ))

        # Check 4: Constant return
        const_ret = get_constant_return(body)
        if const_ret is not None:
            const, repr_val = const_ret
            findings.append(ShallowFinding(
                file=filepath, function=node.name, line=node.lineno,
                pattern="constant_return", severity="CRITICAL",
                evidence=f"Function '{node.name}' always returns {repr_val} regardless of input",
                suggestion="Implement logic that varies output based on input"
            ))

        # Check 5: Unused parameters
        unused = find_unused_params(node)
        if unused:
            findings.append(ShallowFinding(
                file=filepath, function=node.name, line=node.lineno,
                pattern="unused_params", severity="WARNING",
                evidence=f"Function '{node.name}' has unused parameters: {unused}",
                suggestion="Either use the parameters or remove them"
            ))

        # Check 6: No conditional logic
        if not has_conditional_logic(body):
            findings.append(ShallowFinding(
                file=filepath, function=node.name, line=node.lineno,
                pattern="no_conditionals", severity="WARNING",
                evidence=f"Function '{node.name}' has no conditional logic (single code path)",
                suggestion="Consider if this function should handle different cases"
            ))

        # Check 7: High docstring-to-code ratio
        code_lines = count_code_lines(body)
        if code_lines > 0:
            doc_node = get_docstring_node(body)
            if doc_node and hasattr(doc_node, 'end_lineno'):
                doc_lines = doc_node.end_lineno - doc_node.lineno + 1
                ratio = doc_lines / code_lines
                if ratio > 1.0 and code_lines <= 3:
                    findings.append(ShallowFinding(
                        file=filepath, function=node.name, line=node.lineno,
                        pattern="docstring_heavy", severity="INFO",
                        evidence=f"Function '{node.name}' has {doc_lines} lines of docstring vs {code_lines} lines of code",
                        suggestion="Consider if the function needs more implementation"
                    ))

    return findings


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def generate_markdown_report(findings: List[ShallowFinding], output_path: str,
                               packet_id: Optional[str] = None) -> dict:
    """Generate markdown report and return summary statistics."""
    critical = [f for f in findings if f.severity == "CRITICAL"]
    warnings = [f for f in findings if f.severity == "WARNING"]
    infos = [f for f in findings if f.severity == "INFO"]

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("# SHALLOW IMPLEMENTATION CHECK REPORT\n\n")
        if packet_id:
            f.write(f"**Packet:** {packet_id}\n")
        f.write(f"**Generated:** {__import__('datetime').datetime.now().isoformat()}\n")
        f.write(f"**Total findings:** {len(findings)}\n\n")
        f.write(f"| Severity | Count |\n")
        f.write(f"|----------|-------|\n")
        f.write(f"| CRITICAL | {len(critical)} |\n")
        f.write(f"| WARNING  | {len(warnings)} |\n")
        f.write(f"| INFO     | {len(infos)} |\n\n")

        if critical:
            f.write("## CRITICAL Findings (Must Fix)\n\n")
            for finding in critical:
                f.write(f"### `{finding.file}:{finding.line}` -- `{finding.function}`\n")
                f.write(f"- **Pattern:** `{finding.pattern}`\n")
                f.write(f"- **Evidence:** {finding.evidence}\n")
                if finding.suggestion:
                    f.write(f"- **Suggestion:** {finding.suggestion}\n")
                f.write("\n")

        if warnings:
            f.write("## Warnings (Review Recommended)\n\n")
            for finding in warnings:
                f.write(f"- `{finding.file}:{finding.line}` -- **{finding.pattern}**: {finding.evidence}\n")
            f.write("\n")

        if infos:
            f.write("## Info (FYI)\n\n")
            for finding in infos:
                f.write(f"- `{finding.file}:{finding.line}` -- **{finding.pattern}**: {finding.evidence}\n")
            f.write("\n")

        # Summary verdict
        f.write("---\n\n")
        if critical:
            f.write("## VERDICT: **FAIL**\n\n")
            f.write(f"Found {len(critical)} critical issue(s) that indicate shallow implementation.\n")
            f.write("These must be fixed before the packet can advance.\n")
        elif warnings:
            f.write("## VERDICT: **PASS WITH WARNINGS**\n\n")
            f.write(f"No critical issues, but {len(warnings)} warning(s) to review.\n")
        else:
            f.write("## VERDICT: **PASS**\n\n")
            f.write("No shallow patterns detected.\n")

    return {
        "total": len(findings),
        "critical": len(critical),
        "warnings": len(warnings),
        "infos": len(infos),
        "pass": len(critical) == 0
    }


def generate_console_output(stats: dict, output_path: str) -> None:
    """Print results to console."""
    print("=" * 60)
    print("SHALLOW IMPLEMENTATION CHECK")
    print("=" * 60)
    print(f"Total files scanned: {stats.get('files', 0)}")
    print(f"Total functions analyzed: {stats.get('functions', 0)}")
    print(f"Findings: {stats['total']} (CRITICAL: {stats['critical']}, WARNING: {stats['warnings']}, INFO: {stats['infos']})")
    print()
    if stats['critical']:
        print(f"RESULT: FAIL -- {stats['critical']} critical issue(s) found")
    elif stats['warnings']:
        print(f"RESULT: PASS WITH WARNINGS -- {stats['warnings']} warning(s)")
    else:
        print("RESULT: PASS -- No shallow patterns detected")
    print(f"Report: {output_path}")
    print("=" * 60)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Detect shallow implementation patterns in Python code"
    )
    parser.add_argument("--path", required=True, help="Path to Python source directory or file")
    parser.add_argument("--packet", default=None, help="Packet ID (e.g., WP-040)")
    parser.add_argument("--output", default="shallow_report.md", help="Output report file")
    parser.add_argument("--include-private", action="store_true",
                        help="Include functions starting with _")
    args = parser.parse_args()

    target = Path(args.path)
    if not target.exists():
        print(f"ERROR: Path does not exist: {args.path}", file=sys.stderr)
        return 2

    all_findings = []
    files_scanned = 0
    functions_analyzed = 0

    if target.is_file():
        py_files = [target] if target.suffix == '.py' else []
    else:
        py_files = list(target.rglob("*.py"))

    # Skip common non-source directories
    skip_dirs = {'__pycache__', '.git', 'venv', 'node_modules', '.pytest_cache',
                 'build', 'dist', '.egg-info'}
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
                    if not node.name.startswith('test_') and not node.name.startswith('_'):
                        functions_analyzed += 1
        except Exception:
            pass
        all_findings.extend(findings)

    # Generate report
    stats = generate_markdown_report(all_findings, args.output, args.packet)
    stats['files'] = files_scanned
    stats['functions'] = functions_analyzed

    generate_console_output(stats, args.output)

    return 0 if stats['pass'] else 1


if __name__ == "__main__":
    sys.exit(main())
