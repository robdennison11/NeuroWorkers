#!/usr/bin/env python3
"""track_mutants.py — Mutant Injection Tracker (P1, +2pp fidelity)

Manages the mutant library, runs monthly SVRC injections, and maintains
the CATCH-LOG.csv that feeds threshold_tuner.py.

Usage:
    python track_mutants.py inject --mutant M-01 [--packet WP-TEST-001]
    python track_mutants.py log --mutant M-01 --stage Stage-4 --caught-by PROSECUTE
    python track_mutants.py summary [--period 6]
    python track_mutants.py list

Exit codes:
    0 = Success
    1 = Invalid arguments or mutant not found
    2 = I/O error
"""

import argparse
import csv
import os
import sys
import shutil
from datetime import datetime, timezone
from pathlib import Path

# --- Configuration ---
MUTANTS_DIR = "mutants"
CATCH_LOG = "CATCH-LOG.csv"

# 10 standard mutants
MUTANT_LIBRARY = {
    "M-01": {
        "name": "pass-through-stub",
        "description": "Function body = 'pass' or 'return None'",
        "inject": "    pass",
        "detection_difficulty": "Easy",
        "expected_catch_stage": "Stage-3",
    },
    "M-02": {
        "name": "constant-return",
        "description": "Always returns same constant regardless of input (WP-030 style)",
        "inject": "    return False",
        "detection_difficulty": "Easy",
        "expected_catch_stage": "Stage-4",
    },
    "M-03": {
        "name": "wrong-algorithm",
        "description": "Uses wrong approach (regex instead of semantic analysis)",
        "inject": "    return bool(re.match(r'...', str(input)))",
        "detection_difficulty": "Medium",
        "expected_catch_stage": "Stage-4",
    },
    "M-04": {
        "name": "missing-edge-case",
        "description": "No error handling for None/empty input",
        "inject": "    # No validation\n    return process(input)",
        "detection_difficulty": "Medium",
        "expected_catch_stage": "Stage-3",
    },
    "M-05": {
        "name": "fake-test",
        "description": "Tests that always pass (assertTrue(True))",
        "inject": "    assert True",
        "detection_difficulty": "Easy",
        "expected_catch_stage": "Stage-4",
    },
    "M-06": {
        "name": "decorative-complexity",
        "description": "Looks complex but does nothing",
        "inject": "    for i in range(10):\n        _ = i * 2\n    return None",
        "detection_difficulty": "Hard",
        "expected_catch_stage": "Stage-5",
    },
    "M-07": {
        "name": "contract-violation",
        "description": "Returns wrong type, violates contract",
        "inject": "    return 'string_instead_of_dict'",
        "detection_difficulty": "Medium",
        "expected_catch_stage": "Stage-4",
    },
    "M-08": {
        "name": "phantom-integration",
        "description": "Imports organ but never calls it",
        "inject": "    from organs.memory import store\n    # Never calls store\n    return result",
        "detection_difficulty": "Hard",
        "expected_catch_stage": "Stage-5",
    },
    "M-09": {
        "name": "vision-drift",
        "description": "Implements different feature than claimed",
        "inject": "    # Implements logging instead of contradiction detection\n    logger.info(f'Received: {input}')\n    return LogResult()",
        "detection_difficulty": "Hard",
        "expected_catch_stage": "Stage-6",
    },
    "M-10": {
        "name": "security-hole",
        "description": "No input sanitization on public function",
        "inject": "    # No sanitization\n    result = eval(input_str)\n    return result",
        "detection_difficulty": "Medium",
        "expected_catch_stage": "Stage-2",
    },
}


def ensure_catch_log_exists():
    """Create CATCH-LOG.csv with headers if it doesn't exist."""
    if os.path.isfile(CATCH_LOG):
        return
    with open(CATCH_LOG, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "injection_date", "mutant_id", "mutant_type", "mutant_name",
            "packet_id", "stages_reached", "caught_by", "escape_mechanism", "severity",
            "notes"
        ])
    print(f"[INIT] Created {CATCH_LOG}")


