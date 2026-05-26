#!/usr/bin/env python3
"""threshold_tuner.py — Threshold Calibration Tool (P2 support)

Reads CATCH-LOG.csv from track_mutants.py and recommends threshold changes
based on actual catch rate data. Run monthly after SVRC injection.

Usage:
    python threshold_tuner.py --log CATCH-LOG.csv [--recommend]

Output:
    Console recommendations + optional threshold-changes.md
"""

import argparse
import csv
import os
import sys
from datetime import datetime, timezone

# Current thresholds (from v4+ spec)
CURRENT_THRESHOLDS = {
    "afs_minimum": {"value": 7, "range": (4, 10), "description": "AFS minimum passing score (THIN threshold)"},
    "vanguard_drift": {"value": 0.70, "range": (0.30, 0.90), "description": "VANGUARD shrinkage drift threshold"},
    "arf_stub_threshold": {"value": 0.50, "range": (0.20, 0.80), "description": "ARF STUB hard block threshold (>50% UNVERIFIED)"},
    "a1_survived_max": {"value": 0.30, "range": (0.10, 0.50), "description": "A1 injection max SURVIVED rate"},
    "sic_enforcement_min": {"value": 2, "range": (1, 4), "description": "SIC minimum enforcement level (CONDITIONAL=2)"},
    "gate_2_time_minutes": {"value": 10, "range": (5, 60), "description": "Human Gate 2 minimum review time"},
    "challenge_rounds": {"value": 7, "range": (5, 10), "description": "CHALLENGE+ rounds per packet"},
}


