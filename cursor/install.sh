#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT="$(cd "$ROOT/.." && pwd)"
mkdir -p "$PROJECT/.cursor/rules"
cp "$ROOT/cursor/neuro-workers.mdc.template" "$PROJECT/.cursor/rules/neuro-workers.mdc"
echo "Installed .cursor/rules/neuro-workers.mdc"
SK="$PROJECT/.cursor/skills/neura-brainstorming"
mkdir -p "$SK"
cp "$ROOT/skills/brainstorming/SKILL.md" "$SK/SKILL.md"
echo "Installed brainstorming skill"