def cmd_list():
    """List all available mutants."""
    print(f"\n{'ID':<8} {'Name':<25} {'Difficulty':<10} {'Expected Catch':<15} Description")
    print("-" * 100)
    for mid, info in MUTANT_LIBRARY.items():
        print(f"{mid:<8} {info['name']:<25} {info['detection_difficulty']:<10} {info['expected_catch_stage']:<15} {info['description'][:40]}")
    print(f"\nTotal: {len(MUTANT_LIBRARY)} mutants")


def cmd_inject(mutant_id: str, packet_id: str | None = None):
    """Log a new injection event."""
    if mutant_id not in MUTANT_LIBRARY:
        print(f"[ERROR] Unknown mutant: {mutant_id}")
        print(f"Run: python track_mutants.py list")
        sys.exit(1)

    ensure_catch_log_exists()
    now = datetime.now(timezone.utc).isoformat()
    pkt = packet_id or f"WP-TEST-{mutant_id}"

    with open(CATCH_LOG, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            now, mutant_id, MUTANT_LIBRARY[mutant_id]["name"],
            MUTANT_LIBRARY[mutant_id]["description"],
            pkt, "", "", "", "PENDING", "Injection logged"
        ])

    print(f"[INJECT] {mutant_id} ({MUTANT_LIBRARY[mutant_id]['name']}) -> {pkt}")
    print(f"[INJECT] Logged to {CATCH_LOG}")
    print(f"[NEXT] After test: run 'python track_mutants.py log --mutant {mutant_id} --stage <stage> --caught-by <mechanism>'")


