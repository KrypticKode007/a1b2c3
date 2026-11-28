#!/data/data/com.termux/files/usr/bin/bash
set -e

cd ~/a1b2c3

echo "1. Checking Python syntax (excluding ./modules)..."
python3 -m compileall -q -x '/modules/' .

echo "2. Running pytest suite..."
pytest -v

if [[ -z $(git status -s) ]]; then
    echo "Working tree clean. Nothing new to push."
    exit 0
fi

BRANCH=$(git rev-parse --abbrev-ref HEAD)
MSG="${1:-"Update Auren unified formula & runtime ($(date +'%Y-%m-%d %H:%M'))"}"

echo "3. Committing & pushing to GitHub ($BRANCH)..."
git add -A
git commit -m "$MSG"
git pull --rebase origin "$BRANCH" || true
git push -u origin "$BRANCH"
echo "Done! Pushed to GitHub."
