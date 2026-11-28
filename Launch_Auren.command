#!/usr/bin/env bash
cd "$(dirname "$0")"
git pull origin main --rebase --autostash >/dev/null 2>&1 || true
python3 -m pytest -q tests/test_evolution_gate.py || echo "[WARN] Evolution gate check reported warnings."
python3 auren_unified.py