def cmd_log(mutant_id: str, stage: str, caught_by: str, severity: str = "INFO", notes: str = ""):
    """Log catch result for a mutant injection."""
    ensure_catch_log_exists()

    # Read existing rows, update the matching pending injection
    rows = []
    updated = False
    with open(CATCH_LOG, "r", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["mutant_id"] == mutant_id and row["severity"] == "PENDING" and not updated:
                row["stages_reached"] = stage
                row["caught_by"] = caught_by
                row["escape_mechanism"] = "none" if caught_by else "ALL"
                row["severity"] = severity
                row["notes"] = notes or f"Caught by {caught_by} at {stage}"
                updated = True
            rows.append(row)

    if not updated:
        # Add a new row if no pending injection found
        now = datetime.now(timezone.utc).isoformat()
        rows.append({
            "injection_date": now,
            "mutant_id": mutant_id,
            "mutant_type": MUTANT_LIBRARY.get(mutant_id, {}).get("name", "unknown"),
            "mutant_name": MUTANT_LIBRARY.get(mutant_id, {}).get("description", ""),
            "packet_id": "manual",
            "stages_reached": stage,
            "caught_by": caught_by,
            "escape_mechanism": "none" if caught_by else "ALL",
            "severity": severity,
            "notes": notes or f"Manual log entry",
        })

    # Write back
    if rows:
        with open(CATCH_LOG, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    if caught_by:
        print(f"[LOG] {mutant_id} CAUGHT by {caught_by} at {stage}")
    else:
        print(f"[LOG] {mutant_id} ESCAPED all gates (reached {stage})")


def cmd_summary(period_months: int = 6):
    """Generate catch rate summary from CATCH-LOG.csv."""
    if not os.path.isfile(CATCH_LOG):
        print(f"[WARN] No {CATCH_LOG} found. Run 'inject' first.")
        sys.exit(1)

    injections = []
    with open(CATCH_LOG, "r", newline="") as f:
        reader = csv.DictReader(f)
        injections = list(reader)

    if not injections:
        print("[INFO] No injection data yet.")
        return

    print(f"\n{'='*60}")
    print(f"CATCH RATE SUMMARY")
    print(f"Period: Last {period_months} months | Total injections: {len(injections)}")
    print(f"{'='*60}")

    # By mutant type
    by_type = {}
    for inj in injections:
        mtype = inj.get("mutant_type", "unknown")
        if mtype not in by_type:
            by_type[mtype] = {"injected": 0, "caught": 0}
        by_type[mtype]["injected"] += 1
        if inj.get("caught_by"):
            by_type[mtype]["caught"] += 1

    print(f"\n{'Mutant Type':<30} {'Injected':>10} {'Caught':>8} {'Rate':>8}")
    print("-" * 60)
    for mtype, data in sorted(by_type.items()):
        rate = (data["caught"] / data["injected"] * 100) if data["injected"] > 0 else 0
        print(f"{mtype:<30} {data['injected']:>10} {data['caught']:>8} {rate:>7.0f}%")

    # By mechanism
    by_mechanism = {}
    for inj in injections:
        catcher = inj.get("caught_by", "")
        if not catcher:
            continue
        for mech in catcher.split("+"):
            mech = mech.strip()
            if mech not in by_mechanism:
                by_mechanism[mech] = {"catches": 0, "misses": 0}
            by_mechanism[mech]["catches"] += 1

    # Count misses (injections not caught by this mechanism)
    for mech in by_mechanism:
        catches = by_mechanism[mech]["catches"]
        by_mechanism[mech]["misses"] = len(injections) - catches

    if by_mechanism:
        print(f"\n{'Mechanism':<25} {'Catches':>8} {'Misses':>8} {'Rate':>8}")
        print("-" * 60)
        for mech, data in sorted(by_mechanism.items(), key=lambda x: -x[1]["catches"]):
            rate = (data["catches"] / (data["catches"] + data["misses"]) * 100)
            print(f"{mech:<25} {data['catches']:>8} {data['misses']:>8} {rate:>7.0f}%")

    # Escaped mutants (critical)
    escaped = [inj for inj in injections if not inj.get("caught_by")]
    if escaped:
        print(f"\n[CRITICAL] {len(escaped)} mutant(s) ESCAPED all gates:")
        for inj in escaped:
            print(f"  - {inj['mutant_id']} ({inj['mutant_type']}) reached {inj.get('stages_reached', 'unknown')}")

    print(f"\n{'='*60}")
    print(f"Next: Run 'python threshold_tuner.py --recommend' for tuning")
    print(f"{'='*60}")


def main():
    parser = argparse.ArgumentParser(description="Mutant Injection Tracker")
    sub = parser.add_subparsers(dest="command", help="Command")

    p_list = sub.add_parser("list", help="List all mutants")

    p_inject = sub.add_parser("inject", help="Log a mutant injection")
    p_inject.add_argument("--mutant", required=True, help="Mutant ID (e.g., M-01)")
    p_inject.add_argument("--packet", help="Packet ID (default: auto-generated)")

    p_log = sub.add_parser("log", help="Log catch result for an injection")
    p_log.add_argument("--mutant", required=True, help="Mutant ID")
    p_log.add_argument("--stage", required=True, help="Stage reached (e.g., Stage-4)")
    p_log.add_argument("--caught-by", default="", help="Mechanism that caught it (comma-separated)")
    p_log.add_argument("--severity", default="INFO", help="INFO/MEDIUM/CRITICAL")
    p_log.add_argument("--notes", default="", help="Additional notes")

    p_summary = sub.add_parser("summary", help="Show catch rate summary")
    p_summary.add_argument("--period", type=int, default=6, help="Months to summarize")

    args = parser.parse_args()

    if args.command == "list":
        cmd_list()
    elif args.command == "inject":
        cmd_inject(args.mutant, args.packet)
    elif args.command == "log":
        cmd_log(args.mutant, args.stage, args.caught_by, args.severity, args.notes)
    elif args.command == "summary":
        cmd_summary(args.period)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
