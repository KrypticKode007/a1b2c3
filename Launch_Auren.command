#!/usr/bin/env bash
cd "$(dirname "$0")"
git pull origin main --rebase --autostash >/dev/null 2>&1 || true
python3 auren_unified.py
