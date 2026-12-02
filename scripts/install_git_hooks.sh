#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
if ! git -C "$REPO_DIR" rev-parse --show-toplevel >/dev/null 2>&1; then
  echo "Error: this script must run from a Git checkout." >&2
  exit 1
fi

configured_hooks_path="$(git -C "$REPO_DIR" config --local --get core.hooksPath || true)"
if [[ -n "$configured_hooks_path" && "$configured_hooks_path" != ".githooks" ]]; then
  echo "Error: core.hooksPath is already set to '$configured_hooks_path'; refusing to replace it." >&2
  exit 1
fi

for hook in pre-commit pre-push; do
  if [[ ! -x "$REPO_DIR/.githooks/$hook" ]]; then
    echo "Error: required hook is missing or not executable: .githooks/$hook" >&2
    exit 1
  fi
done

git -C "$REPO_DIR" config --local core.hooksPath .githooks
echo "Installed repository approval hooks for this checkout."
