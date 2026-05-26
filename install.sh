#!/usr/bin/env bash
set -euo pipefail
PROJECT_ROOT="${1:-$(pwd)}"
NW_SRC="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

if [[ ! -f "$NW_SRC/setup_neura.py" ]]; then
  echo "setup_neura.py not found in $NW_SRC" >&2
  exit 1
fi

# Prefer NeuraWorkers symlink for tool compatibility
if [[ ! -e NeuraWorkers ]]; then
  ln -sf "$(basename "$NW_SRC")" NeuraWorkers 2>/dev/null || cp -R "$NW_SRC" NeuraWorkers
fi
if [[ ! -e NeuroWorkers && -d NeuraWorkers ]]; then
  ln -sf NeuraWorkers NeuroWorkers 2>/dev/null || true
fi

NW="$PROJECT_ROOT/NeuraWorkers"
[[ -d "$NW" ]] || NW="$PROJECT_ROOT/NeuroWorkers"

echo "==> Health check"
python3 "$NW/setup_neura.py" --health-check || true

echo "==> Bootstrap design/build trackers"
python3 "$NW/bootstrap_full_system.py"

echo "==> Done. Read $NW/FULL-SYSTEM.md"
echo "    Say: Be ATHENA, check your inbox"
