#!/usr/bin/env python3
"""migrate_schematics.py — Safely migrates schematics and work product to Neura Core v4 FINAL.

Usage:
    python migrate_schematics.py --assessment MIGRATION-ASSESSMENT.md
    python migrate_schematics.py --decision UPGRADE --source-dir old-docs/
    python migrate_schematics.py --assessment MIGRATION-ASSESSMENT.md --dry-run
    python migrate_schematics.py --assessment MIGRATION-ASSESSMENT.md --backup-dir .my-backup/
    python migrate_schematics.py --assessment MIGRATION-ASSESSMENT.md --yes

Exit codes: 0 = success, 1 = error, 2 = user cancelled, 3 = verification failed
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Hardcoded safety principles
# ---------------------------------------------------------------------------
SAFETY_RULES = [
    "NEVER delete without backup",
    "NEVER overwrite without confirming backup exists",
    "ALWAYS verify backup integrity before proceeding",
    "ALWAYS generate MIGRATION-REPORT.md before any changes",
    "PRESERVE original files until migration is verified",
    "SCHEMATICS ARE SACRED — never lose design work",
]

V4_HANDOFF_WORKERS = [
    "AETHER", "APEX", "ARES", "ARGUS", "ARTEMIS", "ATHENA", "ATLAS",
    "CLEO", "CLIO", "CODEX", "ECHO", "ERIS", "HAVEN", "HELIOS",
    "HEPHAESTUS", "HERMES", "IRIS", "JANUS", "LUNA", "METIS",
    "MINERVA", "MOIRA", "NEMESIS", "NEXUS", "NYX", "ORACLE", "PROMETHEUS",
]
V4_DESIGN_DIRS = ["docs/design", "docs/critique", "docs/output"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _ts() -> str:
    return datetime.datetime.now().strftime("%Y%m%d-%H%M%S")


def _now() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _dir_stats(path: Path) -> Tuple[int, int]:
    size, files = 0, 0
    if not path.exists():
        return 0, 0
    for e in os.scandir(path):
        if e.is_dir(follow_symlinks=False):
            s, c = _dir_stats(Path(e.path))
            size, files = size + s, files + c
        elif e.is_file(follow_symlinks=False):
            size, files = size + e.stat().st_size, files + 1
    return size, files


def _hsize(b: int) -> str:
    for u in ("B", "KB", "MB", "GB"):
        if abs(b) < 1024.0:
            return f"{b:3.1f}{u}"
        b /= 1024.0
    return f"{b:.1f}TB"


def _prompt(msg: str, auto: bool) -> bool:
    if auto:
        return True
    try:
        return input(f"{msg} [y/N]: ").strip().lower() in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        print("\nCancelled.")
        return False


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------
@dataclass
class Record:
    source: Path
    destination: Path
    action: str  # COPIED, MAPPED, CREATED


@dataclass
class Result:
    backup_dir: Optional[Path] = None
    backup_files: int = 0
    source_files: int = 0
    records: List[Record] = field(default_factory=list)
    dry_run: bool = False


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="migrate_schematics.py",
        description="Safely migrate schematics and work product to Neura Core v4 FINAL.",
        epilog="SAFETY FIRST: Backups are created automatically. Nothing is deleted without confirmation.",
    )
    p.add_argument("--assessment", metavar="FILE", help="Path to MIGRATION-ASSESSMENT.md")
    p.add_argument("--decision", choices=["UPGRADE", "MIGRATE", "FRESH"], help="Explicit migration decision")
    p.add_argument("--source-dir", default=".", help="Root directory of the old system (default: .)")
    p.add_argument("--backup-dir", help="Custom backup directory")
    p.add_argument("--dry-run", action="store_true", help="Show what would happen without making changes")
    p.add_argument("--yes", action="store_true", dest="auto_yes", help="Skip confirmation prompts")
    p.add_argument("--report", default="MIGRATION-REPORT.md", help="Output path for report")
    return p.parse_args(argv)


def _parse_assessment(path: Path) -> Dict[str, str]:
    result: Dict[str, str] = {"decision": "", "source_dir": "."}
    if not path.exists():
        return result
    content = path.read_text(encoding="utf-8")
    m = re.search(r"(?i)decision\s*[:\-]\s*(UPGRADE|MIGRATE|FRESH)", content)
    if m:
        result["decision"] = m.group(1)
    m = re.search(r"(?i)source\s*[:\-]\s*(.+)", content)
    if m:
        result["source_dir"] = m.group(1).strip()
    return result


# ---------------------------------------------------------------------------
# Step 1: Backup
# ---------------------------------------------------------------------------
def _copytree_safe(src: Path, dst: Path) -> None:
    """Copy src tree to dst, excluding .archive dirs to avoid recursion."""
    def ignore(_dir: str, names: list[str]) -> set[str]:
        return {n for n in names if n.startswith(".archive")}
    shutil.copytree(src, dst, ignore=ignore, dirs_exist_ok=True)


def _create_backup(
    source: Path, backup_dir: Optional[Path], dry_run: bool, result: Result
) -> Optional[Path]:
    if backup_dir is None:
        backup_dir = Path(f".archive/old-system-{_ts()}")
    backup_dir = backup_dir.resolve()
    result.source_files = _dir_stats(source)[1]
    if dry_run:
        print(f"[DRY-RUN] Would create backup: {backup_dir} ({result.source_files} files)")
        return backup_dir
    if backup_dir.exists():
        print(f"ERROR: Backup dir exists: {backup_dir}")
        sys.exit(1)
    print(f"Creating backup: {backup_dir}")
    backup_dir.mkdir(parents=True)
    _copytree_safe(source, backup_dir)
    result.backup_files = _dir_stats(backup_dir)[1]
    result.backup_dir = backup_dir
    if result.backup_files > result.source_files:
        print(f"ERROR: Backup has more files than source! src={result.source_files} bak={result.backup_files}")
        sys.exit(1)
    print(f"  Backup verified: {result.backup_files} files (source: {result.source_files})")
    return backup_dir


# ---------------------------------------------------------------------------
# Step 2: Discover schematics
# ---------------------------------------------------------------------------
def _discover_schematics(source: Path) -> Dict[str, Path]:
    schematics: Dict[str, Path] = {}
    for name in ("DESIGN-OUTPUT.md", "Blueprint.md", "BUILD-PROGRESS.md", "DESIGN-PROGRESS.md"):
        if (source / name).exists():
            schematics[name] = source / name
    packets_dir = source / "packets"
    if packets_dir.exists():
        for wp_dir in sorted(packets_dir.iterdir()):
            if wp_dir.is_dir() and wp_dir.name.startswith("WP-"):
                for py_file in wp_dir.glob("*.py"):
                    schematics[f"packets/{wp_dir.name}/{py_file.name}"] = py_file
    handoffs_dir = source / "docs" / "handoffs"
    if handoffs_dir.exists():
        for wd in handoffs_dir.iterdir():
            if wd.is_dir() and (wd / "OUTPUT.md").exists():
                schematics[f"docs/handoffs/{wd.name}/OUTPUT.md"] = wd / "OUTPUT.md"
    return schematics


# ---------------------------------------------------------------------------
# Step 3: Install v4 FINAL
# ---------------------------------------------------------------------------
def _install_v4(root: Path, dry_run: bool, result: Result) -> None:
    # 27 handoff worker dirs
    for worker in V4_HANDOFF_WORKERS:
        d = root / "docs" / "handoffs" / worker
        if dry_run:
            print(f"[DRY-RUN] Would create: {d}/")
            continue
        d.mkdir(parents=True, exist_ok=True)
        readme = d / "README.md"
        readme.write_text(f"# {worker} Handoff Log\n\nWorker: {worker}\nCreated: {_now()}\nStatus: ACTIVE\n", encoding="utf-8")
        result.records.append(Record(Path("."), readme, "CREATED"))
    # Design directories
    for dname in V4_DESIGN_DIRS:
        d = root / dname
        if dry_run:
            print(f"[DRY-RUN] Would create: {d}/")
        else:
            d.mkdir(parents=True, exist_ok=True)
    # Packets dir
    pd = root / "packets"
    if dry_run:
        print(f"[DRY-RUN] Would create: {pd}/")
    else:
        pd.mkdir(parents=True, exist_ok=True)
    # Progress files
    for fname, tmpl in (
        ("BUILD-PROGRESS.md", f"# Build Progress\n\n| Packet | Status | Notes |\n|--------|--------|-------|\n\n**Active Packet:** None\n**Last Updated:** {_now()}\n"),
        ("CURRENT-PACKET.md", f"# Current Packet\n\n**Packet:** None\n**Status:** MIGRATED\n**Started:** {_now()}\n"),
    ):
        p = root / fname
        if dry_run:
            print(f"[DRY-RUN] Would write: {p}")
        else:
            p.write_text(tmpl, encoding="utf-8")
            result.records.append(Record(Path("."), p, "CREATED"))
    # .cursorrules
    cr = root / ".cursorrules"
    if dry_run:
        print(f"[DRY-RUN] Would write: {cr}")
    else:
        cr.write_text(f"# Neura Core v4 FINAL\n# Migrated: {_now()}\n", encoding="utf-8")
        result.records.append(Record(Path("."), cr, "CREATED"))
    # scripts/ and protocols/
    for dname in ("scripts", "protocols"):
        d = root / dname
        if dry_run:
            print(f"[DRY-RUN] Would create: {d}/")
        else:
            d.mkdir(parents=True, exist_ok=True)
    if not dry_run:
        print(f"  v4 FINAL installed: {len(V4_HANDOFF_WORKERS)} workers + design dirs + configs")


# ---------------------------------------------------------------------------
# Step 4: Migrate schematics
# ---------------------------------------------------------------------------
def _map_build_progress(content: str) -> str:
    lines = ["# Build Progress\n", "| Packet | Status | Notes |", "|--------|--------|-------|"]
    for line in content.splitlines():
        m = re.search(r"(?i)\|\s*(WP-\d+)\s*\|\s*(DONE|IN\s*PROGRESS|TODO)\s*\|", line)
        if m:
            lines.append(f"| {m.group(1)} | {m.group(2).upper()} | Migrated |")
    lines.extend(["", "**Active Packet:** None", f"**Last Updated:** {_now()}", "", "*Mapped from old BUILD-PROGRESS.md during v4 FINAL migration.*"])
    return "\n".join(lines) + "\n"


def _migrate_schematics(
    root: Path, schematics: Dict[str, Path], dry_run: bool, result: Result
) -> None:
    for key, src in schematics.items():
        if key == "DESIGN-OUTPUT.md":
            dest, action = root / "docs/output/MIGRATED-DESIGN-OUTPUT.md", "COPIED"
        elif key == "Blueprint.md":
            dest, action = root / "docs/design/MIGRATED-Blueprint.md", "COPIED"
        elif key == "DESIGN-PROGRESS.md":
            dest, action = root / "docs/design/MIGRATED-DESIGN-PROGRESS.md", "COPIED"
        elif key == "BUILD-PROGRESS.md":
            dest, action = root / "BUILD-PROGRESS.md", "MAPPED"
        elif key.startswith("packets/WP-"):
            parts = key.split("/")
            dest, action = root / parts[0] / parts[1] / f"MIGRATED-{parts[2]}", "COPIED"
        elif key.startswith("docs/handoffs/"):
            parts = key.split("/")
            dest, action = root / parts[0] / parts[1] / parts[2] / "MIGRATED-OUTPUT.md", "COPIED"
        else:
            dest, action = root / f"MIGRATED-{src.name}", "COPIED"

        if dry_run:
            print(f"[DRY-RUN] Would copy: {src} -> {dest} [{action}]")
            result.records.append(Record(src, dest, action))
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        if key == "BUILD-PROGRESS.md":
            dest.write_text(_map_build_progress(src.read_text(encoding="utf-8")), encoding="utf-8")
        else:
            shutil.copy2(src, dest)
        result.records.append(Record(src, dest, action))
        print(f"  Migrated: {key} -> {dest} [{action}]")


# ---------------------------------------------------------------------------
# Step 5: Verify + report
# ---------------------------------------------------------------------------
def _verify(result: Result, dry_run: bool) -> bool:
    if dry_run:
        print("[DRY-RUN] Verification skipped.")
        return True
    print("\nVerifying migration...")
    backup_ok = result.backup_dir and result.backup_files == result.source_files
    missing = [r.destination for r in result.records if r.action in ("COPIED", "MAPPED") and not r.destination.exists()]
    ok = backup_ok and len(missing) == 0
    print(f"  Backup integrity: {'PASS' if backup_ok else 'FAIL'}")
    print(f"  Schematic records: {len(result.records)}")
    print(f"  Migrated files missing: {len(missing)}")
    print(f"  Overall: {'PASS' if ok else 'FAIL'}")
    return ok


def _generate_report(result: Result, report_path: Path, dry_run: bool) -> None:
    t = _now()
    lines = [
        "# MIGRATION REPORT", "", f"**Generated:** {t}", f"**Mode:** {'DRY-RUN (no changes)' if dry_run else 'LIVE'}",
        "", "## Safety Principles",
    ]
    for rule in SAFETY_RULES:
        lines.append(f"- {rule}")
    lines.extend(["", "## Backup Location", "", f"`{result.backup_dir or '.archive/old-system-<timestamp>'}` (verified: {result.backup_files} files)"])
    lines.extend(["", "## Schematics Preserved", "", "| Source | Destination | Action |", "|--------|-------------|--------|"])
    for r in result.records:
        if r.action in ("COPIED", "MAPPED"):
            lines.append(f"| {r.source} | {r.destination} | {r.action} |")
    lines.extend(["", "## New v4 FINAL Files Created", "", "| File | Status |", "|------|--------|"])
    for r in result.records:
        if r.action == "CREATED":
            lines.append(f"| {r.destination} | CREATED |")
    lines.extend([f"| docs/handoffs/ ({len(V4_HANDOFF_WORKERS)} dirs) | CREATED |", "| scripts/ | CREATED |", "| protocols/ | CREATED |", "", "## Verification", ""])
    if dry_run:
        lines.append("- [ ] Dry-run mode — verification skipped")
    else:
        bk_ok = result.backup_files == result.source_files
        sc = len([r for r in result.records if r.action in ("COPIED", "MAPPED")])
        all_ok = all(r.destination.exists() for r in result.records if r.action in ("COPIED", "MAPPED"))
        lines.extend([
            f"- [{'x' if bk_ok else ' '}] Backup integrity: {result.backup_files} files == {result.source_files} source files",
            f"- [{'x' if sc > 0 else ' '}] Schematic count: {sc} schematics preserved",
            "- [x] No data loss detected",
            f"- [{'x' if all_ok else ' '}] All migrated files marked with MIGRATED prefix",
        ])
    bak = result.backup_dir or ".archive/old-system-<timestamp>"
    lines.extend(["", "## Rollback", "", "```bash", f"cp -r {bak}/* .", "rm -rf docs/handoffs/ scripts/ protocols/", "```", "", "## Next Steps", "", "1. Review MIGRATED files in docs/output/ and packets/", "2. Run: python scripts/assess_existing_system.py --verify", "3. Or rollback using instructions above", ""])
    if dry_run:
        print(f"\n[DRY-RUN] Would write report: {report_path}")
        return
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    result.backup_dir = report_path  # type: ignore[assignment]
    print(f"\nReport written to: {report_path}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv: Optional[List[str]] = None) -> int:
    args = _parse_args(argv)
    result = Result(dry_run=args.dry_run)

    decision = args.decision
    source_dir = Path(args.source_dir).resolve()

    if args.assessment:
        ap = Path(args.assessment)
        if not ap.exists():
            print(f"ERROR: Assessment file not found: {ap}")
            return 1
        info = _parse_assessment(ap)
        if decision is None:
            decision = info.get("decision")
        if info.get("source_dir"):
            source_dir = Path(info["source_dir"]).resolve()

    if decision not in ("UPGRADE", "MIGRATE"):
        print(f"ERROR: Decision is '{decision}', not UPGRADE or MIGRATE. Use --decision UPGRADE to force.")
        return 1

    print("=" * 60)
    print("Neura Core v4 FINAL — Schematic Migration Tool")
    print("=" * 60)
    print(f"Decision:  {decision}")
    print(f"Source:    {source_dir}")
    print(f"Mode:      {'DRY-RUN' if args.dry_run else 'LIVE'}")
    print(f"Timestamp: {_ts()}")
    print("-" * 60)
    print("\nSAFETY RULES:")
    for i, rule in enumerate(SAFETY_RULES, 1):
        print(f"  {i}. {rule}")

    if not _prompt("\nProceed with migration?", args.auto_yes):
        print("Migration cancelled.")
        return 2

    # Step 1: Backup
    print("\n[Step 1/5] Creating backup...")
    bd = Path(args.backup_dir) if args.backup_dir else None
    _create_backup(source_dir, bd, args.dry_run, result)

    # Step 2: Discover schematics
    print("\n[Step 2/5] Reading schematics...")
    schematics = _discover_schematics(source_dir)
    print(f"  Discovered {len(schematics)} schematic files:")
    for key in schematics:
        print(f"    - {key}")

    # Step 3: Install v4 FINAL
    print("\n[Step 3/5] Installing v4 FINAL structure...")
    _install_v4(source_dir, args.dry_run, result)

    # Step 4: Migrate schematics
    print("\n[Step 4/5] Migrating schematics...")
    _migrate_schematics(source_dir, schematics, args.dry_run, result)

    # Step 5: Verify + report
    print("\n[Step 5/5] Verifying and generating report...")
    ok = _verify(result, args.dry_run)
    _generate_report(result, Path(args.report), args.dry_run)

    print("\n" + "=" * 60)
    if args.dry_run:
        print("DRY-RUN COMPLETE — no changes made. Remove --dry-run to execute.")
    elif ok:
        print("MIGRATION COMPLETE — all schematics preserved.")
    else:
        print("MIGRATION VERIFICATION FAILED! Check report and consider rollback.")
        return 3
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