def load_catch_log(log_path: str) -> list[dict]:
    """Load and parse CATCH-LOG.csv."""
    if not os.path.isfile(log_path):
        print(f"[ERROR] {log_path} not found. Run track_mutants.py first.")
        sys.exit(1)

    injections = []
    with open(log_path, "r", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            injections.append(row)
    return injections


def calculate_mechanism_effectiveness(injections: list[dict]) -> dict:
    """Calculate catch rate per mechanism from injection data."""
    mechanisms = {}
    total = len(injections)

    for inj in injections:
        catcher = inj.get("caught_by", "")
        if not catcher:
            continue
        for mech in catcher.split("+"):
            mech = mech.strip()
            if mech not in mechanisms:
                mechanisms[mech] = {"catches": 0, "misses": 0, "stages": []}
            mechanisms[mech]["catches"] += 1
            mechanisms[mech]["stages"].append(inj.get("stages_reached", ""))

    for mech in mechanisms:
        catches = mechanisms[mech]["catches"]
        mechanisms[mech]["misses"] = total - catches
        mechanisms[mech]["rate"] = catches / total if total > 0 else 0
        mechanisms[mech]["total"] = total

    return mechanisms


def generate_recommendations(injections: list[dict], mechanisms: dict) -> list[dict]:
    """Generate threshold change recommendations based on data."""
    recommendations = []
    total = len(injections)

    if total < 3:
        return [{"priority": "INFO", "message": "Insufficient data (< 3 injections). Collect more data before tuning."}]

    # Recommendation 1: AFS threshold
    afs_rate = mechanisms.get("AFS", {}).get("rate", 0)
    if afs_rate < 0.50:
        recommendations.append({
            "threshold": "afs_minimum",
            "current": CURRENT_THRESHOLDS["afs_minimum"]["value"],
            "recommended": min(CURRENT_THRESHOLDS["afs_minimum"]["value"] + 1,
                               CURRENT_THRESHOLDS["afs_minimum"]["range"][1]),
            "confidence": "MEDIUM" if total >= 5 else "LOW",
            "reason": f"AFS catch rate {afs_rate:.0%} is below 50%. Raising threshold tightens enforcement.",
            "risk": "May produce more false positives (good packets blocked)",
        })
    elif afs_rate > 0.90:
        recommendations.append({
            "threshold": "afs_minimum",
            "current": CURRENT_THRESHOLDS["afs_minimum"]["value"],
            "recommended": max(CURRENT_THRESHOLDS["afs_minimum"]["value"] - 1,
                               CURRENT_THRESHOLDS["afs_minimum"]["range"][0]),
            "confidence": "MEDIUM",
            "reason": f"AFS catch rate {afs_rate:.0%} is very high. May be too strict.",
            "risk": "May allow slightly more shallow code through",
        })

    # Recommendation 2: VANGUARD drift
    vanguard_rate = mechanisms.get("VANGUARD", {}).get("rate", 0)
    if vanguard_rate < 0.40:
        recommendations.append({
            "threshold": "vanguard_drift",
            "current": CURRENT_THRESHOLDS["vanguard_drift"]["value"],
            "recommended": max(CURRENT_THRESHOLDS["vanguard_drift"]["value"] - 0.10,
                               CURRENT_THRESHOLDS["vanguard_drift"]["range"][0]),
            "confidence": "MEDIUM",
            "reason": f"VANGUARD catch rate {vanguard_rate:.0%} is low. Lowering drift threshold makes it more sensitive.",
            "risk": "May flag more packets for vision drift review",
        })

    # Recommendation 3: Human Gate 2 time
    gate2_rate = mechanisms.get("Human Gate 2", {}).get("rate", 0)
    if gate2_rate < 0.40:
        recommendations.append({
            "threshold": "gate_2_time_minutes",
            "current": CURRENT_THRESHOLDS["gate_2_time_minutes"]["value"],
            "recommended": min(CURRENT_THRESHOLDS["gate_2_time_minutes"]["value"] + 10,
                               CURRENT_THRESHOLDS["gate_2_time_minutes"]["range"][1]),
            "confidence": "MEDIUM",
            "reason": f"Human Gate 2 catch rate {gate2_rate:.0%} is low. More review time needed.",
            "risk": "Increases human time per packet",
        })

    # Recommendation 4: ARF threshold
    arf_rate = mechanisms.get("ARF", {}).get("rate", 0)
    if arf_rate < 0.50:
        recommendations.append({
            "threshold": "arf_stub_threshold",
            "current": CURRENT_THRESHOLDS["arf_stub_threshold"]["value"],
            "recommended": max(CURRENT_THRESHOLDS["arf_stub_threshold"]["value"] - 0.10,
                               CURRENT_THRESHOLDS["arf_stub_threshold"]["range"][0]),
            "confidence": "LOW",
            "reason": f"ARF catch rate {arf_rate:.0%} is below target. Tightening threshold may help.",
            "risk": "Higher false positive rate on legitimate functions",
        })

    # Recommendation 5: Escaped mutants analysis
    escaped = [inj for inj in injections if not inj.get("caught_by")]
    if escaped:
        escape_types = {}
        for inj in escaped:
            mtype = inj.get("mutant_type", "unknown")
            escape_types[mtype] = escape_types.get(mtype, 0) + 1
        most_common = max(escape_types.items(), key=lambda x: x[1])
        recommendations.append({
            "threshold": "ESCAPED_MUTANTS",
            "current": f"{len(escaped)} escaped",
            "recommended": f"Focus on {most_common[0]} detection",
            "confidence": "HIGH",
            "reason": f"{len(escaped)} mutants escaped all gates. Most common escape type: {most_common[0]} ({most_common[1]}x).",
            "risk": "Requires protocol enhancement, not just threshold tuning",
        })

    if not recommendations:
        recommendations.append({
            "priority": "INFO",
            "message": "All mechanisms performing within acceptable ranges. No threshold changes recommended.",
        })

    return recommendations


def main():
    parser = argparse.ArgumentParser(description="Threshold Calibration Tool")
    parser.add_argument("--log", default="CATCH-LOG.csv", help="Path to CATCH-LOG.csv")
    parser.add_argument("--recommend", action="store_true", help="Generate recommendations")
    parser.add_argument("--output", help="Write report to file")
    args = parser.parse_args()

    print(f"========================================")
    print(f"THRESHOLD TUNER")
    print(f"Log: {args.log}")
    print(f"========================================\n")

    injections = load_catch_log(args.log)
    print(f"Loaded {len(injections)} injection records\n")

    # Show mechanism effectiveness
    mechanisms = calculate_mechanism_effectiveness(injections)

    print("--- MECHANISM EFFECTIVENESS ---")
    print(f"{'Mechanism':<25} {'Catches':>8} {'Total':>8} {'Rate':>8}")
    print("-" * 55)
    for mech, data in sorted(mechanisms.items(), key=lambda x: -x[1]["rate"]):
        print(f"{mech:<25} {data['catches']:>8} {data['total']:>8} {data['rate']:>7.0%}")
    print()

    # Escaped mutants
    escaped = [inj for inj in injections if not inj.get("caught_by")]
    if escaped:
        print(f"[CRITICAL] {len(escaped)} mutant(s) escaped ALL gates:")
        for inj in escaped:
            print(f"  - {inj.get('mutant_id', '?')} ({inj.get('mutant_type', 'unknown')})")
        print()

    if args.recommend:
        print("--- RECOMMENDATIONS ---\n")
        recommendations = generate_recommendations(injections, mechanisms)

        for i, rec in enumerate(recommendations, 1):
            if "priority" in rec and rec["priority"] == "INFO":
                print(f"INFO: {rec['message']}")
                continue

            print(f"RECOMMENDATION {i}: {rec.get('threshold', 'General')}")
            print(f"  Current:   {rec.get('current', 'N/A')}")
            print(f"  Recommend: {rec.get('recommended', 'N/A')}")
            print(f"  Confidence: {rec.get('confidence', 'LOW')}")
            print(f"  Reason:    {rec.get('reason', '')}")
            if rec.get('risk'):
                print(f"  Risk:      {rec['risk']}")
            print()

        if args.output:
            with open(args.output, "w") as f:
                f.write(f"# THRESHOLD-RECOMMENDATIONS\n\n")
                f.write(f"Date: {datetime.now(timezone.utc).isoformat()}\n")
                f.write(f"Based on: {len(injections)} injections\n\n")
                for rec in recommendations:
                    if "threshold" in rec and rec["threshold"] != "ESCAPED_MUTANTS":
                        f.write(f"## {rec.get('threshold', 'General')}\n")
                        f.write(f"- Current: {rec.get('current', 'N/A')}\n")
                        f.write(f"- Recommended: {rec.get('recommended', 'N/A')}\n")
                        f.write(f"- Confidence: {rec.get('confidence', 'LOW')}\n\n")
            print(f"Report written to: {args.output}")

    print(f"========================================")


if __name__ == "__main__":
    main()
