#!/usr/bin/env bash
echo "================================================="
echo "  AUREN v4.3.0 — TERMUX REPOSITORY DIAGNOSTICS   "
echo "================================================="
echo "[1] Branch & Remote Sync:"
git fetch origin --quiet 2>/dev/null || true
git status -sb
echo ""
echo "[2] Recent Commits:"
git log -n 5 --oneline
echo ""
echo "[3] Local Architecture & CI Check:"
python3 auren_unified.py --ci --no-voice --no-vision
echo ""
if command -v gh >/dev/null 2>&1; then
  echo "[4] Latest GitHub Actions CI Runs:"
  gh run list -L 3 2>/dev/null || echo "Run gh auth login to view remote CI runs."
fi
echo "================================================="
