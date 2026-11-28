#!/usr/bin/env bash
set -e

REPO_DIR="lifebook-cybernetic-agent"
mkdir -p "$REPO_DIR"
cd "$REPO_DIR"

git init -b main
git config user.name "Primary Architect"
git config user.email "architect@earth.local"

cat << 'EOF' > README.md
# LifeBook: Embodied Cybernetic Agent (Gen-1)
An evolutionary codebase tracking a synthetic human's cognitive, sensory, and ethical development across 18 sequential Git branches.
EOF

git add README.md
git commit -m "chore(init): initialize LifeBook repository on Planet Earth"
echo "Section 0 complete: Repository initialized."
